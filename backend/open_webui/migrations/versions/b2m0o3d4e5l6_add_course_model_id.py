"""Add model_id column to course table

Revision ID: b2m0o3d4e5l6
Revises: a1c0u2r3s4e5
Create Date: 2026-06-01 00:00:00.000000

Pins a course to a specific LLM model. Single down_revision to keep
`alembic heads` resolving to one head (see prior multi-head merge).
"""

from alembic import op
import sqlalchemy as sa

revision = 'b2m0o3d4e5l6'
down_revision = 'a1c0u2r3s4e5'
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if 'course' not in inspector.get_table_names():
        return
    columns = {column['name'] for column in inspector.get_columns('course')}
    if 'model_id' not in columns:
        op.add_column('course', sa.Column('model_id', sa.Text(), nullable=True))


def downgrade():
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if 'course' not in inspector.get_table_names():
        return
    columns = {column['name'] for column in inspector.get_columns('course')}
    if 'model_id' in columns:
        op.drop_column('course', 'model_id')
