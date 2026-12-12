#!/usr/bin/env python3
"""md2html.py — convertisseur Markdown → HTML (stdlib uniquement).

Génère une page HTML5 autonome et stylisée, à partir d'un fichier Markdown
(celui du cahier des charges), avec un sommaire automatique.

Usage : python3 tools/md2html.py CAHIER_DES_CHARGES.md > CAHIER_DES_CHARGES.html
"""

from __future__ import annotations

import re
import sys
import unicodedata

CSS = """
:root {
  --ink: #0f1b2d; --ink-2: #2a3a52; --muted: #5b6b85; --accent: #0b6bcb;
  --accent-2: #0e8f5a; --bg: #f7f9fc; --card: #ffffff; --line: #e3e8f0;
  --line-2: #cfd8e6; --warn: #b45309; --ok: #047857;
}
* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0; font-family: Georgia, 'Iowan Old Style', 'Times New Roman', serif;
  background: linear-gradient(180deg, #0b1220 0%, #111c2e 320px, var(--bg) 320px);
  color: var(--ink); line-height: 1.65;
}
.hero {
  max-width: 1080px; margin: 0 auto; padding: 72px 32px 36px; color: #e9eef7;
}
.hero__kicker {
  letter-spacing: 0.28em; text-transform: uppercase; font-size: 12px;
  color: #9fb3d1; font-weight: 600;
}
.hero h1 {
  font-size: clamp(30px, 4.6vw, 52px); margin: 12px 0 14px; line-height: 1.12;
  font-weight: 800; letter-spacing: -0.02em;
}
.hero__sub { font-size: 18px; color: #c7d3e7; max-width: 60ch; }
.hero__meta { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 22px; }
.pill {
  display: inline-flex; align-items: center; gap: 6px; padding: 6px 12px;
  border: 1px solid rgba(255,255,255,0.22); border-radius: 999px;
  font-size: 12.5px; color: #dfe7f5; background: rgba(255,255,255,0.06);
}
.wrap {
  max-width: 1080px; margin: 0 auto; padding: 0 24px 80px;
}
.toc {
  background: var(--card); border: 1px solid var(--line); border-radius: 14px;
  padding: 20px 24px; box-shadow: 0 1px 3px rgba(15,27,45,0.06);
  margin: 26px 0; position: relative; overflow: hidden;
}
.toc h2 { margin: 0 0 10px; font-size: 16px; color: var(--ink-2); letter-spacing: 0.06em; text-transform: uppercase; }
.toc ol { margin: 0; padding-left: 20px; columns: 2; column-gap: 36px; }
.toc li { margin: 6px 0; break-inside: avoid; }
.toc a { color: var(--accent); text-decoration: none; font-size: 14.5px; }
.toc a:hover { text-decoration: underline; }
main.article {
  background: var(--card); border: 1px solid var(--line); border-radius: 16px;
  padding: 48px 56px 56px; box-shadow: 0 2px 10px rgba(15,27,45,0.06);
}
main.article h1 { font-size: 26px; line-height: 1.25; margin: 0 0 18px; letter-spacing: -0.01em; border-bottom: 2px solid var(--line); padding-bottom: 14px; }
main.article h2 {
  font-size: 23px; margin: 44px 0 14px; padding-top: 6px;
  border-bottom: 1px solid var(--line); padding-bottom: 8px; color: var(--ink);
  letter-spacing: -0.01em;
}
main.article h3 { font-size: 17.5px; margin: 30px 0 10px; color: var(--ink-2); }
main.article p { margin: 14px 0; }
main.article ul, main.article ol { padding-left: 26px; margin: 12px 0; }
main.article li { margin: 6px 0; }
main.article blockquote {
  border-left: 4px solid var(--accent); background: #eef4fc; color: var(--ink-2);
  margin: 18px 0; padding: 12px 18px; border-radius: 0 10px 10px 0;
}
main.article .mermaid, main.article pre {
  background: #0f1728; color: #d4e1f5; padding: 18px 20px; border-radius: 12px;
  overflow: auto; font-size: 13.5px; line-height: 1.55; font-family: 'SFMono-Regular', Menlo, Consolas, monospace;
}
main.article code { background: #eef1f7; color: #123; padding: 2px 6px; border-radius: 5px; font-family: 'SFMono-Regular', Menlo, Consolas, monospace; font-size: 0.92em; }
main.article pre code { background: transparent; color: inherit; padding: 0; }
main.article table { width: 100%; border-collapse: collapse; margin: 22px 0; font-size: 14.5px; overflow: hidden; display: block; max-height: 640px; overflow-y: auto; border-radius: 12px; border: 1px solid var(--line); }
main.article thead th {
  position: sticky; top: 0; background: linear-gradient(180deg, #0e1b2d, #16233b);
  color: #eaf0fb; text-align: left; padding: 11px 14px; font-size: 12.5px; letter-spacing: 0.05em; text-transform: uppercase;
}
main.article td, main.article th { padding: 10px 14px; border-bottom: 1px solid var(--line); vertical-align: top; text-align: left; }
main.article tbody tr:nth-child(even) { background: #f4f7fb; }
main.article tbody tr:hover { background: #eaf1fa; }
main.article small { color: var(--muted); }
.footer { text-align: center; color: #98a6c0; font-size: 13px; padding: 30px 0 20px; }
@media (max-width: 760px) {
  main.article { padding: 26px 20px 30px; }
  .toc ol { columns: 1; }
  main.article table { font-size: 12.5px; }
  main.article td, main.article th { padding: 7px 9px; }
}
"""


