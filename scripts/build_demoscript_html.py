#!/usr/bin/env python3
"""
build_demoscript_html.py
========================
Render DEMO_SCRIPT.md into demoscript.html: a dark, second-monitor presenter aid with a
sticky section timeline and colour-coded blocks. No dependencies (a tiny Markdown subset
renderer), so the HTML always stays in sync with the Markdown.

Block colours:  quotes (what to SAY) · **[OPEN …]** (what to DO) · 💡 (value beat) · 💬 (dialogue)

Usage:  python scripts/build_demoscript_html.py
"""
from __future__ import annotations

import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MD = ROOT / "DEMO_SCRIPT.md"
CSS = Path(__file__).with_name("demoscript.css")
OUT = ROOT / "demoscript.html"

EXTRA_CSS = """
  table { border-collapse: collapse; width: 100%; margin: 10px 0; font-size: 14px; }
  th, td { border: 1px solid #2c3550; padding: 6px 10px; text-align: left; vertical-align: top; }
  th { background: rgba(255,255,255,.04); }
  code { background: rgba(255,255,255,.07); padding: 1px 5px; border-radius: 4px; font-size: 13px; }
  ul { margin: 6px 0 6px 0; padding-left: 22px; }
  li { margin: 3px 0; }
  blockquote { margin: 0; }
  .block p { margin: 4px 0; }
  .dialog { border-left-color: #b98cff; background: rgba(185,140,255,.07); }
  .tag.dialog { background: rgba(185,140,255,.18); color: #cdb3ff; }
  .tag.value { background: rgba(255,171,0,.18); color: var(--amber); }
  .tag.quote { background: rgba(255,54,33,.18); color: var(--lava-dim); }
  input[type=checkbox] { margin-right: 6px; }
  section { scroll-margin-top: 210px; }
"""


