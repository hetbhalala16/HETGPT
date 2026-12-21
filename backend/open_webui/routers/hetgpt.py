"""HETGPT AI productivity router: Study Mode, Document Intelligence, Conversation Insights, Comparison Preference."""

from __future__ import annotations

import json
import logging
import re
from typing import Any, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from open_webui.constants import ERROR_MESSAGES
from open_webui.env import BYPASS_MODEL_ACCESS_CONTROL
from open_webui.internal.db import get_async_session
from open_webui.models.chats import Chats
from open_webui.models.feedbacks import FeedbackForm, Feedbacks
from open_webui.models.files import Files
from open_webui.models.hetgpt_study import HetgptStudySessionModel, HetgptStudySessions
from open_webui.utils.access_control import has_permission
from open_webui.utils.access_control.files import has_access_to_file
from open_webui.utils.auth import get_verified_user
from open_webui.utils.chat import generate_chat_completion
from open_webui.utils.models import check_model_access, get_all_models
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

log = logging.getLogger(__name__)

router = APIRouter()

SUPPORTED_DOC_EXTENSIONS = {'pdf', 'docx', 'txt', 'md'}
MAX_DOC_CONTEXT_CHARS = 24_000
MAX_CHAT_TRANSCRIPT_CHARS = 24_000

LANGUAGE_INSTRUCTIONS = {
    'en': 'Respond in clear, accurate English.',
    'gu': 'Respond completely in natural, grammatically accurate Gujarati (ગુજરાતી) using proper Gujarati Unicode script.',
    'hi': 'Respond completely in natural, grammatically accurate Hindi (हिन्दी) using proper Devanagari Unicode script.',
    'auto': 'Match the language of the conversation or source material (Gujarati, Hindi, or English).',
}


def extract_completion_text(response: Any) -> str:
    """Extract assistant text cleanly from OpenAI/Ollama completion dicts or JSONResponse."""
    if response is None:
        return ''
    if hasattr(response, 'body'):
        try:
            response = json.loads(response.body.decode('utf-8'))
        except Exception:
            return ''
    if not isinstance(response, dict):
        return ''
    choices = response.get('choices')
    if isinstance(choices, list) and choices:
        first = choices[0]
        if isinstance(first, dict):
            msg = first.get('message') or {}
            if isinstance(msg, dict) and isinstance(msg.get('content'), str):
                return msg['content'].strip()
            if isinstance(first.get('text'), str):
                return first['text'].strip()
    message = response.get('message')
    if isinstance(message, dict) and isinstance(message.get('content'), str):
        return message['content'].strip()
    if isinstance(response.get('content'), str):
        return response['content'].strip()
    return ''


def parse_json_payload(raw_text: str) -> Optional[dict[str, Any]]:
    """Resiliently parse a JSON object from model output, including markdown ```json fences."""
    if not raw_text:
        return None
    cleaned = raw_text.strip()
    fence_match = re.search(r'```(?:json)?\s*([\s\S]*?)```', cleaned, re.IGNORECASE)
    if fence_match:
        cleaned = fence_match.group(1).strip()
    try:
        parsed = json.loads(cleaned)
        return parsed if isinstance(parsed, dict) else None
    except Exception:
        pass

    start = cleaned.find('{')
    end = cleaned.rfind('}')
    if start != -1 and end > start:
        try:
            parsed = json.loads(cleaned[start : end + 1])
            return parsed if isinstance(parsed, dict) else None
        except Exception:
            return None
    return None


def chunk_document_snippets(text: str, max_chars: int = MAX_DOC_CONTEXT_CHARS) -> tuple[str, list[dict[str, Any]]]:
    """Build bounded document excerpt plus lightweight source section references."""
    normalized = (text or '').strip()
    if not normalized:
        return '', []

    paragraphs = [p.strip() for p in re.split(r'\n{2,}', normalized) if p.strip()]
    snippets: list[dict[str, Any]] = []
    collected: list[str] = []
    used = 0
    for idx, para in enumerate(paragraphs):
        if used + len(para) + 2 > max_chars:
            remaining = max_chars - used
            if remaining > 120:
                piece = para[:remaining].rstrip()
                collected.append(piece)
                snippets.append({'section': idx + 1, 'excerpt': piece[:240]})
            break
        collected.append(para)
        used += len(para) + 2
        if len(snippets) < 6:
            snippets.append({'section': idx + 1, 'excerpt': para[:240]})

    return '\n\n'.join(collected), snippets


