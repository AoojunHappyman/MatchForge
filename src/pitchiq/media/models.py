import sqlalchemy as sa

from pitchiq.warehouse.mappings import TABLES

metadata = sa.MetaData()


def media_table(kind):
    key = f"{kind}_id"
    return sa.Table(
        f"{kind}_media",
        metadata,
        sa.Column("media_id", sa.String(64), primary_key=True),
        sa.Column(key, sa.BigInteger, sa.ForeignKey(TABLES[f"dim_{kind}s"].c[key]), nullable=False),
        sa.Column("external_entity_id", sa.Text, nullable=False),
        *([sa.Column("country_code", sa.String(8))] if kind == "team" else []),
        sa.Column("asset_type", sa.String(20), nullable=False),
        sa.Column("image_url", sa.Text),
        sa.Column("source_url", sa.Text),
        sa.Column("license", sa.Text),
        sa.Column("license_url", sa.Text),
        sa.Column("attribution", sa.Text),
        sa.Column("author", sa.Text),
        sa.Column("verification_status", sa.String(20), nullable=False),
        sa.Column("verified_at", sa.DateTime(timezone=True)),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("is_primary", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.CheckConstraint(
            "verification_status IN ('verified','pending_review','rejected','unavailable')"
        ),
        sa.CheckConstraint("asset_type IN ('portrait','flag','crest','team_photo')"),
        sa.CheckConstraint(
            "verification_status <> 'verified' OR (image_url IS NOT NULL AND license IS NOT NULL "
            "AND source_url IS NOT NULL AND verified_at IS NOT NULL)"
        ),
    )


MEDIA = {kind: media_table(kind) for kind in ("player", "team")}
for kind, table in MEDIA.items():
    sa.Index(
        f"uq_{kind}_primary_media",
        table.c[f"{kind}_id"],
        table.c.asset_type,
        unique=True,
        postgresql_where=table.c.is_primary,
    )
