"""Merge the course migrations with the current head

Revision ID: c0u1r2s3e4f5
Revises: b2m0o3d4e5l6, a8c3e5f2d917
Create Date: 2026-12-18 00:00:00.000000

Keeps the course revision ids stable for existing installations (which are
already stamped with b2m0o3d4e5l6) while joining them with the current head
of this release, so `alembic upgrade head` resolves to a single head.
"""

from alembic import op

revision = 'c0u1r2s3e4f5'
down_revision = ('b2m0o3d4e5l6', 'a8c3e5f2d917')
branch_labels = None
depends_on = None


def upgrade():
    pass


def downgrade():
    pass
