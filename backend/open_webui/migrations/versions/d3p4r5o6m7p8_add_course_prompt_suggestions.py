"""Add prompt_suggestions column to course table

Revision ID: d3p4r5o6m7p8
Revises: c0u1r2s3e4f5
Create Date: 2026-12-20 00:00:00.000000

Stores the example prompts shown on the new-chat screen while a course is
selected. Single down_revision keeps `alembic heads` at one head.
"""

from alembic import op
import sqlalchemy as sa

revision = 'd3p4r5o6m7p8'
down_revision = 'c0u1r2s3e4f5'
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if 'course' not in inspector.get_table_names():
        return
    columns = {column['name'] for column in inspector.get_columns('course')}
    if 'prompt_suggestions' not in columns:
        op.add_column('course', sa.Column('prompt_suggestions', sa.JSON(), nullable=True))


def downgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if 'course' not in inspector.get_table_names():
        return
    columns = {column['name'] for column in inspector.get_columns('course')}
    if 'prompt_suggestions' in columns:
        op.drop_column('course', 'prompt_suggestions')