def inline(t: str) -> str:
    t = html.escape(t, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", t)
    t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', t)
    return t


def slug(t: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


def render_lines(lines: list[str]) -> str:
    """Render a run of lines (paragraphs, lists, tables)."""
    out, i = [], 0
    while i < len(lines):
        ln = lines[i]
        s = ln.strip()
        if not s:
            i += 1
            continue
        if s.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            head, body = rows[0], [r for r in rows[1:] if not set("".join(r)) <= set("-: ")]
            out.append("<table><tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr>"
                       + "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in body)
                       + "</table>")
            continue
        if re.match(r"^\s*([-*]|\d+\.)\s", ln):
            items = []
            while i < len(lines) and (re.match(r"^\s*([-*]|\d+\.)\s", lines[i]) or
                                      (lines[i].startswith("   ") and lines[i].strip())):
                if re.match(r"^\s*([-*]|\d+\.)\s", lines[i]):
                    items.append(re.sub(r"^\s*([-*]|\d+\.)\s+", "", lines[i]))
                else:
                    items[-1] += "\n" + lines[i].strip()
                i += 1
            lis = []
            for it in items:
                it = re.sub(r"^\[ \]\s*", '<input type="checkbox"> ', it)
                parts = [p.lstrip("> ").strip() for p in it.split("\n")]
                first = parts[0] if parts[0].startswith("<input") else inline(parts[0])
                if parts[0].startswith("<input"):
                    first = '<input type="checkbox"> ' + inline(parts[0][len('<input type="checkbox"> '):])
                rest = "".join(f"<p>{inline(p)}</p>" for p in parts[1:] if p)
                lis.append(f"<li>{first}{rest}</li>")
            out.append("<ul>" + "".join(lis) + "</ul>")
            continue
        para = []
        while i < len(lines) and lines[i].strip() and not lines[i].strip().startswith("|") \
                and not re.match(r"^\s*([-*]|\d+\.)\s", lines[i]):
            para.append(lines[i].strip())
            i += 1
        out.append(f"<p>{inline(' '.join(para))}</p>")
    return "".join(out)


def classify(text: str, quoted: bool) -> tuple[str, str]:
    s = text.lstrip()
    if s.startswith("💡"):
        return "value", "Value beat"
    if s.startswith("💬"):
        return "dialog", "Dialogue"
    if s.startswith("**[OPEN") or s.startswith("*(") or s.startswith("**[Click"):
        return "do", "Do"
    if quoted:
        return "say", "Say"
    return "", ""


def render_section(body: list[str]) -> str:
    """Group a section's lines into colour-coded blocks."""
    out, buf = [], []

    def flush():
        if buf:
            out.append(render_lines(buf))
            buf.clear()

    i = 0
    while i < len(body):
        ln = body[i]
        if ln.startswith(">"):
            flush()
            q = []
            while i < len(body) and body[i].startswith(">"):
                q.append(body[i][1:].lstrip() if len(body[i]) > 1 else "")
                i += 1
            cls, tag = classify(q[0] if q else "", True)
            out.append(f'<div class="block {cls}"><span class="tag {cls}">{tag}</span>'
                       f"{render_lines(q)}</div>")
            continue
        cls, tag = classify(ln, False)
        if cls:
            flush()
            # value/dialog beats may be followed by an indented/quoted continuation
            group = [ln]
            i += 1
            while i < len(body) and body[i].strip() and not body[i].startswith(("#", "**[", "💡", "💬")):
                if body[i].startswith(">"):
                    while i < len(body) and body[i].startswith(">"):
                        group.append(body[i][1:].lstrip())
                        i += 1
                    break
                group.append(body[i])
                i += 1
            out.append(f'<div class="block {cls}"><span class="tag {cls}">{tag}</span>'
                       f"{render_lines(group)}</div>")
            continue
        buf.append(ln)
        i += 1
    flush()
    return "".join(out)


def main() -> None:
    md = MD.read_text().splitlines()
    title = re.sub(r"^#\s*", "", md[0])
    subtitle = re.sub(r"^#+\s*", "", md[1]) if md[1].startswith("#") else ""
    sections, cur = [], None
    intro: list[str] = []
    for ln in md[2:]:
        if ln.startswith("## "):
            cur = {"title": ln[3:].strip(), "body": []}
            sections.append(cur)
        elif ln.strip() == "---":
            continue
        elif cur is None:
            intro.append(ln)
        else:
            cur["body"].append(ln)

    chips, secs = [], []
    for s in sections:
        t = s["title"]
        m = re.search(r"⏱\s*(~?[\d–-]+\s*min)", t)
        dur = m.group(1) if m else ""
        clean = re.sub(r"\s*⏱.*$", "", t)
        sid = slug(clean) or "sec"
        num = clean.split("·")[0].strip() if "·" in clean else ""
        label = clean.split("·", 1)[1].strip() if "·" in clean else clean
        chips.append(f'<a href="#{sid}"><b>{html.escape(num)}</b> {html.escape(label.split(":")[0])}</a>')
        secs.append(
            f'<section id="{sid}"><div class="sec-head"><span class="tchip">{html.escape(num)}</span>'
            f"<h2>{inline(label)}</h2><span class=\"dur\">{html.escape(dur)}</span></div>"
            f'<div class="sec-body">{render_section(s["body"])}</div></section>')

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Presenter script: {html.escape(title)}</title>
<!-- GENERATED from DEMO_SCRIPT.md by scripts/build_demoscript_html.py; edit the Markdown, not this file. -->
<style>
{CSS.read_text()}
{EXTRA_CSS}
</style>
</head>
<body>
<header>
  <div class="hbar">
    <span class="logo"></span>
    <span><span class="htitle">Next-Gen IT Procurement</span>
    <span class="hsub">· Presenter script (2nd monitor)</span></span>
    <span class="clock">⏱ ~30 min + discussion</span>
  </div>
  <div class="timeline">{''.join(chips)}</div>
</header>
<div class="wrap">
<h1>{inline(title)}</h1>
<p class="lead">{inline(subtitle)}</p>
<div class="block tip"><span class="tag">Read me</span>{render_lines([l.lstrip("> ").rstrip() if l.startswith(">") else l for l in intro])}</div>
{''.join(secs)}
</div>
</body>
</html>
"""
    OUT.write_text(page)
    print(f"Wrote {OUT.relative_to(ROOT)} ({len(sections)} sections)")


if __name__ == "__main__":
    main()
