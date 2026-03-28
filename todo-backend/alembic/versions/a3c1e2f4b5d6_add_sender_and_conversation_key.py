"""add_sender_and_conversation_key

Revision ID: a3c1e2f4b5d6
Revises: f9cece9fe69a
Create Date: 2026-03-28 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

revision = 'a3c1e2f4b5d6'
down_revision = 'f9cece9fe69a'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('messages', sa.Column('sender_name', sa.String(256), nullable=True))
    op.add_column('messages', sa.Column('conversation_key', sa.String(512), nullable=True))
    op.create_index('ix_messages_conversation_key', 'messages', ['conversation_key'])


def downgrade() -> None:
    op.drop_index('ix_messages_conversation_key', table_name='messages')
    op.drop_column('messages', 'conversation_key')
    op.drop_column('messages', 'sender_name')
