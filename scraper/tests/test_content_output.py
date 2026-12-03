"""Sanity checks on the committed live snapshot in content/ (offline; skipped if absent)."""
import json
from pathlib import Path

import pytest

CONTENT = Path(__file__).resolve().parents[2] / "content"
pytestmark = pytest.mark.skipif(not (CONTENT / "site.json").exists(), reason="no content/ snapshot")

PAGE_KEYS = {"url", "title", "meta_description", "og", "canonical", "lang", "headings", "blocks", "links",
             "images", "videos", "iframes", "forms", "json_ld", "final_url", "slug", "fetched_at",
             "status_code", "duplicate_of"}
BLOCK_TYPES = {"heading", "paragraph", "list", "blockquote", "image", "video", "table", "button"}
MAGIC = [b"\xff\xd8\xff", b"\x89PNG", b"GIF8", b"RIFF", b"<svg", b"<?xml", b"\x00\x00\x00", b"\x00\x00\x01\x00"]


def _site():
    return json.loads((CONTENT / "site.json").read_text(encoding="utf-8"))


def test_pages_match_schema():
    site = _site()
    files = sorted((CONTENT / "pages").glob("*.json"))
    assert files and len(files) == len(site["pages"])
    for f in files:
        d = json.loads(f.read_text(encoding="utf-8"))
        assert set(d) == PAGE_KEYS, f.name
        assert d["slug"] == f.stem and d["status_code"] == 200
        assert d["blocks"], f"{f.name} has no blocks"
        assert all(b["type"] in BLOCK_TYPES for b in d["blocks"])
        assert set(d["og"]) == {"title", "description", "image", "type", "site_name"}
        for img in d["images"]:
            assert {"url", "alt", "source", "local"} <= set(img)
        assert (CONTENT / "pages" / f"{f.stem}.md").stat().st_size > 0
        assert (CONTENT / "raw" / f"{f.stem}.html").stat().st_size > 0
        assert "�" not in f.read_text(encoding="utf-8")


def test_media_manifest_consistent_and_real_images():
    site = _site()
    manifest = json.loads((CONTENT / "media/manifest.json").read_text(encoding="utf-8"))
    by_file = {m["file"]: m for m in manifest}
    assert len(by_file) == len(manifest) == site["media_count"]
    assert sum(m["bytes"] for m in manifest) == site["media_bytes"]
    assert [m["file"] for m in manifest] == sorted(by_file)
    on_disk = {p.name for p in (CONTENT / "media").iterdir() if p.name != "manifest.json"}
    assert on_disk == set(by_file)  # no orphans, no temp files
    for m in manifest:
        p = CONTENT / "media" / m["file"]
        assert p.stat().st_size == m["bytes"] > 0
        head = p.read_bytes()[:16]
        if (m["content_type"] or "").startswith("image/"):
            assert any(head.startswith(s) for s in MAGIC), (m["file"], head)
            assert not head.lstrip().lower().startswith((b"<!doctype", b"<html")), m["file"]


def test_site_json_images_in_manifest_and_on_disk():
    manifest = {m["file"] for m in json.loads((CONTENT / "media/manifest.json").read_text(encoding="utf-8"))}
    site = _site()
    locals_ = []
    if site["logo"]["local"]:
        locals_.append(site["logo"]["local"])
    for entry in site["pages"]:
        page = json.loads((CONTENT / entry["json"]).read_text(encoding="utf-8"))
        locals_ += [i["local"] for i in page["images"] if i["local"]]
        locals_ += [b["local"] for b in page["blocks"] if b["type"] == "image" and b.get("local")]
    assert locals_
    for loc in locals_:
        assert loc.startswith("media/") and loc[6:] in manifest and (CONTENT / loc).is_file(), loc


def test_markdown_reads_sensibly():
    for entry in _site()["pages"]:
        md = (CONTENT / entry["md"]).read_text(encoding="utf-8")
        assert md.startswith("---\ntitle: ") and "\n---\n\n" in md and md.endswith("\n") and not md.endswith("\n\n")
        assert "## Links" in md
        for line in md.splitlines():
            if line.startswith("!["):  # relative image links must resolve
                target = line.split("](", 1)[1].rstrip(")")
                if target.startswith("../"):
                    assert (CONTENT / "pages" / target).resolve().is_file(), target
