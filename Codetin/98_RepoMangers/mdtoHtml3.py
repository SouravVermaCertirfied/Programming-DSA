from __future__ import annotations

import html
import json
import re
from pathlib import Path

import markdown
from pygments.formatters import HtmlFormatter

# ==============================================================================
# CONFIGURATION — Hardcoded paths
# ==============================================================================
SRC_DIR = Path(r"D:\Github\Programming-DSA\Codetin\01_C")
DEST_HTML = Path(r"D:\Github\Programming-DSA\Codetin\98_RepoMangers\out.html")
SITE_TITLE = "01_C Notes"
# ==============================================================================


def humanize_stem(name: str) -> str:
    """Turn '01_pointers-basics' into '01 Pointers Basics'."""
    cleaned = re.sub(r"[-_]+", " ", name).strip()
    return cleaned.title() if cleaned else "Untitled"


def extract_title(md_text: str, fallback: str) -> str:
    """Use the first '# ' heading if present, otherwise a cleaned filename."""
    for line in md_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("# "):
            return stripped[2:].strip()
    return humanize_stem(fallback)


def collect_markdown_files(root: Path) -> list[Path]:
    """Collect all .md files under SRC_DIR, skipping hidden folders."""
    if not root.exists():
        raise FileNotFoundError(f"SRC_DIR does not exist: {root}")

    files: list[Path] = []
    for path in sorted(root.rglob("*.md")):
        if any(part.startswith(".") for part in path.parts):
            continue
        files.append(path)
    return files


