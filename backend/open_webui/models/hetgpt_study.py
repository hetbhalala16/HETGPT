"""HETGPT Study Mode persistence model and async CRUD helpers."""

from __future__ import annotations

import logging
import time
import uuid
from typing import Any, Literal, Optional

from open_webui.internal.db import Base, get_async_db_context
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import JSON, BigInteger, Column, Integer, String, Text, delete, select
from sqlalchemy.ext.asyncio import AsyncSession

log = logging.getLogger(__name__)


class HetgptStudySession(Base):
    """Stores a user's generated study session (quiz, flashcards, explanation, practice, notes)."""

    __tablename__ = 'hetgpt_study_session'

    id = Column(String, primary_key=True)
    user_id = Column(String, index=True, nullable=False)
    title = Column(Text, nullable=False)
    mode = Column(String, nullable=False)  # mcq | flashcards | explain | practice | notes
    language = Column(String, default='en', nullable=False)  # en | gu | hi
    difficulty = Column(String, default='beginner', nullable=False)  # beginner | advanced
    source_type = Column(String, default='topic', nullable=False)  # topic | file
    source_id = Column(String, nullable=True)
    topic = Column(Text, nullable=True)
    content = Column(JSON, nullable=True)
    progress = Column(JSON, nullable=True)
    score = Column(Integer, nullable=True)
    total_questions = Column(Integer, nullable=True)
    created_at = Column(BigInteger, index=True, nullable=False)
    updated_at = Column(BigInteger, nullable=False)


class HetgptStudySessionModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    title: str
    mode: Literal['mcq', 'flashcards', 'explain', 'practice', 'notes']
    language: Literal['en', 'gu', 'hi'] = 'en'
    difficulty: Literal['beginner', 'advanced'] = 'beginner'
    source_type: Literal['topic', 'file'] = 'topic'
    source_id: Optional[str] = None
    topic: Optional[str] = None
    content: dict[str, Any] = Field(default_factory=dict)
    progress: dict[str, Any] = Field(default_factory=dict)
    score: Optional[int] = None
    total_questions: Optional[int] = None
    created_at: int
    updated_at: int


class HetgptStudySessionsTable:
    async def create_session(
        self,
        *,
        user_id: str,
        title: str,
        mode: str,
        language: str,
        difficulty: str,
        source_type: str,
        source_id: Optional[str],
        topic: Optional[str],
        content: dict[str, Any],
        total_questions: Optional[int] = None,
        db: Optional[AsyncSession] = None,
    ) -> HetgptStudySessionModel:
        now = int(time.time())
        record = HetgptStudySession(
            id=str(uuid.uuid4()),
            user_id=user_id,
            title=title[:300],
            mode=mode,
            language=language,
            difficulty=difficulty,
            source_type=source_type,
            source_id=source_id,
            topic=topic,
            content=content or {},
            progress={'completed_ids': [], 'mastered_ids': [], 'revision_ids': [], 'answers': {}},
            score=None,
            total_questions=total_questions,
            created_at=now,
            updated_at=now,
        )
        async with get_async_db_context(db) as session:
            session.add(record)
            await session.commit()
            await session.refresh(record)
            return HetgptStudySessionModel.model_validate(record)

    async def get_sessions_by_user_id(
        self,
        user_id: str,
        limit: int = 40,
        db: Optional[AsyncSession] = None,
    ) -> list[HetgptStudySessionModel]:
        async with get_async_db_context(db) as session:
            stmt = (
                select(HetgptStudySession)
                .where(HetgptStudySession.user_id == user_id)
                .order_by(HetgptStudySession.updated_at.desc(), HetgptStudySession.created_at.desc())
                .limit(limit)
            )
            rows = (await session.execute(stmt)).scalars().all()
            return [HetgptStudySessionModel.model_validate(row) for row in rows]

    async def get_session_by_id_and_user_id(
        self,
        session_id: str,
        user_id: str,
        db: Optional[AsyncSession] = None,
    ) -> Optional[HetgptStudySessionModel]:
        async with get_async_db_context(db) as session:
            stmt = select(HetgptStudySession).where(
                HetgptStudySession.id == session_id,
                HetgptStudySession.user_id == user_id,
            )
            row = (await session.execute(stmt)).scalars().first()
            return HetgptStudySessionModel.model_validate(row) if row else None

    async def update_progress(
        self,
        *,
        session_id: str,
        user_id: str,
        progress: dict[str, Any],
        score: Optional[int] = None,
        total_questions: Optional[int] = None,
        db: Optional[AsyncSession] = None,
    ) -> Optional[HetgptStudySessionModel]:
        async with get_async_db_context(db) as session:
            stmt = select(HetgptStudySession).where(
                HetgptStudySession.id == session_id,
                HetgptStudySession.user_id == user_id,
            )
            row = (await session.execute(stmt)).scalars().first()
            if not row:
                return None

            row.progress = {**(row.progress or {}), **(progress or {})}
            if score is not None:
                row.score = score
            if total_questions is not None:
                row.total_questions = total_questions
            row.updated_at = int(time.time())
            await session.commit()
            await session.refresh(row)
            return HetgptStudySessionModel.model_validate(row)

    async def delete_session(
        self,
        session_id: str,
        user_id: str,
        db: Optional[AsyncSession] = None,
    ) -> bool:
        async with get_async_db_context(db) as session:
            res = await session.execute(
                delete(HetgptStudySession).where(
                    HetgptStudySession.id == session_id,
                    HetgptStudySession.user_id == user_id,
                )
            )
            await session.commit()
            return bool(res.rowcount)


HetgptStudySessions = HetgptStudySessionsTable()