def _anchor(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.category(c).startswith("Mn"))
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    return text


def inline(text: str) -> str:
    import html

    # Escape first to avoid treating text as HTML tags (e.g. "<file>").
    text_escaped = html.escape(text, quote=False)
    text = re.sub(
        r"`([^`]+)`",
        lambda m: f"<code>{m.group(1)}</code>",
        text_escaped,
    )
    text = re.sub(r"(?<!\w)\*\*([^*]+)\*\*(?!\w)", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\w)\*([^*]+)\*(?!\w)", r"<em>\1</em>", text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', text)
    return text


def convert(md: str) -> str:  # noqa: C901 — converter is inherently stateful
    lines = md.splitlines()
    out: list[str] = []
    i = 0
    n = len(lines)

    def is_sep_row(line: str) -> bool:
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        return bool(cells) and all(re.fullmatch(r":?-{2,}:?", c) for c in cells)

    while i < n:
        line = lines[i]
        stripped = line.strip()

        # Code fence
        if stripped.startswith("```"):
            lang = stripped[3:].strip()
            i += 1
            buf: list[str] = []
            while i < n and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1  # closing fence
            code = "\n".join(buf)
            # Escape HTML
            import html

            code = html.escape(code)
            out.append(f'<pre><code class="language-{lang}">{code}</code></pre>')
            continue

        # Skip horizontal rule
        if re.fullmatch(r"(-{3,}|\*{3,}|_{3,})", stripped):
            i += 1
            continue

        # Headings
        h = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if h:
            level = len(h.group(1))
            anchor = _anchor(h.group(2))
            out.append(
                f'<h{level} id="{anchor}">{inline(h.group(2).rstrip("#").strip())}</h{level}>'
            )
            i += 1
            continue

        # Blockquote
        if stripped.startswith(">"):
            buf = []
            while i < n and lines[i].strip().startswith(">"):
                buf.append(re.sub(r"^>\s?", "", lines[i].strip()))
                i += 1
            content = " ".join(buf)
            out.append(f"<blockquote><p>{inline(content)}</p></blockquote>")
            continue

        # Tables
        if stripped.startswith("|") and i + 1 < n and is_sep_row(lines[i + 1]):
            header = [c.strip() for c in stripped.strip().strip("|").split("|")]
            i += 2  # skip header and separator
            rows = []
            while i < n and lines[i].strip().startswith("|") and not is_sep_row(lines[i].strip()):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                # Pad cells to match header
                cells = (cells + [""] * len(header))[: len(header)]
                rows.append(cells)
                i += 1
            thead = (
                "<thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in header) + "</tr></thead>"
            )
            tbody_rows = "".join(
                "<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows
            )
            out.append(f"<table>{thead}<tbody>{tbody_rows}</tbody></table>")
            continue

        # Lists
        if re.match(r"^\s*[-*]\s+", stripped) or re.match(r"^\s*\d+\.\s+", stripped):
            ordered = bool(re.match(r"^\s*\d+\.\s+", stripped))
            buf = []
            while i < n:
                ln = lines[i].strip()
                if re.match(r"^[-*]\s+", ln) or re.match(r"^\d+\.\s+", ln):
                    if ordered:
                        ln = re.sub(r"^\s*\d+\.\s+", "", ln)
                    else:
                        ln = re.sub(r"^\s*[-*]\s+", "", ln)
                    buf.append(ln)
                    i += 1
                elif (
                    ln == ""
                    and i + 1 < n
                    and (
                        re.match(r"^[-*]\s+", lines[i + 1].strip())
                        or re.match(r"^\d+\.\s+", lines[i + 1].strip())
                    )
                ):
                    i += 1
                else:
                    break
            tag = "ol" if ordered else "ul"
            items = "".join(f"<li>{inline(b)}</li>" for b in buf)
            out.append(f"<{tag}>{items}</{tag}>")
            continue

        # Paragraph
        if stripped:
            out.append(f"<p>{inline(stripped)}</p>")
        i += 1

    return "\n".join(out)