def build_single_html(notes: list[dict], site_title: str) -> str:
    """Render all notes into one self-contained light & vibrant HTML document."""
    notes_json = json.dumps(notes).replace("</", "<\\/")
    pygments_css = HtmlFormatter(style="friendly").get_style_defs(".highlight")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{html.escape(site_title)}</title>
  <style>
    :root {{
      --bg-grad: radial-gradient(circle at 12% 8%, #e0e7ff 0%, transparent 42%),
                 radial-gradient(circle at 88% 15%, #ffedd5 0%, transparent 38%),
                 radial-gradient(circle at 75% 90%, #cffafe 0%, transparent 40%),
                 #f8fafc;
      --surface: #ffffff;
      --sidebar-bg: #ffffff;
      --sidebar-text: #334155;
      --sidebar-muted: #64748b;
      --sidebar-hover-bg: #eef2ff;
      --sidebar-active-bg: linear-gradient(135deg, #4f46e5 0%, #06b6d4 100%);
      --sidebar-active-text: #ffffff;
      --text: #0f172a;
      --muted: #475569;
      --accent: #4f46e5;
      --accent-2: #ec4899;
      --accent-3: #0d9488;
      --border: #e2e8f0;
      --pre-bg: #fafbff;
      --max-w: 860px;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, sans-serif;
      background: var(--bg-grad);
      color: var(--text);
      line-height: 1.7;
      display: flex;
      min-height: 100vh;
    }}
    aside {{
      width: 300px;
      flex-shrink: 0;
      background: var(--sidebar-bg);
      color: var(--sidebar-text);
      border-right: 1px solid var(--border);
      padding: 22px 14px;
      overflow-y: auto;
      position: sticky;
      top: 0;
      height: 100vh;
      box-shadow: 4px 0 24px rgba(79, 70, 229, 0.05);
    }}
    .brand {{
      font-size: 1.15rem;
      font-weight: 800;
      background: linear-gradient(135deg, #4f46e5, #ec4899 65%, #06b6d4);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
      padding: 0 10px 14px;
      border-bottom: 2px solid #eef2ff;
      margin-bottom: 12px;
      letter-spacing: -0.02em;
    }}
    #search {{
      width: 100%;
      padding: 9px 12px;
      margin-bottom: 16px;
      border-radius: 9px;
      border: 1.5px solid #cbd5e1;
      background: #f8fafc;
      color: var(--text);
      font-size: 0.89rem;
      outline: none;
      transition: border-color 0.15s, box-shadow 0.15s;
    }}
    #search:focus {{
      border-color: var(--accent);
      background: #ffffff;
      box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.14);
    }}
    #search::placeholder {{ color: var(--sidebar-muted); }}
    .nav-group {{ margin-bottom: 18px; }}
    .nav-group-title {{
      font-size: 0.72rem;
      font-weight: 800;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: #4f46e5;
      background: #eef2ff;
      display: inline-block;
      padding: 2px 8px;
      border-radius: 999px;
      margin: 0 10px 8px;
    }}
    aside ul {{
      list-style: none;
      margin: 0;
      padding: 0;
    }}
    aside li a {{
      display: block;
      padding: 7px 11px;
      margin-bottom: 2px;
      border-radius: 8px;
      color: var(--sidebar-text);
      text-decoration: none;
      font-size: 0.9rem;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      cursor: pointer;
      transition: background 0.14s, color 0.14s, transform 0.12s;
    }}
    aside li a:hover {{
      background: var(--sidebar-hover-bg);
      color: var(--accent);
      transform: translateX(2px);
    }}
    aside li a.active {{
      background: var(--sidebar-active-bg);
      color: var(--sidebar-active-text);
      font-weight: 600;
      box-shadow: 0 4px 12px rgba(79, 70, 229, 0.25);
    }}
    main {{
      flex: 1;
      padding: 36px 26px 84px;
    }}
    article {{
      max-width: var(--max-w);
      margin: 0 auto;
      background: var(--surface);
      border: 1px solid var(--border);
      border-top: 4px solid #4f46e5;
      border-radius: 16px;
      padding: 38px 44px;
      box-shadow: 0 10px 30px rgba(15, 23, 42, 0.06);
    }}
    .crumb {{
      font-size: 0.82rem;
      font-weight: 600;
      color: var(--accent-3);
      margin-bottom: 10px;
    }}
    h1 {{
      font-size: 2.05rem;
      line-height: 1.25;
      margin: 0 0 22px;
      letter-spacing: -0.02em;
      color: #0f172a;
    }}
    h2 {{
      font-size: 1.4rem;
      margin: 32px 0 12px;
      padding-bottom: 6px;
      border-bottom: 2px solid #e0e7ff;
      color: #1e1b4b;
    }}
    h3 {{ font-size: 1.15rem; margin: 22px 0 10px; color: #312e81; }}
    p {{ margin: 0 0 16px; }}
    a {{ color: var(--accent); font-weight: 500; text-decoration: none; }}
    a:hover {{ color: var(--accent-2); text-decoration: underline; }}
    ul, ol {{ margin: 0 0 18px; padding-left: 24px; }}
    li {{ margin-bottom: 6px; }}
    blockquote {{
      margin: 20px 0;
      padding: 12px 18px;
      border-left: 4px solid var(--accent-2);
      background: #fdf2f8;
      border-radius: 0 10px 10px 0;
      color: #334155;
    }}
    code {{
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 0.88em;
      background: #eef2ff;
      color: #3730a3;
      padding: 2px 6px;
      border-radius: 5px;
    }}
    .highlight {{
      background: var(--pre-bg);
      border: 1.5px solid #dbeafe;
      border-left: 4px solid #06b6d4;
      border-radius: 12px;
      margin: 20px 0;
      overflow-x: auto;
      box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.8);
    }}
    .highlight pre {{
      margin: 0;
      padding: 16px 18px;
      background: transparent;
      line-height: 1.55;
      font-size: 0.88rem;
    }}
    .highlight code {{
      background: none;
      color: inherit;
      padding: 0;
      font-size: inherit;
    }}
    pre {{
      background: var(--pre-bg);
      border: 1.5px solid #dbeafe;
      padding: 16px 18px;
      border-radius: 12px;
      overflow-x: auto;
      margin: 20px 0;
      line-height: 1.55;
    }}
    pre code {{
      background: none;
      padding: 0;
      font-size: 0.88rem;
      color: inherit;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      margin: 22px 0;
      font-size: 0.94rem;
      border-radius: 10px;
      overflow: hidden;
    }}
    th, td {{
      border: 1px solid var(--border);
      padding: 10px 14px;
      text-align: left;
    }}
    th {{
      background: linear-gradient(90deg, #eef2ff, #e0f2fe);
      color: #1e293b;
      font-weight: 700;
    }}
    tr:nth-child(even) td {{ background: #f8fafc; }}
    .empty {{ color: var(--muted); }}
    {pygments_css}
    @media (max-width: 820px) {{
      body {{ flex-direction: column; }}
      aside {{ width: 100%; height: auto; position: static; }}
      main {{ padding: 18px 12px 48px; }}
      article {{ padding: 22px 18px; }}
    }}
  </style>
</head>
<body>
  <aside>
    <div class="brand">{html.escape(site_title)}</div>
    <input id="search" type="search" placeholder="Filter notes..." aria-label="Filter notes" />
    <nav id="nav"></nav>
  </aside>
  <main>
    <article id="viewer">
      <p class="empty">No Markdown files found.</p>
    </article>
  </main>
  <script>
    const NOTES = {notes_json};
    const navEl = document.getElementById("nav");
    const viewerEl = document.getElementById("viewer");
    const searchEl = document.getElementById("search");
    let activeId = NOTES.length ? NOTES[0].id : null;

    function renderNav(filterText = "") {{
      const q = filterText.trim().toLowerCase();
      const filtered = q
        ? NOTES.filter(n =>
            n.title.toLowerCase().includes(q) ||
            n.rel_path.toLowerCase().includes(q) ||
            n.plain_text.toLowerCase().includes(q)
          )
        : NOTES;

      const groups = new Map();
      for (const note of filtered) {{
        const groupName = note.folder || "Root";
        if (!groups.has(groupName)) groups.set(groupName, []);
        groups.get(groupName).push(note);
      }}

      navEl.innerHTML = "";
      if (!filtered.length) {{
        navEl.innerHTML = '<p class="empty" style="padding:0 10px;font-size:0.85rem;">No matching notes.</p>';
        return;
      }}

      for (const [groupName, items] of groups.entries()) {{
        const groupDiv = document.createElement("div");
        groupDiv.className = "nav-group";

        const titleDiv = document.createElement("div");
        titleDiv.className = "nav-group-title";
        titleDiv.textContent = groupName;
        groupDiv.appendChild(titleDiv);

        const ul = document.createElement("ul");
        for (const item of items) {{
          const li = document.createElement("li");
          const a = document.createElement("a");
          a.textContent = item.title;
          a.title = item.rel_path;
          if (item.id === activeId) a.className = "active";
          a.addEventListener("click", () => selectNote(item.id));
          li.appendChild(a);
          ul.appendChild(li);
        }}
        groupDiv.appendChild(ul);
        navEl.appendChild(groupDiv);
      }}
    }}

    function selectNote(id) {{
      const note = NOTES.find(n => n.id === id);
      if (!note) return;
      activeId = id;
      window.location.hash = encodeURIComponent(note.rel_path);
      viewerEl.innerHTML = `<div class="crumb">${{escapeHtml(note.rel_path)}}</div>${{note.html}}`;
      renderNav(searchEl.value);
      window.scrollTo({{ top: 0, behavior: "smooth" }});
    }}

    function escapeHtml(str) {{
      return String(str)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
    }}

    searchEl.addEventListener("input", () => renderNav(searchEl.value));

    const hashPath = decodeURIComponent(window.location.hash.replace(/^#/, ""));
    const initial = NOTES.find(n => n.rel_path === hashPath) || NOTES[0];
    if (initial) {{
      selectNote(initial.id);
    }} else {{
      renderNav();
    }}
  </script>
</body>
</html>
"""


def build() -> None:
    md_files = collect_markdown_files(SRC_DIR)
    md_converter = markdown.Markdown(
        extensions=[
            "fenced_code",
            "codehilite",
            "tables",
            "toc",
            "sane_lists",
        ],
        extension_configs={
            "codehilite": {
                "css_class": "highlight",
                "noclasses": False,
                "guess_lang": True,
            },
        },
    )

    notes: list[dict] = []
    for idx, src in enumerate(md_files):
        rel = src.relative_to(SRC_DIR)
        rel_str = str(rel).replace("\\", "/")
        raw_text = src.read_text(encoding="utf-8")
        title = extract_title(raw_text, src.stem)
        folder = "" if len(rel.parts) == 1 else str(Path(*rel.parts[:-1])).replace("\\", "/")

        md_converter.reset()
        rendered_html = md_converter.convert(raw_text)
        plain_text = re.sub(r"<[^>]+>", " ", rendered_html)

        notes.append({
            "id": idx,
            "title": title,
            "folder": folder,
            "rel_path": rel_str,
            "html": rendered_html,
            "plain_text": " ".join(plain_text.split()),
        })

    DEST_HTML.parent.mkdir(parents=True, exist_ok=True)
    DEST_HTML.write_text(build_single_html(notes, SITE_TITLE), encoding="utf-8")
    print(f"Wrote {len(notes)} note(s) into {DEST_HTML}")


if __name__ == "__main__":
    build()