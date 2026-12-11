from datetime import UTC, datetime

import pytest

from pitchiq.media.enrich import normalized, resolve_player
from pitchiq.media.provider import allowed_url, plain


@pytest.mark.parametrize(
    "url",
    [
        "http://upload.wikimedia.org/a",
        "https://evil.test/a",
        "https://upload.wikimedia.org.evil.test/a",
        "https://user@upload.wikimedia.org/a",
        "file:///etc/passwd",
        "https://127.0.0.1/a",
    ],
)
def test_reject_unsafe_image_hosts(url):
    assert not allowed_url(url, image=True)


def test_media_text_and_unicode():
    assert plain("<b>Author</b> &amp; team") == "Author & team"
    assert normalized(" Kylian Mbappé ") == normalized("Kylian Mbappe")
    assert allowed_url("https://thumb.wikimedia.org/wikipedia/commons/a.jpg", image=True)
    assert not allowed_url("https://upload.wikimedia.org:invalid/a.jpg", image=True)


def test_verified_alias_and_nationality():
    class Provider:
        def entity(self, qid):
            return {
                "labels": {"en": {"value": "Player"}},
                "aliases": {"en": [{"value": "Pláyer Alias"}]},
                "claims": {
                    "P27": [{"mainsnak": {"datavalue": {"value": {"id": "Q142"}}}}],
                    "P18": [{"mainsnak": {"datavalue": {"value": "Portrait.jpg"}}}],
                },
            }

    mapping = dict(
        statsbomb_name="Player",
        qid="Q1",
        external_name="Player Alias",
        country_qid="Q142",
        team_name="France",
    )
    row = dict(player_name="Player", team_name="France")
    assert resolve_player(Provider(), mapping, row) == "Portrait.jpg"
    with pytest.raises(ValueError, match="Nationality"):
        resolve_player(Provider(), {**mapping, "country_qid": "Q29"}, row)


def test_ambiguous_mapping_is_not_verified():
    class Provider:
        def entity(self, qid):
            return {"labels": {"en": {"value": "Other person"}}, "claims": {}}

    with pytest.raises(ValueError, match="External name"):
        resolve_player(
            Provider(),
            {"statsbomb_name": "Player", "qid": "Q1", "external_name": "Player"},
            {"player_name": "Player"},
        )


def test_idempotent_write_does_not_update_timestamp():
    from pitchiq.media.enrich import upsert_asset

    now = datetime.now(UTC)
    values = dict(
        player_id=1,
        asset_type="portrait",
        source_url="https://commons.wikimedia.org/wiki/File:A",
        image_url="https://upload.wikimedia.org/a",
        is_primary=True,
    )

    class Result:
        def mappings(self):
            return self

        def first(self):
            return dict(values, updated_at=now)

    class Connection:
        calls = 0

        def execute(self, statement):
            self.calls += 1
            return Result()

    conn = Connection()
    assert not upsert_asset(conn, "player", values)
    assert conn.calls == 1
