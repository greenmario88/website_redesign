"""Page dict -> Markdown."""
import json


def _cell(text) -> str:
    return str(text).replace("|", "\\|")


def _block(b: dict) -> str:
    t = b["type"]
    if t == "heading":
        return "#" * b["level"] + " " + b["text"]
    if t == "paragraph":
        return b["text"]
    if t == "list":
        if b.get("ordered"):
            return "\n".join(f"{i}. {x}" for i, x in enumerate(b["items"], 1))
        return "\n".join(f"- {x}" for x in b["items"])
    if t == "blockquote":
        return "> " + b["text"]
    if t == "image":
        target = f"../{b['local']}" if b.get("local") else b["url"]
        return f"![{b.get('alt', '')}]({target})"
    if t == "video":
        return f"[Video]({b['url']})"
    if t == "table":
        rows = b["rows"]
        width = max(len(r) for r in rows)
        rows = [r + [""] * (width - len(r)) for r in rows]
        lines = ["| " + " | ".join(_cell(c) for c in rows[0]) + " |",
                 "| " + " | ".join("---" for _ in range(width)) + " |"]
        lines += ["| " + " | ".join(_cell(c) for c in r) + " |" for r in rows[1:]]
        return "\n".join(lines)
    if t == "button":
        return f"[{b['text']}]({b['url']})" if b.get("url") else b["text"]
    return ""


def page_to_markdown(page: dict) -> str:
    q = lambda v: json.dumps(v, ensure_ascii=False)  # noqa: E731
    parts = ["---\n"
             f"title: {q(page.get('title'))}\n"
             f"url: {q(page.get('url'))}\n"
             f"description: {q(page.get('meta_description'))}\n"
             "---"]
    blocks = [s for s in (_block(b) for b in page.get("blocks", [])) if s]
    if blocks:
        parts.append("\n\n".join(blocks))
    seen, lines = set(), []
    for link in page.get("links", []):
        if link.get("internal") and link["url"] not in seen:
            seen.add(link["url"])
            lines.append(f"- [{link.get('text') or link['url']}]({link['url']})")
    parts.append("## Links\n\n" + "\n".join(lines) if lines else "## Links")
    if page.get("iframes"):
        emb = [f"- [{f.get('title') or f['url']}]({f['url']})" for f in page["iframes"]]
        parts.append("## Embeds\n\n" + "\n".join(emb))
    return "\n\n".join(parts).rstrip("\n") + "\n"
