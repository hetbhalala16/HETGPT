"""Comprehensive backend verification tests for HETGPT features."""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

# Isolate test database & environment before importing Open WebUI / HETGPT modules
TEST_DATA_DIR = tempfile.mkdtemp(prefix='hetgpt_pytest_')
os.environ['USE_SLIM_DOCKER'] = 'true'
os.environ['DATA_DIR'] = TEST_DATA_DIR
os.environ['WEBUI_SECRET_KEY'] = 'hetgpt-pytest-secret-key-minimum-32bytes-2026'
os.environ['ENABLE_SIGNUP'] = 'true'
os.environ['DEFAULT_USER_ROLE'] = 'user'

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi.testclient import TestClient  # noqa: E402
from open_webui.main import app  # noqa: E402
from open_webui.models.chat_messages import ChatMessages  # noqa: E402
from open_webui.routers.hetgpt import chunk_document_snippets, parse_json_payload  # noqa: E402
from open_webui.utils.memory import memory_context_enabled  # noqa: E402
import pytest  # noqa: E402


@pytest.fixture(scope='module')
def client():
    with TestClient(app) as test_client:
        yield test_client


def _signup_admin(client: TestClient, name: str, email: str, password: str = 'HetgptStrongPass!2026') -> dict:
    res = client.post(
        '/api/v1/auths/signup',
        json={'name': name, 'email': email, 'password': password},
    )
    assert res.status_code == 200, res.text
    return res.json()


def _create_user(
    client: TestClient,
    admin_headers: dict[str, str],
    name: str,
    email: str,
    password: str = 'HetgptUserPass!2026',
) -> dict:
    res = client.post(
        '/api/v1/auths/add',
        headers=admin_headers,
        json={'name': name, 'email': email, 'password': password, 'role': 'user'},
    )
    assert res.status_code == 200, res.text
    signin = client.post('/api/v1/auths/signin', json={'email': email, 'password': password})
    assert signin.status_code == 200, signin.text
    return signin.json()


def test_branding_and_health(client: TestClient):
    health = client.get('/api/v1/hetgpt/health')
    assert health.status_code == 200
    body = health.json()
    assert body['app'] == 'HETGPT'
    assert body['tagline'] == 'Your AI. Your Intelligence.'
    assert body['features']['study_mode'] is True
    assert body['features']['gujarati_localization'] is True

    cfg = client.get('/api/config')
    assert cfg.status_code == 200
    assert cfg.json()['name'] == 'HETGPT'

    manifest = client.get('/manifest.json')
    assert manifest.status_code == 200
    assert manifest.json()['short_name'] == 'HETGPT'


def test_parse_helpers():
    raw = 'Here is JSON:\n```json\n{"title": "Cell Biology", "questions": [{"id": "q1"}]}\n```'
    parsed = parse_json_payload(raw)
    assert parsed is not None
    assert parsed['title'] == 'Cell Biology'
    assert len(parsed['questions']) == 1

    excerpt, sources = chunk_document_snippets('Paragraph one.\n\nParagraph two details.')
    assert 'Paragraph one.' in excerpt
    assert len(sources) == 2
    assert sources[0]['section'] == 1


@pytest.mark.asyncio
async def test_memory_pause_and_private_mode_enforcement():
    active_user = SimpleNamespace(id='u1', role='admin', settings={'ui': {'memoryPaused': False}})
    paused_user = SimpleNamespace(id='u1', role='admin', settings={'ui': {'memoryPaused': True}})

    with patch('open_webui.utils.memory.Config.get', new=AsyncMock(return_value=True)):
        assert await memory_context_enabled(active_user, {'memory': True}) is True
        assert await memory_context_enabled(active_user, {'memory': True, 'private_mode': True}) is False
        assert await memory_context_enabled(paused_user, {'memory': True}) is False