async def resolve_accessible_model_id(request: Request, user: Any, requested_model_id: Optional[str]) -> str:
    """Resolve and verify access to an available chat model."""
    models = await get_all_models(request, user=user)
    if not models:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='No AI models are currently configured. Connect Ollama or an OpenAI-compatible provider first.',
        )

    candidate_id = (requested_model_id or '').strip()
    if not candidate_id:
        user_settings = getattr(user, 'settings', None)
        ui = (user_settings.get('ui') if isinstance(user_settings, dict) else getattr(user_settings, 'ui', None)) or {}
        saved_models = ui.get('models') if isinstance(ui, dict) else None
        if isinstance(saved_models, list) and saved_models and isinstance(saved_models[0], str):
            candidate_id = saved_models[0]

    if candidate_id and candidate_id in models:
        chosen = models[candidate_id]
    else:
        chosen = next(iter(models.values()))
        candidate_id = chosen['id']

    if user.role != 'admin' and not BYPASS_MODEL_ACCESS_CONTROL:
        allowed = await check_model_access(user, chosen)
        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=ERROR_MESSAGES.ACCESS_PROHIBITED,
            )

    return candidate_id


async def run_model_prompt(
    request: Request,
    user: Any,
    model_id: str,
    system_prompt: str,
    user_prompt: str,
) -> str:
    payload = {
        'model': model_id,
        'messages': [
            {'role': 'system', 'content': system_prompt},
            {'role': 'user', 'content': user_prompt},
        ],
        'stream': False,
        'temperature': 0.3,
    }
    response = await generate_chat_completion(request, form_data=payload, user=user)
    text = extract_completion_text(response)
    if not text:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail='The selected AI model returned an empty response.',
        )
    return text


async def get_readable_file_with_text(file_id: str, user: Any, db: AsyncSession):
    file = await Files.get_file_by_id(file_id, db=db)
    if not file:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)
    if not (file.user_id == user.id or user.role == 'admin' or await has_access_to_file(file_id, 'read', user, db=db)):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)

    content = ((file.data or {}).get('content') or '').strip()
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='Document text has not been extracted or the document is empty.',
        )
    return file, content


class ConversationAnalyzeRequest(BaseModel):
    chat_id: str = Field(..., min_length=1, max_length=128)
    mode: Literal['summary', 'action_items'] = 'summary'
    language: Literal['auto', 'en', 'gu', 'hi'] = 'auto'
    model_id: Optional[str] = Field(default=None, max_length=256)


class DocumentAnalyzeRequest(BaseModel):
    file_id: str = Field(..., min_length=1, max_length=128)
    task: Literal['summary', 'key_points', 'study_notes', 'terminology', 'qa'] = 'summary'
    question: Optional[str] = Field(default=None, max_length=2000)
    language: Literal['en', 'gu', 'hi'] = 'en'
    model_id: Optional[str] = Field(default=None, max_length=256)


class StudyGenerateRequest(BaseModel):
    mode: Literal['mcq', 'flashcards', 'explain', 'practice', 'notes'] = 'mcq'
    language: Literal['en', 'gu', 'hi'] = 'en'
    difficulty: Literal['beginner', 'advanced'] = 'beginner'
    source_type: Literal['topic', 'file'] = 'topic'
    source_id: Optional[str] = Field(default=None, max_length=128)
    topic: Optional[str] = Field(default=None, max_length=500)
    count: int = Field(default=5, ge=1, le=15)
    model_id: Optional[str] = Field(default=None, max_length=256)


class StudyProgressUpdateRequest(BaseModel):
    progress: dict[str, Any] = Field(default_factory=dict)
    score: Optional[int] = Field(default=None, ge=0, le=500)
    total_questions: Optional[int] = Field(default=None, ge=0, le=500)


class ComparisonPreferenceRequest(BaseModel):
    chat_id: str = Field(..., min_length=1, max_length=128)
    message_id: str = Field(..., min_length=1, max_length=128)
    preferred_model_id: str = Field(..., min_length=1, max_length=256)
    other_model_ids: list[str] = Field(default_factory=list, max_length=10)
    reason: Optional[str] = Field(default=None, max_length=1000)