def build_toc(md: str) -> str:
    items = []
    for line in md.splitlines():
        h = re.match(r"^(#{2,3})\s+(.*)$", line.strip())
        if h:
            level = len(h.group(1))
            text = h.group(2).rstrip("#").strip()
            anchor = _anchor(text)
            items.append((level, text, anchor))
    out = ['<nav class="toc" aria-label="Sommaire">', "<h2>Sommaire</h2><ol>"]
    for level, text, anchor in items:
        if level == 2:
            out.append(f'<li><a href="#{anchor}">{text}</a></li>')
        else:
            out.append(
                f'<li style="margin-left:18px; font-size:12.5px"><a href="#{anchor}">{text}</a></li>'
            )
    out.append("</ol></nav>")
    return "\n".join(out)


def build_html(md_text: str, title: str) -> str:
    toc = build_toc(md_text)
    body = convert(md_text)
    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="Cahier des charges — Reprise E.Carrechan">
<title>{title}</title>
<style>{CSS}</style>
</head>
<body>
<header class="hero">
  <div class="hero__kicker">Cahier des charges · Session TD R101</div>
  <h1>Reprise E.Carrechan</h1>
  <p class="hero__sub">Restaurer la gestion des comptes, stocks et clients après la panne de la base de données — CLI Python, Django REST, React + Tailwind et feature « sync » dédiée aux factures et aux rapports.</p>
  <div class="hero__meta">
    <span class="pill">Stack : Django + React + Tailwind</span>
    <span class="pill">CLI : Python 3.13</span>
    <span class="pill">Équipe : 3 étudiants</span>
    <span class="pill">Autonomie : 24 h</span>
  </div>
</header>
<div class="wrap">
  {toc}
  <main class="article">
    {body}
  </main>
  <footer class="footer">Cahier des charges — Reprise E.Carrechan · version 1.0 · généré automatiquement depuis CAHIER_DES_CHARGES.md</footer>
</div>
</body>
</html>
"""


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        print("Usage: md2html.py <fichier.md>", file=sys.stderr)
        sys.exit(1)
    with open(sys.argv[1], encoding="utf-8") as f:
        md_path = sys.argv[1]
        md = f.read()
    title = md.splitlines()[0].lstrip("# ").strip() if md.splitlines() else "Cahier des charges"
    sys.stdout.write(build_html(md, title))
