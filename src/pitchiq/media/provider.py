"""Bounded Wikimedia metadata client; no arbitrary URLs or HTML are served."""

import hashlib
import html
import json
import re
import time
from pathlib import Path
from urllib.parse import urlsplit

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


def plain(value):
    return html.unescape(re.sub(r"<[^>]+>", "", value or "")).strip()[:2000]


def allowed_url(value, image=False):
    try:
        parsed = urlsplit(value or "")
        port = parsed.port
    except ValueError:
        return False
    hosts = (
        {"upload.wikimedia.org", "thumb.wikimedia.org"}
        if image
        else {
            "commons.wikimedia.org",
            "www.wikidata.org",
            "creativecommons.org",
            "en.wikipedia.org",
            "www.gnu.org",
        }
    )
    return (
        parsed.scheme == "https"
        and parsed.hostname in hosts
        and not parsed.username
        and port in (None, 443)
    )


class Wikimedia:
    def __init__(self, cache=Path("data/media/cache"), interval=0.25, timeout=30):
        self.cache, self.interval, self.timeout = Path(cache), interval, timeout
        self.cache.mkdir(parents=True, exist_ok=True)
        self.session = requests.Session()
        self.session.headers["User-Agent"] = (
            "MatchForge/0.1 (https://github.com/AoojunHappyman/MatchForge; media research)"
        )
        self.session.mount(
            "https://",
            HTTPAdapter(
                max_retries=Retry(
                    total=3,
                    backoff_factor=1,
                    status_forcelist=[429, 500, 502, 503, 504],
                    allowed_methods=["GET"],
                    respect_retry_after_header=True,
                )
            ),
        )

    def get(self, url, params=None):
        if not allowed_url(url):
            raise ValueError("Unapproved metadata host")
        key = hashlib.sha256((url + json.dumps(params, sort_keys=True)).encode()).hexdigest()
        path = self.cache / f"{key}.json"
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
        time.sleep(self.interval)
        response = self.session.get(url, params=params, timeout=self.timeout, allow_redirects=False)
        response.raise_for_status()
        if response.is_redirect:
            raise ValueError("Provider redirect refused")
        data = response.json()
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return data

    def entity(self, qid):
        if not re.fullmatch(r"Q[1-9][0-9]*", qid):
            raise ValueError("Invalid Wikidata identifier")
        return self.get(f"https://www.wikidata.org/wiki/Special:EntityData/{qid}.json")["entities"][
            qid
        ]

    def asset(self, filename):
        data = self.get(
            "https://commons.wikimedia.org/w/api.php",
            {
                "action": "query",
                "format": "json",
                "titles": "File:" + filename,
                "prop": "imageinfo",
                "iiprop": "url|extmetadata",
                "iiurlwidth": 640,
            },
        )
        info = next(iter(data["query"]["pages"].values()))["imageinfo"][0]
        meta = info["extmetadata"]

        def val(name):
            return plain(meta.get(name, {}).get("value", ""))

        license_name = val("LicenseShortName")
        if not (
            re.fullmatch(r"CC BY(?:-SA)? (?:[1-4]\.0|2\.5)", license_name)
            or license_name in ("Public domain", "CC0")
        ):
            raise ValueError("License requires manual review")
        url = info.get("thumburl", info["url"])
        source = info["descriptionurl"]
        license_url = val("LicenseUrl") or "https://creativecommons.org/publicdomain/mark/1.0/"
        if license_url.startswith("//"):
            license_url = "https:" + license_url
        if not (allowed_url(url, image=True) and allowed_url(source) and allowed_url(license_url)):
            raise ValueError("Unapproved asset URL")
        author = val("Artist") or val("Credit")
        if not author:
            raise ValueError("Missing author attribution")
        return dict(
            image_url=url,
            source_url=source,
            license=license_name,
            license_url=license_url,
            author=author,
            attribution=f"{author} · {license_name}",
        )