def test_end_to_end_authenticated_hetgpt_workflows(client: TestClient):
    # 1. Signup first admin & verify signin + unauthenticated rejection + second user creation
    primary = _signup_admin(client, 'Het Patel', 'het@example.com')
    primary_headers = {'Authorization': f'Bearer {primary["token"]}'}

    signin = client.post(
        '/api/v1/auths/signin',
        json={'email': 'het@example.com', 'password': 'HetgptStrongPass!2026'},
    )
    assert signin.status_code == 200
    assert signin.json()['token']
    assert client.get('/api/v1/hetgpt/study/sessions').status_code == 401

    secondary = _create_user(client, primary_headers, 'Other User', 'other@example.com')
    secondary_headers = {'Authorization': f'Bearer {secondary["token"]}'}

    # Models endpoint responds cleanly even with no live Ollama daemon
    models_res = client.get('/api/models', headers=primary_headers)
    assert models_res.status_code == 200
    assert 'data' in models_res.json()

    # 2. Study Mode: generate Gujarati MCQ quiz (mocking upstream model completion), score, check stats, delete
    mcq_json = (
        '{"title":"Gujarati Science Quiz","questions":['
        '{"id":"q1","question":"પાણીનું રાસાયણિક સૂત્ર શું છે?","options":["CO2","H2O","O2","NaCl"],"correct_index":1,"explanation":"Water is H2O."},'
        '{"id":"q2","question":"પ્રકાશસંશ્લેષણ ક્યાં થાય છે?","options":["Chloroplast","Nucleus","Ribosome","Wall"],"correct_index":0,"explanation":"In chloroplasts."}'
        ']}'
    )
    with (
        patch('open_webui.routers.hetgpt.resolve_accessible_model_id', new=AsyncMock(return_value='hetgpt-test-model')),
        patch('open_webui.routers.hetgpt.run_model_prompt', new=AsyncMock(return_value=mcq_json)),
    ):
        gen_res = client.post(
            '/api/v1/hetgpt/study/generate',
            headers=primary_headers,
            json={
                'mode': 'mcq',
                'language': 'gu',
                'difficulty': 'beginner',
                'source_type': 'topic',
                'topic': 'Science Basics',
                'count': 2,
            },
        )
    assert gen_res.status_code == 200, gen_res.text
    study_session = gen_res.json()
    session_id = study_session['id']
    assert study_session['language'] == 'gu'
    assert study_session['total_questions'] == 2

    prog_res = client.post(
        f'/api/v1/hetgpt/study/sessions/{session_id}/progress',
        headers=primary_headers,
        json={'score': 1, 'total_questions': 2, 'progress': {'revision_ids': ['q2']}},
    )
    assert prog_res.status_code == 200
    assert prog_res.json()['score'] == 1

    list_res = client.get('/api/v1/hetgpt/study/sessions', headers=primary_headers)
    assert list_res.status_code == 200
    assert list_res.json()['stats']['completed_quizzes'] == 1
    assert list_res.json()['stats']['average_accuracy'] == 50.0
    assert list_res.json()['stats']['revision_items'] == 1

    # Cross-user isolation on study session
    assert client.get(f'/api/v1/hetgpt/study/sessions/{session_id}', headers=secondary_headers).status_code == 404
    assert client.delete(f'/api/v1/hetgpt/study/sessions/{session_id}', headers=primary_headers).status_code == 200

    # 3. Document Intelligence: upload real TXT file via /api/v1/files/ and analyze
    upload_res = client.post(
        '/api/v1/files/?process=true',
        headers=primary_headers,
        files={
            'file': (
                'physics_notes.txt',
                b'Solar energy powers photosynthesis.\n\nChlorophyll absorbs sunlight.',
                'text/plain',
            )
        },
    )
    assert upload_res.status_code == 200, upload_res.text
    doc_id = upload_res.json()['id']

    docs_res = client.get('/api/v1/hetgpt/documents/list', headers=primary_headers)
    assert docs_res.status_code == 200
    assert any(item['id'] == doc_id for item in docs_res.json()['items'])

    # Empty QA question returns 400 validation error
    bad_qa = client.post(
        '/api/v1/hetgpt/documents/analyze',
        headers=primary_headers,
        json={'file_id': doc_id, 'task': 'qa', 'question': '   ', 'language': 'en'},
    )
    assert bad_qa.status_code == 400

    with (
        patch('open_webui.routers.hetgpt.resolve_accessible_model_id', new=AsyncMock(return_value='hetgpt-test-model')),
        patch(
            'open_webui.routers.hetgpt.run_model_prompt',
            new=AsyncMock(return_value='Summary [Section 1]: Solar energy.'),
        ),
    ):
        doc_analysis = client.post(
            '/api/v1/hetgpt/documents/analyze',
            headers=primary_headers,
            json={'file_id': doc_id, 'task': 'summary', 'language': 'en'},
        )
    assert doc_analysis.status_code == 200, doc_analysis.text
    assert 'Solar energy' in doc_analysis.json()['result']
    assert len(doc_analysis.json()['sources']) >= 1

    # Cross-user access denial on documents
    cross_doc = client.post(
        '/api/v1/hetgpt/documents/analyze',
        headers=secondary_headers,
        json={'file_id': doc_id, 'task': 'summary', 'language': 'en'},
    )
    assert cross_doc.status_code == 404

    # 4. Create real chat with token/cost logs and test Conversation Intelligence + Multi-Model Preference + Usage Dashboard
    chat_create = client.post(
        '/api/v1/chats/new',
        headers=primary_headers,
        json={
            'chat': {
                'title': 'Project Planning',
                'history': {
                    'currentId': 'a-msg-cost',
                    'messages': {
                        'u-msg-1': {
                            'id': 'u-msg-1',
                            'role': 'user',
                            'content': 'We need tests today.',
                            'parentId': None,
                            'childrenIds': ['a-msg-nocost', 'a-msg-cost'],
                        },
                        'a-msg-nocost': {
                            'id': 'a-msg-nocost',
                            'role': 'assistant',
                            'model': 'model-no-billing',
                            'content': 'hello',
                            'parentId': 'u-msg-1',
                            'usage': {'input_tokens': 100, 'output_tokens': 50},
                            'done': True,
                        },
                        'a-msg-cost': {
                            'id': 'a-msg-cost',
                            'role': 'assistant',
                            'model': 'model-with-billing',
                            'content': 'world',
                            'parentId': 'u-msg-1',
                            'usage': {'input_tokens': 200, 'output_tokens': 80, 'total_cost': 0.0125},
                            'done': True,
                        },
                    },
                },
            }
        },
    )
    assert chat_create.status_code == 200, chat_create.text
    chat_id = chat_create.json()['id']

    with (
        patch('open_webui.routers.hetgpt.resolve_accessible_model_id', new=AsyncMock(return_value='hetgpt-test-model')),
        patch('open_webui.routers.hetgpt.run_model_prompt', new=AsyncMock(return_value='- [ ] Write tests today')),
    ):
        conv_res = client.post(
            '/api/v1/hetgpt/conversation/analyze',
            headers=primary_headers,
            json={'chat_id': chat_id, 'mode': 'action_items', 'language': 'en'},
        )
    assert conv_res.status_code == 200
    assert 'Write tests today' in conv_res.json()['result']

    pref_res = client.post(
        '/api/v1/hetgpt/comparison/preference',
        headers=primary_headers,
        json={
            'chat_id': chat_id,
            'message_id': 'a-msg-cost',
            'preferred_model_id': 'model-with-billing',
            'other_model_ids': ['model-no-billing'],
        },
    )
    assert pref_res.status_code == 200
    assert pref_res.json()['status'] is True

    # Verify Usage Dashboard Cost Integrity via API (checks real ChatMessage backfill / DB query without fabrication)
    usage_primary = client.get('/api/v1/users/usage', headers=primary_headers)
    assert usage_primary.status_code == 200, usage_primary.text
    u_data = usage_primary.json()
    assert u_data['totals']['input_tokens'] == 300
    assert u_data['totals']['output_tokens'] == 130
    assert u_data['totals']['messages_with_cost'] == 1
    assert u_data['totals']['reported_cost'] == pytest.approx(0.0125)
    by_model = {m['model_id']: m for m in u_data['top_models']}
    assert by_model['model-no-billing']['reported_cost'] is None
    assert by_model['model-no-billing']['messages_with_cost'] == 0
    assert by_model['model-with-billing']['reported_cost'] == pytest.approx(0.0125)

    # Secondary user has zero usage and cost stays None (never fabricated)
    usage_secondary = client.get('/api/v1/users/usage', headers=secondary_headers)
    assert usage_secondary.status_code == 200
    assert usage_secondary.json()['totals']['reported_cost'] is None
    assert usage_secondary.json()['totals']['messages_with_cost'] == 0

    # 5. Prompt Favorites & Category Metadata
    prompt_res = client.post(
        '/api/v1/prompts/create',
        headers=primary_headers,
        json={
            'command': 'guj-study',
            'name': 'Gujarati Study Helper',
            'content': 'Explain {{topic}}',
            'tags': ['study'],
            'meta': {'category': 'Gujarati'},
        },
    )
    assert prompt_res.status_code == 200, prompt_res.text
    pid = prompt_res.json()['id']

    fav_res = client.post(f'/api/v1/prompts/id/{pid}/favorite', headers=primary_headers, json={'favorite': True})
    assert fav_res.status_code == 200
    assert pid in fav_res.json()['favorites']

    meta_res = client.post(
        f'/api/v1/prompts/id/{pid}/update/meta',
        headers=primary_headers,
        json={'name': 'Gujarati Tutor', 'command': 'guj-study', 'tags': ['study'], 'meta': {'category': 'Study'}},
    )
    assert meta_res.status_code == 200
    assert meta_res.json()['meta']['category'] == 'Study'
