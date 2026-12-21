"""add hetgpt study sessions

Revision ID: b9f4e2a1c3d8
Revises: a8c3e5f2d917
Create Date: 2026-12-21 09:20:00

Adds the hetgpt_study_session table for quizzes, flashcards, explanations, practice sets, and revision progress.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = 'b9f4e2a1c3d8'
down_revision: str | None = 'a8c3e5f2d917'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    if 'hetgpt_study_session' not in sa.inspect(op.get_bind()).get_table_names():
        op.create_table(
            'hetgpt_study_session',
            sa.Column('id', sa.String(), primary_key=True, nullable=False),
            sa.Column('user_id', sa.String(), nullable=False),
            sa.Column('title', sa.Text(), nullable=False),
            sa.Column('mode', sa.String(), nullable=False),
            sa.Column('language', sa.String(), nullable=False, server_default='en'),
            sa.Column('difficulty', sa.String(), nullable=False, server_default='beginner'),
            sa.Column('source_type', sa.String(), nullable=False, server_default='topic'),
            sa.Column('source_id', sa.String(), nullable=True),
            sa.Column('topic', sa.Text(), nullable=True),
            sa.Column('content', sa.JSON(), nullable=True),
            sa.Column('progress', sa.JSON(), nullable=True),
            sa.Column('score', sa.Integer(), nullable=True),
            sa.Column('total_questions', sa.Integer(), nullable=True),
            sa.Column('created_at', sa.BigInteger(), nullable=False),
            sa.Column('updated_at', sa.BigInteger(), nullable=False),
        )
        op.create_index('ix_hetgpt_study_session_user_id', 'hetgpt_study_session', ['user_id'])
        op.create_index('ix_hetgpt_study_session_created_at', 'hetgpt_study_session', ['created_at'])


def downgrade() -> None:
    op.drop_index('ix_hetgpt_study_session_created_at', table_name='hetgpt_study_session')
    op.drop_index('ix_hetgpt_study_session_user_id', table_name='hetgpt_study_session')
    op.drop_table('hetgpt_study_session')
