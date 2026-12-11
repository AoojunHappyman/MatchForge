"""Independent licensed media assets; no changes to warehouse contracts."""

from alembic import op

from pitchiq.media.models import MEDIA

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    for table in MEDIA.values():
        table.create(op.get_bind())


def downgrade():
    for table in reversed(list(MEDIA.values())):
        table.drop(op.get_bind())