@router.get('/health')
async def hetgpt_health():
    return {
        'app': 'HETGPT',
        'tagline': 'Your AI. Your Intelligence.',
        'features': {
            'study_mode': True,
            'document_intelligence': True,
            'conversation_intelligence': True,
            'gujarati_localization': True,
        },
    }


@router.get('/documents/list')
async def list_supported_documents(
    user=Depends(get_verified_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Return user's uploaded PDF, DOCX, TXT, and MD files for Document Intelligence and Study Mode."""
    result = await Files.get_file_list(user_id=user.id, skip=0, limit=100, content=False, db=db)
    items = []
    for f in result.items:
        ext = f.filename.rsplit('.', 1)[-1].lower() if '.' in (f.filename or '') else ''
        if ext in SUPPORTED_DOC_EXTENSIONS:
            items.append(
                {
                    'id': f.id,
                    'filename': f.filename,
                    'extension': ext,
                    'size': (f.meta.size if f.meta else None),
                    'content_type': (f.meta.content_type if f.meta else None),
                    'created_at': f.created_at,
                    'updated_at': f.updated_at,
                }
            )
    return {'items': items, 'total': len(items)}


@router.post('/documents/analyze')
async def analyze_document(
    request: Request,
    form_data: DocumentAnalyzeRequest,
    user=Depends(get_verified_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Analyze an uploaded PDF, DOCX, or TXT document (summary, key points, study notes, terminology, or Q&A)."""
    file, raw_text = await get_readable_file_with_text(form_data.file_id, user, db)
    if form_data.task == 'qa' and not (form_data.question and form_data.question.strip()):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='Please enter a question to ask about this document.',
        )

    excerpt, sources = chunk_document_snippets(raw_text)
    model_id = await resolve_accessible_model_id(request, user, form_data.model_id)
    lang_rule = LANGUAGE_INSTRUCTIONS[form_data.language]

    task_prompts = {
        'summary': 'Provide a clear, well-structured executive summary with main sections and takeaways.',
        'key_points': 'Extract the most important bullet points, facts, numbers, and conclusions cleanly.',
        'study_notes': 'Create organized student study notes with headings, definitions, examples, and memory tips.',
        'terminology': 'Extract key terminology, important concepts, and clear beginner-friendly definitions.',
        'qa': f'Answer the following question strictly using the provided document and cite section numbers [Section N] where relevant.\nQuestion: {form_data.question}',
    }

    system_prompt = (
        'You are HETGPT Document Intelligence. Analyze the provided document accurately and cite section numbers '
        f'like [Section 1] when referencing specific passages. {lang_rule}'
    )
    user_prompt = (
        f'Document filename: {file.filename}\n\nTask: {task_prompts[form_data.task]}\n\nDocument Content:\n{excerpt}'
    )

    output = await run_model_prompt(request, user, model_id, system_prompt, user_prompt)
    return {
        'file_id': file.id,
        'filename': file.filename,
        'task': form_data.task,
        'language': form_data.language,
        'model_id': model_id,
        'result': output,
        'sources': sources,
        'truncated': len(raw_text) > MAX_DOC_CONTEXT_CHARS,
    }


@router.post('/conversation/analyze')
async def analyze_conversation(
    request: Request,
    form_data: ConversationAnalyzeRequest,
    user=Depends(get_verified_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Summarize a conversation or extract actionable tasks."""
    chat = await Chats.get_chat_by_id_and_user_id(form_data.chat_id, user.id, db=db)
    if not chat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)

    history = (chat.chat or {}).get('history') or {}
    messages_map = history.get('messages') or {}
    ordered: list[dict[str, Any]] = []
    if isinstance(messages_map, dict) and messages_map:
        cursor = history.get('currentId')
        seen = set()
        while cursor and cursor in messages_map and cursor not in seen:
            seen.add(cursor)
            msg = messages_map[cursor]
            ordered.append(msg)
            cursor = msg.get('parentId')
        ordered.reverse()
    if not ordered:
        ordered = (chat.chat or {}).get('messages') or []

    lines: list[str] = []
    total_chars = 0
    for m in ordered:
        if not isinstance(m, dict):
            continue
        role = m.get('role', 'user')
        content = m.get('content', '')
        if not isinstance(content, str) or not content.strip():
            continue
        line = f'{role.upper()}: {content.strip()}'
        if total_chars + len(line) > MAX_CHAT_TRANSCRIPT_CHARS:
            break
        lines.append(line)
        total_chars += len(line)

    if not lines:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='This conversation has no text messages to analyze yet.',
        )

    model_id = await resolve_accessible_model_id(request, user, form_data.model_id)
    lang_rule = LANGUAGE_INSTRUCTIONS[form_data.language]

    if form_data.mode == 'summary':
        instruction = (
            'Summarize this conversation clearly with: 1) Core Topic, 2) Key Takeaways, and 3) Decisions/Conclusions.'
        )
    else:
        instruction = (
            'Extract all concrete action items, next steps, owners (if mentioned), and follow-ups as a crisp Markdown checklist (- [ ] ...). '
            'If there are no explicit action items, suggest practical next steps clearly labeled as suggestions.'
        )

    system_prompt = f'You are HETGPT Conversation Intelligence. Be accurate, concise, and helpful. {lang_rule}'
    user_prompt = f'Conversation Title: {chat.title}\n\nTask: {instruction}\n\nTranscript:\n' + '\n\n'.join(lines)
    output = await run_model_prompt(request, user, model_id, system_prompt, user_prompt)

    return {
        'chat_id': chat.id,
        'title': chat.title,
        'mode': form_data.mode,
        'language': form_data.language,
        'model_id': model_id,
        'result': output,
    }


@router.post('/study/generate', response_model=HetgptStudySessionModel)
async def generate_study_session(
    request: Request,
    form_data: StudyGenerateRequest,
    user=Depends(get_verified_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Generate an interactive Study Mode session (MCQ, flashcards, explanation, practice exam, or notes)."""
    source_text = ''
    source_title = (form_data.topic or '').strip()

    if form_data.source_type == 'file':
        if not form_data.source_id:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Please choose a document.')
        file, raw_text = await get_readable_file_with_text(form_data.source_id, user, db)
        source_text, _ = chunk_document_snippets(raw_text, max_chars=20_000)
        source_title = source_title or file.filename
    elif not source_title:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='Please enter a topic or select a document to study.',
        )

    model_id = await resolve_accessible_model_id(request, user, form_data.model_id)
    lang_rule = LANGUAGE_INSTRUCTIONS[form_data.language]
    difficulty_note = (
        'Use clear foundational concepts, simple language, and intuitive examples suitable for beginners.'
        if form_data.difficulty == 'beginner'
        else 'Use deep conceptual rigor, edge cases, analytical reasoning, and exam-level precision.'
    )

    schema_hints = {
        'mcq': (
            f'Generate exactly {form_data.count} multiple-choice questions. Return ONLY valid JSON matching:\n'
            '{"title":"...", "questions":[{"id":"q1","question":"...","options":["A","B","C","D"],"correct_index":0,"explanation":"..."}]}'
        ),
        'flashcards': (
            f'Generate exactly {form_data.count} study flashcards. Return ONLY valid JSON matching:\n'
            '{"title":"...", "cards":[{"id":"c1","front":"Term or question","back":"Clear concise answer/explanation","hint":"Optional hint"}]}'
        ),
        'practice': (
            f'Generate exactly {form_data.count} practice exam questions (mixed short & analytical). Return ONLY valid JSON matching:\n'
            '{"title":"...", "items":[{"id":"p1","question":"...","marks":5,"hint":"...","sample_answer":"..."}]}'
        ),
        'explain': (
            'Generate a structured topic breakdown. Return ONLY valid JSON matching:\n'
            '{"title":"...", "overview":"...", "sections":[{"heading":"...","summary":"...","example":"..."}], "key_takeaways":["..."]}'
        ),
        'notes': (
            'Generate comprehensive revision study notes. Return ONLY valid JSON matching:\n'
            '{"title":"...", "markdown":"# Title\\n..."}'
        ),
    }

    system_prompt = (
        f'You are HETGPT Study Mode Tutor. {lang_rule} {difficulty_note} '
        'Output valid UTF-8 JSON with no extra prose outside the JSON block.'
    )
    context_block = f'\n\nReference Document Excerpt:\n{source_text}' if source_text else ''
    user_prompt = (
        f'Study Topic: {source_title}\nMode: {form_data.mode}\n\n{schema_hints[form_data.mode]}{context_block}'
    )

    raw_output = await run_model_prompt(request, user, model_id, system_prompt, user_prompt)
    parsed = parse_json_payload(raw_output)

    content_payload: dict[str, Any]
    total_questions: Optional[int] = None

    if parsed:
        content_payload = parsed
        if form_data.mode == 'mcq' and isinstance(parsed.get('questions'), list):
            total_questions = len(parsed['questions'])
        elif form_data.mode == 'flashcards' and isinstance(parsed.get('cards'), list):
            total_questions = len(parsed['cards'])
        elif form_data.mode == 'practice' and isinstance(parsed.get('items'), list):
            total_questions = len(parsed['items'])
    else:
        # Resilient fallback if model returned Markdown instead of JSON
        content_payload = {
            'title': source_title,
            'raw_markdown': raw_output,
            'markdown': raw_output,
        }

    session_title = str(content_payload.get('title') or source_title or 'Study Session').strip()[:200]
    created = await HetgptStudySessions.create_session(
        user_id=user.id,
        title=session_title,
        mode=form_data.mode,
        language=form_data.language,
        difficulty=form_data.difficulty,
        source_type=form_data.source_type,
        source_id=form_data.source_id,
        topic=form_data.topic,
        content=content_payload,
        total_questions=total_questions,
        db=db,
    )
    return created


@router.get('/study/sessions')
async def list_study_sessions(
    user=Depends(get_verified_user),
    db: AsyncSession = Depends(get_async_session),
):
    sessions = await HetgptStudySessions.get_sessions_by_user_id(user.id, limit=50, db=db)
    scored = [s for s in sessions if s.score is not None and (s.total_questions or 0) > 0]
    avg_accuracy = round(sum((s.score / s.total_questions) * 100 for s in scored) / len(scored), 1) if scored else None
    mastered_cards = sum(len((s.progress or {}).get('mastered_ids') or []) for s in sessions)
    revision_items = sum(len((s.progress or {}).get('revision_ids') or []) for s in sessions)

    return {
        'items': sessions,
        'stats': {
            'total_sessions': len(sessions),
            'completed_quizzes': len(scored),
            'average_accuracy': avg_accuracy,
            'mastered_cards': mastered_cards,
            'revision_items': revision_items,
        },
    }


@router.get('/study/sessions/{session_id}', response_model=HetgptStudySessionModel)
async def get_study_session(
    session_id: str,
    user=Depends(get_verified_user),
    db: AsyncSession = Depends(get_async_session),
):
    record = await HetgptStudySessions.get_session_by_id_and_user_id(session_id, user.id, db=db)
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)
    return record


@router.post('/study/sessions/{session_id}/progress', response_model=HetgptStudySessionModel)
async def update_study_session_progress(
    session_id: str,
    form_data: StudyProgressUpdateRequest,
    user=Depends(get_verified_user),
    db: AsyncSession = Depends(get_async_session),
):
    updated = await HetgptStudySessions.update_progress(
        session_id=session_id,
        user_id=user.id,
        progress=form_data.progress,
        score=form_data.score,
        total_questions=form_data.total_questions,
        db=db,
    )
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)
    return updated


@router.delete('/study/sessions/{session_id}', response_model=bool)
async def delete_study_session(
    session_id: str,
    user=Depends(get_verified_user),
    db: AsyncSession = Depends(get_async_session),
):
    deleted = await HetgptStudySessions.delete_session(session_id, user.id, db=db)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)
    return True


@router.post('/comparison/preference')
async def record_comparison_preference(
    form_data: ComparisonPreferenceRequest,
    user=Depends(get_verified_user),
    db: AsyncSession = Depends(get_async_session),
):
    """Record a user's preferred model response during multi-model comparison."""
    chat = await Chats.get_chat_by_id_and_user_id(form_data.chat_id, user.id, db=db)
    if not chat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=ERROR_MESSAGES.NOT_FOUND)

    feedback = await Feedbacks.insert_new_feedback(
        user_id=user.id,
        form_data=FeedbackForm(
            type='rating',
            data={
                'rating': 1,
                'model_id': form_data.preferred_model_id,
                'sibling_model_ids': form_data.other_model_ids,
                'reason': 'hetgpt_preferred_comparison',
                'comment': form_data.reason or '',
            },
            meta={
                'chat_id': form_data.chat_id,
                'message_id': form_data.message_id,
                'source': 'hetgpt_comparison',
            },
        ),
        db=db,
    )
    return {'status': True, 'feedback_id': feedback.id if feedback else None}
