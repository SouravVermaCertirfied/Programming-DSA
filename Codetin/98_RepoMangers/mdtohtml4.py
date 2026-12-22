from html import escape
import json
import os
from pathlib import Path
import re
from bs4 import BeautifulSoup
import markdown
from pygments.formatters import HtmlFormatter
import yaml

SRC_DIR = Path(r"D:\Github\Programming-DSA\Codetin\01_C")
DEST_HTML = Path(r"D:\Github\Programming-DSA\Codetin\98_RepoMangers\out2.html")


def natural_sort_key(path: Path, base_dir: Path):
    rel_parts = path.relative_to(base_dir).parts
    key = []
    for part in rel_parts:
        tokens = re.split(r"(\d+)", part.lower())
        parsed = [
            (0, int(tok)) if tok.isdigit() else (1, tok)
            for tok in tokens
            if tok != ""
        ]
        key.append(parsed)
    return (key, str(path).lower())


def parse_frontmatter(text: str):
    if text.startswith("---\n") or text.startswith("---\r\n"):
        match = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n(.*)$", text, re.DOTALL)
        if match:
            meta = yaml.safe_load(match.group(1)) or {}
            return meta, match.group(2)
    return {}, text


def to_dest_relative_href(target_file: Path, dest_html: Path) -> str:
    rel_from_dest = os.path.relpath(target_file.resolve(), start=dest_html.parent.resolve())
    return Path(rel_from_dest).as_posix()


def rewrite_relative_urls(soup: BeautifulSoup, source_file: Path, dest_html: Path):
    dest_dir = dest_html.parent.resolve()
    file_dir = source_file.parent.resolve()

    attr_targets = [
        ("img", "src"),
        ("source", "src"),
        ("video", "src"),
        ("a", "href"),
    ]

    for tag_name, attr in attr_targets:
        for el in soup.find_all(tag_name):
            raw_val = el.get(attr)
            if not raw_val:
                continue
            val = raw_val.strip()
            if (
                not val
                or val.startswith("#")
                or val.startswith(("http://", "https://", "mailto:", "tel:", "data:", "javascript:"))
            ):
                continue

            split_hash = val.split("#", 1)
            base_and_query = split_hash[0]
            fragment = f"#{split_hash[1]}" if len(split_hash) == 2 else ""

            split_query = base_and_query.split("?", 1)
            rel_path_str = split_query[0]
            query = f"?{split_query[1]}" if len(split_query) == 2 else ""

            if not rel_path_str:
                continue

            resolved_target = (file_dir / rel_path_str).resolve()
            if resolved_target.exists():
                rel_from_dest = os.path.relpath(resolved_target, start=dest_dir)
                el[attr] = Path(rel_from_dest).as_posix() + query + fragment


def wrap_lines_in_pre(pre_tag: BeautifulSoup, soup: BeautifulSoup):
    code_el = pre_tag.find("code")
    target = code_el if code_el else pre_tag

    raw_inner = "".join(str(child) for child in target.contents)
    if raw_inner.endswith("\n"):
        raw_inner = raw_inner[:-1]

    lines = raw_inner.split("\n")
    target.clear()
    for idx, line_html in enumerate(lines, start=1):
        line_span = soup.new_tag("span", attrs={"class": "code-line", "data-line": str(idx)})
        line_span.append(BeautifulSoup(line_html, "html.parser"))
        target.append(line_span)
        if idx < len(lines):
            target.append("\n")


def enhance_body_html(html_fragment: str, note_id: str, source_file: Path, dest_html: Path) -> tuple[str, list[dict]]:
    soup = BeautifulSoup(html_fragment, "html.parser")
    rewrite_relative_urls(soup, source_file, dest_html)

    headings_outline = []
    used_ids = set()
    for h_idx, h_el in enumerate(soup.find_all(["h2", "h3", "h4"])):
        h_text = " ".join(h_el.get_text(" ", strip=True).split())
        if not h_text:
            continue
        slug = re.sub(r"[^a-z0-9]+", "-", h_text.lower()).strip("-") or f"sub-{h_idx}"
        anchor = f"{note_id}-{slug}"
        counter = 2
        while anchor in used_ids:
            anchor = f"{note_id}-{slug}-{counter}"
            counter += 1
        used_ids.add(anchor)
        h_el["id"] = anchor
        h_el["class"] = h_el.get("class", []) + ["outline-target"]
        headings_outline.append(
            {
                "id": anchor,
                "text": h_text,
                "level": int(h_el.name[1]),
            }
        )

    for bq in soup.find_all("blockquote"):
        text = bq.get_text(" ", strip=True).lower()
        if text.startswith(("warning:", "caution:", "danger:")):
            bq["class"] = bq.get("class", []) + ["callout", "callout-warn"]
        elif text.startswith(("tip:", "note:", "important:")):
            bq["class"] = bq.get("class", []) + ["callout", "callout-info"]

    for table in soup.find_all("table"):
        if table.find_parent(class_="table-wrap"):
            continue
        wrap = soup.new_tag("div", attrs={"class": "table-wrap"})
        table.replace_with(wrap)
        wrap.append(table)

    for block in soup.select(".highlight"):
        if block.find_parent(class_="code-block-wrapper"):
            continue
        code_el = block.find("code")
        pre_el = block.find("pre")
        lang = ""
        if code_el and code_el.get("class"):
            for cls in code_el["class"]:
                if cls.startswith("language-"):
                    lang = cls.removeprefix("language-")
                    break
        if not lang and block.get("class"):
            for cls in block["class"]:
                if cls not in {"highlight", "codehilite"}:
                    lang = cls
                    break
        lang_label = (lang or "code").upper()

        if pre_el:
            wrap_lines_in_pre(pre_el, soup)

        wrapper = soup.new_tag("div", attrs={"class": "code-block-wrapper"})
        header = soup.new_tag("div", attrs={"class": "code-toolbar"})

        badge = soup.new_tag("span", attrs={"class": "code-lang"})
        badge.string = lang_label

        copy_btn = soup.new_tag(
            "button",
            attrs={
                "type": "button",
                "class": "copy-btn",
                "aria-label": f"Copy {lang_label} code",
            },
        )
        copy_btn.string = "Copy"

        header.append(badge)
        header.append(copy_btn)

        block.replace_with(wrapper)
        wrapper.append(header)
        wrapper.append(block)

    for pre in soup.find_all("pre"):
        if pre.find_parent(class_="code-block-wrapper"):
            continue
        code_el = pre.find("code")
        lang = ""
        if code_el and code_el.get("class"):
            for cls in code_el["class"]:
                if cls.startswith("language-"):
                    lang = cls.removeprefix("language-")
                    break
        lang_label = (lang or "text").upper()

        wrap_lines_in_pre(pre, soup)

        wrapper = soup.new_tag("div", attrs={"class": "code-block-wrapper"})
        header = soup.new_tag("div", attrs={"class": "code-toolbar"})

        badge = soup.new_tag("span", attrs={"class": "code-lang"})
        badge.string = lang_label

        copy_btn = soup.new_tag(
            "button",
            attrs={
                "type": "button",
                "class": "copy-btn",
                "aria-label": f"Copy {lang_label} code",
            },
        )
        copy_btn.string = "Copy"

        header.append(badge)
        header.append(copy_btn)

        pre.replace_with(wrapper)
        wrapper.append(header)
        wrapper.append(pre)

    return str(soup), headings_outline


def get_html_title(path: Path, fallback_title: str) -> str:
    try:
        raw_html = path.read_text(encoding="utf-8", errors="replace")
        soup = BeautifulSoup(raw_html, "html.parser")
        if soup.title and soup.title.string and soup.title.string.strip():
            return soup.title.string.strip()
        first_h1 = soup.find(["h1", "h2"])
        if first_h1 and first_h1.get_text(strip=True):
            return first_h1.get_text(strip=True)
    except OSError:
        pass
    return fallback_title


def package_code_as_markdown(code_text: str, lang: str) -> str:
    fence = "````" if "```" in code_text else "```"
    return f"{fence}{lang}\n{code_text.rstrip()}\n{fence}"


def collect_notes(src_dir: Path, dest_html: Path):
    md_parser = markdown.Markdown(
        extensions=[
            "fenced_code",
            "codehilite",
            "tables",
            "toc",
            "nl2br",
        ],
        extension_configs={
            "codehilite": {
                "css_class": "highlight",
                "linenums": False,
                "guess_lang": True,
            }
        },
    )

    candidate_files = [
        p
        for p in src_dir.rglob("*")
        if p.is_file() and p.suffix.lower() in {".md", ".c", ".cpp", ".html"}
    ]
    candidate_files.sort(key=lambda p: natural_sort_key(p, src_dir))

    section_notes = []
    html_links = []

    for path in candidate_files:
        suffix = path.suffix.lower()
        rel_str = path.relative_to(src_dir).as_posix()
        default_title = path.stem.replace("_", " ").replace("-", " ").title()

        if suffix == ".md":
            anchor_id = f"note-{len(section_notes)}"
            md_parser.reset()
            raw_text = path.read_text(encoding="utf-8", errors="replace")
            meta, body_md = parse_frontmatter(raw_text)
            title = str(meta.get("title") or default_title)
            body_html = md_parser.convert(body_md)
            enhanced_html, headings_outline = enhance_body_html(body_html, anchor_id, path, dest_html)

            section_notes.append(
                {
                    "id": anchor_id,
                    "title": title,
                    "path": rel_str,
                    "kind": "MD",
                    "html": enhanced_html,
                    "headings": headings_outline,
                }
            )
        elif suffix in {".c", ".cpp"}:
            anchor_id = f"note-{len(section_notes)}"
            lang = "c" if suffix == ".c" else "cpp"
            kind = "C" if suffix == ".c" else "CPP"
            raw_code = path.read_text(encoding="utf-8", errors="replace")
            packaged_md = package_code_as_markdown(raw_code, lang)
            md_parser.reset()
            body_html = md_parser.convert(packaged_md)
            enhanced_html, headings_outline = enhance_body_html(body_html, anchor_id, path, dest_html)

            section_notes.append(
                {
                    "id": anchor_id,
                    "title": path.name,
                    "path": rel_str,
                    "kind": kind,
                    "html": enhanced_html,
                    "headings": headings_outline,
                }
            )
        else:
            title = get_html_title(path, default_title)
            href = to_dest_relative_href(path, dest_html)
            html_links.append(
                {
                    "title": title,
                    "path": rel_str,
                    "href": href,
                }
            )

    return section_notes, html_links


def render_bundle(section_notes: list[dict], html_links: list[dict], src_dir: Path) -> str:
    light_pygments = HtmlFormatter(style="manni").get_style_defs(".highlight")
    dark_pygments = HtmlFormatter(style="monokai").get_style_defs(".highlight")

    nav_items = []
    sections = []
    outline_map = {}

    for idx, n in enumerate(section_notes):
        safe_id = escape(n["id"])
        safe_title = escape(n["title"])
        safe_path = escape(n["path"])
        safe_kind = escape(n["kind"])
        kind_lower = n["kind"].lower()
        search_blob = escape(f"{n['title']} {n['path']} {kind_lower}".lower())
        num_str = f"{idx + 1:02d}"

        outline_map[n["id"]] = {
            "num": num_str,
            "title": n["title"],
            "headings": n["headings"],
        }

        nav_items.append(
            f'<a class="nav-item" href="#{safe_id}" '
            f'data-target="{safe_id}" data-search="{search_blob}">'
            f'<span class="nav-num">{num_str}</span>'
            f'<span class="nav-main">'
            f'<span class="nav-title">{safe_title}</span>'
            f'<span class="nav-meta"><span class="badge badge-{kind_lower}">{safe_kind}</span>'
            f'<span class="nav-path">{safe_path}</span></span>'
            f"</span></a>"
        )

        prev_link = ""
        next_link = ""
        if idx > 0:
            prev_n = section_notes[idx - 1]
            prev_link = f'<a class="step-link" href="#{escape(prev_n["id"])}">← {escape(prev_n["title"])}</a>'
        if idx < len(section_notes) - 1:
            next_n = section_notes[idx + 1]
            next_link = f'<a class="step-link" href="#{escape(next_n["id"])}">{escape(next_n["title"])} →</a>'

        footer_nav = ""
        if prev_link or next_link:
            footer_nav = f'<div class="section-footer-nav"><div>{prev_link}</div><div>{next_link}</div></div>'

        sections.append(
            f'<article class="note-section" id="{safe_id}">'
            f'<div class="note-header">'
            f'<div class="note-heading-group">'
            f'<button type="button" class="collapse-btn" aria-expanded="true" '
            f'aria-label="Toggle {safe_title}">▾</button>'
            f'<span class="chapter-tag">#{num_str}</span>'
            f'<h2><a class="anchor-link" href="#{safe_id}" title="Link to section">{safe_title}</a></h2>'
            f"</div>"
            f'<div class="note-meta"><span class="badge badge-{kind_lower}">{safe_kind}</span>'
            f'<code>{safe_path}</code></div>'
            f"</div>"
            f'<div class="note-body">{n["html"]}</div>'
            f"{footer_nav}"
            f"</article>"
        )

    html_nav_items = []
    for h_item in html_links:
        safe_title = escape(h_item["title"])
        safe_path = escape(h_item["path"])
        safe_href = escape(h_item["href"])
        search_blob = escape(f"{h_item['title']} {h_item['path']} html new tab".lower())
        html_nav_items.append(
            f'<a class="nav-item external-html-item" href="{safe_href}" '
            f'target="_blank" rel="noopener noreferrer" data-search="{search_blob}">'
            f'<span class="nav-num">↗</span>'
            f'<span class="nav-main">'
            f'<span class="nav-title">{safe_title}</span>'
            f'<span class="nav-meta"><span class="badge badge-html">HTML TAB</span>'
            f'<span class="nav-path">{safe_path}</span></span>'
            f"</span></a>"
        )

    nav_html = "\n".join(nav_items) if nav_items else "<p class='empty'>No .md, .c, or .cpp files found.</p>"
    html_nav_section = ""
    if html_nav_items:
        html_nav_section = (
            '<div class="sidebar-group-label">HTML Pages (New Tab)</div>\n'
            '<div class="html-nav-list">\n'
            + "\n".join(html_nav_items)
            + "\n</div>"
        )

    sections_html = (
        "\n".join(sections)
        if sections
        else "<p class='empty'>No Markdown, C, or C++ files found in this folder.</p>"
    )
    outline_json = json.dumps(outline_map).replace("</", "<\\/")

    return f"""<!doctype html>
<html lang="en" data-theme="light" data-width="standard" data-font="md" data-wrap="off" data-lines="off">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{escape(src_dir.name)} — Notes</title>
  <link rel="preconnect" href="[https://fonts.googleapis.com](https://fonts.googleapis.com)" />
  <link rel="preconnect" href="[https://fonts.gstatic.com](https://fonts.gstatic.com)" crossorigin />
  <link href="[https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap](https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap)" rel="stylesheet" />
  <style>
    /* Light: warm editorial paper | Dark: Catppuccin Mocha inspired */
    :root,
    html[data-theme="light"] {{
      --bg: #faf8f5;
      --surface: #ffffff;
      --surface-alt: #f3efe8;
      --code-header-bg: #efeae1;
      --text: #1c1b18;
      --muted: #666158;
      --border: #e3ddd2;
      --accent: #b45309;
      --accent-soft: #fef3c7;
      --accent-secondary: #0f766e;
      --code-bg: #f6f3ed;
      --inline-code-bg: #f2ece1;
      --inline-code-text: #92400e;
      --shadow: 0 2px 12px rgba(28, 27, 24, 0.05);
    }}

    html[data-theme="dark"] {{
      --bg: #11111b;
      --surface: #181825;
      --surface-alt: #1e1e2e;
      --code-header-bg: #242438;
      --text: #cdd6f4;
      --muted: #9399b2;
      --border: #313244;
      --accent: #89b4fa;
      --accent-soft: rgba(137, 180, 250, 0.15);
      --accent-secondary: #cba6f7;
      --code-bg: #141420;
      --inline-code-bg: #26263a;
      --inline-code-text: #89dceb;
      --shadow: 0 8px 24px rgba(0, 0, 0, 0.4);
    }}

    html[data-width="compact"] {{
      --left-w: 265px;
      --right-w: 280px;
      --section-max: 680px;
    }}
    html[data-width="standard"] {{
      --left-w: 285px;
      --right-w: 295px;
      --section-max: 820px;
    }}
    html[data-width="wide"] {{
      --left-w: 285px;
      --right-w: 300px;
      --section-max: 1120px;
    }}
    html[data-width="wider"] {{
      --left-w: 285px;
      --right-w: 300px;
      --section-max: 1420px;
    }}

    html[data-font="sm"] {{ --body-fs: 15px; }}
    html[data-font="md"] {{ --body-fs: 16.5px; }}
    html[data-font="lg"] {{ --body-fs: 18px; }}
    html[data-font="xl"] {{ --body-fs: 19.5px; }}

    * {{ box-sizing: border-box; }}

    html {{
      scroll-behavior: smooth;
    }}

    body {{
      margin: 0;
      font-family: "Plus Jakarta Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      font-size: var(--body-fs, 16.5px);
      line-height: 1.78;
      -webkit-font-smoothing: antialiased;
    }}

    .progress-track {{
      position: fixed;
      top: 0;
      left: 0;
      right: 0;
      height: 3px;
      background: transparent;
      z-index: 1000;
      pointer-events: none;
    }}

    .progress-bar {{
      height: 100%;
      width: 0%;
      background: linear-gradient(90deg, var(--accent), var(--accent-secondary));
      transition: width 0.08s linear;
    }}

    .layout {{
      display: grid;
      grid-template-columns: var(--left-w) minmax(0, 1fr) var(--right-w);
      min-height: 100vh;
    }}

    aside.left-nav {{
      position: sticky;
      top: 0;
      height: 100vh;
      overflow-y: auto;
      background: var(--surface);
      border-right: 1px solid var(--border);
      padding: 1.15rem 1rem 2rem;
    }}

    .sidebar-brand {{
      display: inline-block;
      font-family: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 0.7rem;
      font-weight: 700;
      color: var(--accent);
      background: var(--accent-soft);
      padding: 0.15rem 0.5rem;
      border-radius: 999px;
      margin-bottom: 0.45rem;
    }}

    .sidebar-title {{
      font-size: 1.12rem;
      font-weight: 800;
      margin: 0 0 0.2rem;
      letter-spacing: -0.02em;
    }}

    .sidebar-sub {{
      font-size: 0.74rem;
      color: var(--muted);
      margin: 0 0 0.85rem;
      word-break: break-all;
    }}

    .search-wrap {{
      position: relative;
      margin-bottom: 0.85rem;
    }}

    #search {{
      width: 100%;
      padding: 0.5rem 2rem 0.5rem 0.65rem;
      border: 1px solid var(--border);
      border-radius: 8px;
      font-family: inherit;
      font-size: 0.85rem;
      background: var(--surface-alt);
      color: var(--text);
      outline: none;
    }}

    #search:focus {{
      border-color: var(--accent);
      box-shadow: 0 0 0 3px var(--accent-soft);
    }}

    .kbd-hint {{
      position: absolute;
      right: 0.55rem;
      top: 50%;
      transform: translateY(-50%);
      font-family: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 0.7rem;
      color: var(--muted);
      border: 1px solid var(--border);
      border-radius: 4px;
      padding: 0.02rem 0.35rem;
      pointer-events: none;
    }}

    .sidebar-group-label {{
      font-family: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 0.65rem;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: var(--muted);
      margin: 1rem 0 0.4rem;
      padding-top: 0.75rem;
      border-top: 1px solid var(--border);
    }}

    .nav-item {{
      display: flex;
      align-items: flex-start;
      gap: 0.5rem;
      padding: 0.48rem 0.58rem;
      border-radius: 8px;
      color: var(--text);
      text-decoration: none;
      margin-bottom: 0.2rem;
      transition: background-color 0.15s ease, color 0.15s ease;
    }}

    .nav-item:hover {{
      background: var(--surface-alt);
    }}

    .nav-item.active {{
      background: var(--accent-soft);
      color: var(--accent);
    }}

    .external-html-item:hover {{
      color: var(--accent-secondary);
    }}

    .nav-num {{
      font-family: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 0.72rem;
      font-weight: 700;
      color: var(--muted);
      padding-top: 0.15rem;
      min-width: 1.45rem;
    }}

    .external-html-item .nav-num {{
      color: var(--accent-secondary);
    }}

    .nav-item.active .nav-num {{
      color: var(--accent);
    }}

    .nav-main {{
      min-width: 0;
      flex: 1;
    }}

    .nav-title {{
      display: block;
      font-size: 0.86rem;
      font-weight: 600;
      line-height: 1.35;
    }}

    .nav-meta {{
      display: flex;
      align-items: center;
      gap: 0.35rem;
      margin-top: 0.2rem;
    }}

    .nav-path {{
      font-size: 0.68rem;
      color: var(--muted);
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }}

    .badge {{
      font-family: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 0.62rem;
      font-weight: 700;
      padding: 0.07rem 0.38rem;
      border-radius: 5px;
      letter-spacing: 0.02em;
    }}

    .badge-md {{
      background: var(--accent-soft);
      color: var(--accent);
    }}

    .badge-c {{
      background: rgba(15, 118, 110, 0.14);
      color: var(--accent-secondary);
    }}

    html[data-theme="dark"] .badge-c {{
      background: rgba(137, 220, 235, 0.15);
      color: #89dceb;
    }}

    .badge-cpp {{
      background: rgba(180, 83, 9, 0.14);
      color: var(--accent);
    }}

    html[data-theme="dark"] .badge-cpp {{
      background: rgba(249, 226, 175, 0.15);
      color: #f9e2af;
    }}

    .badge-html {{
      background: rgba(203, 166, 247, 0.18);
      color: var(--accent-secondary);
    }}

    main {{
      max-width: var(--section-max);
      width: 100%;
      margin: 0 auto;
      padding: 2rem 2.25rem 12rem;
      transition: max-width 0.2s ease;
    }}

    aside.right-rail {{
      position: sticky;
      top: 0;
      height: 100vh;
      overflow-y: auto;
      background: var(--surface);
      border-left: 1px solid var(--border);
      padding: 1.1rem 1rem 2.5rem;
      display: flex;
      flex-direction: column;
      gap: 1.15rem;
    }}

    .settings-panel {{
      border: 1px solid var(--border);
      border-radius: 10px;
      background: var(--surface-alt);
      overflow: hidden;
    }}

    .settings-toggle {{
      width: 100%;
      border: none;
      background: transparent;
      color: var(--text);
      padding: 0.65rem 0.75rem;
      font-family: inherit;
      font-size: 0.82rem;
      font-weight: 700;
      display: flex;
      justify-content: space-between;
      align-items: center;
      cursor: pointer;
    }}

    .settings-toggle:hover {{
      color: var(--accent);
    }}

    .settings-chevron {{
      font-size: 0.8rem;
      color: var(--muted);
      transition: transform 0.15s ease;
    }}

    .settings-panel.collapsed .settings-chevron {{
      transform: rotate(-90deg);
    }}

    .settings-body {{
      padding: 0.15rem 0.75rem 0.8rem;
      display: flex;
      flex-direction: column;
      gap: 0.8rem;
      border-top: 1px solid var(--border);
    }}

    .settings-panel.collapsed .settings-body {{
      display: none;
    }}

    .rail-section {{
      display: flex;
      flex-direction: column;
      gap: 0.45rem;
    }}

    .rail-heading {{
      font-family: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 0.66rem;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: var(--muted);
      margin: 0;
    }}

    .btn-row {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.35rem;
    }}

    .ctrl-btn {{
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      padding: 0.3rem 0.56rem;
      border-radius: 6px;
      font-family: inherit;
      font-size: 0.74rem;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.14s ease;
    }}

    .ctrl-btn:hover {{
      border-color: var(--accent);
      color: var(--accent);
    }}

    .ctrl-btn.active {{
      background: var(--accent);
      border-color: var(--accent);
      color: #ffffff;
    }}

    html[data-theme="dark"] .ctrl-btn.active {{
      color: #11111b;
    }}

    .outline-card {{
      background: var(--surface-alt);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 0.6rem 0.7rem;
    }}

    .outline-page-num {{
      font-family: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 0.7rem;
      font-weight: 700;
      color: var(--accent);
    }}

    .outline-page-title {{
      font-size: 0.86rem;
      font-weight: 700;
      line-height: 1.35;
      margin-top: 0.15rem;
    }}

    .outline-list {{
      list-style: none;
      margin: 0;
      padding: 0;
      display: flex;
      flex-direction: column;
      gap: 0.15rem;
    }}

    .outline-link {{
      display: block;
      text-decoration: none;
      color: var(--muted);
      font-size: 0.8rem;
      line-height: 1.38;
      padding: 0.28rem 0.5rem;
      border-left: 2px solid transparent;
      border-radius: 0 6px 6px 0;
      transition: all 0.14s ease;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }}

    .outline-link.level-3 {{
      padding-left: 1.05rem;
      font-size: 0.76rem;
    }}

    .outline-link.level-4 {{
      padding-left: 1.55rem;
      font-size: 0.73rem;
    }}

    .outline-link:hover {{
      color: var(--text);
      background: var(--surface-alt);
    }}

    .outline-link.active {{
      color: var(--accent);
      background: var(--accent-soft);
      border-left-color: var(--accent);
      font-weight: 600;
    }}

    .outline-empty {{
      font-size: 0.78rem;
      color: var(--muted);
      margin: 0;
      padding: 0.25rem 0;
    }}

    .book-intro {{
      margin-bottom: 2.5rem;
      padding-bottom: 1.6rem;
      border-bottom: 1px solid var(--border);
    }}

    .book-kicker {{
      font-family: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 0.76rem;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: var(--accent);
      margin-bottom: 0.45rem;
    }}

    .book-intro h1 {{
      margin: 0 0 0.5rem;
      font-size: 2.15rem;
      line-height: 1.18;
      letter-spacing: -0.025em;
    }}

    .book-intro p {{
      margin: 0;
      color: var(--muted);
      font-size: 1rem;
    }}

    .note-section {{
      padding: 1.85rem 0 2.35rem;
      border-bottom: 1px solid var(--border);
      scroll-margin-top: 1.5rem;
    }}

    .note-section:last-of-type {{
      border-bottom: none;
    }}

    .note-section.collapsed .note-body,
    .note-section.collapsed .section-footer-nav {{
      display: none;
    }}

    .note-section.collapsed {{
      padding-bottom: 1.25rem;
    }}

    .note-header {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 0.5rem 1rem;
      margin-bottom: 1.2rem;
    }}

    .note-heading-group {{
      display: flex;
      align-items: center;
      gap: 0.55rem;
      min-width: 0;
    }}

    .collapse-btn {{
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--muted);
      width: 1.55rem;
      height: 1.55rem;
      border-radius: 6px;
      font-size: 0.85rem;
      line-height: 1;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
      transition: transform 0.15s ease, color 0.15s ease, border-color 0.15s ease;
    }}

    .collapse-btn:hover {{
      border-color: var(--accent);
      color: var(--accent);
    }}

    .note-section.collapsed .collapse-btn {{
      transform: rotate(-90deg);
    }}

    .chapter-tag {{
      font-family: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 0.85rem;
      font-weight: 700;
      color: var(--accent);
    }}

    .note-header h2 {{
      margin: 0;
      font-size: 1.48rem;
      line-height: 1.28;
      letter-spacing: -0.02em;
    }}

    .anchor-link {{
      color: inherit;
      text-decoration: none;
    }}

    .anchor-link:hover {{
      color: var(--accent);
      text-decoration: underline;
    }}

    .note-meta {{
      display: flex;
      align-items: center;
      gap: 0.45rem;
      font-size: 0.78rem;
      color: var(--muted);
    }}

    .note-body > *:first-child {{
      margin-top: 0;
    }}

    .note-body p {{
      margin: 0 0 1.08rem;
    }}

    .note-body h2,
    .note-body h3,
    .note-body h4 {{
      scroll-margin-top: 1.5rem;
    }}

    .note-body h3 {{
      margin: 1.7rem 0 0.65rem;
      font-size: 1.18rem;
      line-height: 1.35;
      letter-spacing: -0.01em;
    }}

    .note-body ul,
    .note-body ol {{
      margin: 0 0 1.2rem;
      padding-left: 1.5rem;
    }}

    .note-body li {{
      margin-bottom: 0.35rem;
    }}

    .code-block-wrapper {{
      margin: 1.3rem 0;
      border: 1px solid var(--border);
      border-radius: 10px;
      overflow: hidden;
      background: var(--code-bg);
      box-shadow: var(--shadow);
    }}

    .code-toolbar {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 0.4rem 0.8rem;
      background: var(--code-header-bg);
      border-bottom: 1px solid var(--border);
    }}

    .code-lang {{
      font-family: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 0.72rem;
      font-weight: 700;
      letter-spacing: 0.05em;
      color: var(--accent);
    }}

    .copy-btn {{
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      border-radius: 6px;
      padding: 0.22rem 0.58rem;
      font-family: inherit;
      font-size: 0.73rem;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.14s ease;
    }}

    .copy-btn:hover {{
      border-color: var(--accent);
      color: var(--accent);
    }}

    .copy-btn.copied {{
      background: #15803d;
      border-color: #15803d;
      color: #ffffff;
    }}

    .code-block-wrapper .highlight,
    .code-block-wrapper pre {{
      margin: 0;
      border: none;
      border-radius: 0;
      background: transparent;
      overflow-x: auto;
    }}

    .code-block-wrapper pre {{
      padding: 0.95rem 1.1rem;
      line-height: 1.58;
    }}

    html[data-wrap="on"] .code-block-wrapper pre,
    html[data-wrap="on"] .code-block-wrapper code {{
      white-space: pre-wrap;
      word-break: break-word;
    }}

    .code-block-wrapper pre {{
      counter-reset: line;
    }}

    html[data-lines="on"] .code-line::before {{
      counter-increment: line;
      content: counter(line);
      display: inline-block;
      width: 2.6ch;
      margin-right: 1rem;
      text-align: right;
      color: var(--muted);
      opacity: 0.7;
      user-select: none;
      font-size: 0.82em;
    }}

    code {{
      font-family: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 0.88em;
    }}

    :not(pre):not(.highlight) > code {{
      background: var(--inline-code-bg);
      color: var(--inline-code-text);
      padding: 0.14rem 0.42rem;
      border-radius: 5px;
      font-weight: 500;
    }}

    blockquote {{
      margin: 1.3rem 0;
      padding: 0.8rem 1.15rem;
      border-left: 3.5px solid var(--accent);
      background: var(--surface-alt);
      border-radius: 0 8px 8px 0;
    }}

    blockquote.callout-warn {{
      border-left-color: #f38ba8;
      background: rgba(243, 139, 168, 0.08);
    }}

    blockquote > *:last-child {{
      margin-bottom: 0;
    }}

    .table-wrap {{
      width: 100%;
      overflow-x: auto;
      margin: 1.3rem 0;
      border: 1px solid var(--border);
      border-radius: 8px;
      background: var(--surface);
    }}

    table {{
      border-collapse: collapse;
      width: 100%;
    }}

    th, td {{
      border-bottom: 1px solid var(--border);
      border-right: 1px solid var(--border);
      padding: 0.55rem 0.75rem;
      text-align: left;
    }}

    th:last-child, td:last-child {{
      border-right: none;
    }}

    tr:last-child td {{
      border-bottom: none;
    }}

    th {{
      background: var(--surface-alt);
      font-weight: 700;
    }}

    img {{
      max-width: 100%;
      height: auto;
      border-radius: 8px;
      border: 1px solid var(--border);
    }}

    .section-footer-nav {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 1rem;
      margin-top: 1.75rem;
      padding-top: 0.9rem;
      border-top: 1px dashed var(--border);
      font-size: 0.84rem;
    }}

    .step-link {{
      color: var(--muted);
      text-decoration: none;
      font-weight: 600;
    }}

    .step-link:hover {{
      color: var(--accent);
      text-decoration: underline;
    }}

    .back-to-top {{
      position: fixed;
      right: 1.25rem;
      bottom: 1.25rem;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      font-family: inherit;
      font-weight: 700;
      font-size: 0.78rem;
      padding: 0.55rem 0.85rem;
      border-radius: 999px;
      box-shadow: var(--shadow);
      cursor: pointer;
      opacity: 0;
      pointer-events: none;
      transform: translateY(8px);
      transition: opacity 0.2s ease, transform 0.2s ease, border-color 0.15s ease;
      z-index: 900;
    }}

    .back-to-top:hover {{
      border-color: var(--accent);
      color: var(--accent);
    }}

    .back-to-top.visible {{
      opacity: 1;
      pointer-events: auto;
      transform: translateY(0);
    }}

    html[data-theme="light"] {{
      {light_pygments}
    }}
    html[data-theme="dark"] {{
      {dark_pygments}
    }}

    @media (max-width: 1120px) {{
      .layout {{
        grid-template-columns: var(--left-w) minmax(0, 1fr);
      }}
      aside.right-rail {{
        position: static;
        height: auto;
        border-left: none;
        border-top: 1px solid var(--border);
        grid-column: 1 / -1;
      }}
    }}

    @media (max-width: 820px) {{
      .layout {{
        grid-template-columns: 1fr;
      }}
      aside.left-nav {{
        position: static;
        height: auto;
        border-right: none;
        border-bottom: 1px solid var(--border);
      }}
      main {{
        padding: 1.25rem 1.1rem 8rem;
      }}
    }}

    @media print {{
      .progress-track,
      aside.left-nav,
      aside.right-rail,
      .collapse-btn,
      .copy-btn,
      .back-to-top,
      .section-footer-nav {{
        display: none !important;
      }}
      body {{
        background: #ffffff;
        color: #000000;
      }}
      .layout {{
        display: block;
      }}
      main {{
        max-width: 100%;
        padding: 0;
      }}
    }}
  </style>
</head>
<body>
  <div class="progress-track" aria-hidden="true">
    <div class="progress-bar" id="reading-progress"></div>
  </div>

  <div class="layout">
    <aside class="left-nav">
      <div class="sidebar-brand">NOTES HANDBOOK</div>
      <div class="sidebar-title">{escape(src_dir.name)}</div>
      <div class="sidebar-sub">{len(section_notes)} sections · {len(html_links)} HTML · {escape(str(src_dir))}</div>
      <div class="search-wrap">
        <input id="search" type="search" placeholder="Search notes, C/C++, HTML..." />
        <span class="kbd-hint">/</span>
      </div>
      <nav id="nav-list">
        {nav_html}
        {html_nav_section}
      </nav>
    </aside>

    <main>
      <header class="book-intro">
        <div class="book-kicker">Compiled Study Notes</div>
        <h1>{escape(src_dir.name)}</h1>
        <p>Markdown notes and C/C++ source files compiled in-page; standalone HTML files open in a new tab from the left sidebar.</p>
      </header>
      {sections_html}
    </main>

    <aside class="right-rail" aria-label="Settings and page outline">
      <div class="settings-panel" id="settings-panel">
        <button type="button" class="settings-toggle" id="settings-toggle" aria-expanded="true">
          <span>Settings</span>
          <span class="settings-chevron">▾</span>
        </button>
        <div class="settings-body">
          <div class="rail-section">
            <div class="rail-heading">Theme</div>
            <div class="btn-row">
              <button type="button" class="ctrl-btn active" data-theme-btn="light">Light</button>
              <button type="button" class="ctrl-btn" data-theme-btn="dark">Dark</button>
            </div>
          </div>

          <div class="rail-section">
            <div class="rail-heading">Font Size</div>
            <div class="btn-row">
              <button type="button" class="ctrl-btn" data-font-btn="sm">Small</button>
              <button type="button" class="ctrl-btn active" data-font-btn="md">Medium</button>
              <button type="button" class="ctrl-btn" data-font-btn="lg">Large</button>
              <button type="button" class="ctrl-btn" data-font-btn="xl">XL</button>
            </div>
          </div>

          <div class="rail-section">
            <div class="rail-heading">Section Width</div>
            <div class="btn-row">
              <button type="button" class="ctrl-btn" data-width-btn="compact">Compact</button>
              <button type="button" class="ctrl-btn active" data-width-btn="standard">Standard</button>
              <button type="button" class="ctrl-btn" data-width-btn="wide">Wide</button>
              <button type="button" class="ctrl-btn" data-width-btn="wider">Wider</button>
            </div>
          </div>

          <div class="rail-section">
            <div class="rail-heading">Code &amp; Sections</div>
            <div class="btn-row">
              <button type="button" class="ctrl-btn" id="wrap-btn" aria-pressed="false">Wrap Code</button>
              <button type="button" class="ctrl-btn" id="lines-btn" aria-pressed="false">Line Numbers</button>
              <button type="button" class="ctrl-btn" id="expand-all-btn">Expand All</button>
              <button type="button" class="ctrl-btn" id="collapse-all-btn">Collapse All</button>
            </div>
          </div>
        </div>
      </div>

      <div class="rail-section" id="page-outline-box">
        <div class="rail-heading">On This Section</div>
        <div class="outline-card" id="outline-current-card">
          <div class="outline-page-num" id="outline-num">#01</div>
          <div class="outline-page-title" id="outline-title">Loading...</div>
        </div>
        <ul class="outline-list" id="outline-list"></ul>
      </div>
    </aside>
  </div>

  <button type="button" class="back-to-top" id="back-to-top" aria-label="Back to top">↑ Top</button>

  <script>
    const OUTLINE_DATA = {outline_json};
    const htmlEl = document.documentElement;
    const themeBtns = Array.from(document.querySelectorAll("[data-theme-btn]"));
    const fontBtns = Array.from(document.querySelectorAll("[data-font-btn]"));
    const widthBtns = Array.from(document.querySelectorAll("[data-width-btn]"));
    const wrapBtn = document.getElementById("wrap-btn");
    const linesBtn = document.getElementById("lines-btn");
    const settingsPanel = document.getElementById("settings-panel");
    const settingsToggle = document.getElementById("settings-toggle");

    const validWidths = ["compact", "standard", "wide", "wider"];
    const validFonts = ["sm", "md", "lg", "xl"];

    function applySettingsCollapsed(collapsed) {{
      settingsPanel.classList.toggle("collapsed", collapsed);
      settingsToggle.setAttribute("aria-expanded", collapsed ? "false" : "true");
      try {{ localStorage.setItem("notes_settings_collapsed", collapsed ? "1" : "0"); }} catch (_) {{}}
    }}

    settingsToggle.addEventListener("click", () => {{
      applySettingsCollapsed(!settingsPanel.classList.contains("collapsed"));
    }});

    function applyTheme(theme) {{
      htmlEl.setAttribute("data-theme", theme);
      try {{ localStorage.setItem("notes_theme", theme); }} catch (_) {{}}
      for (const btn of themeBtns) {{
        btn.classList.toggle("active", btn.getAttribute("data-theme-btn") === theme);
      }}
    }}

    function applyFont(font) {{
      htmlEl.setAttribute("data-font", font);
      try {{ localStorage.setItem("notes_font", font); }} catch (_) {{}}
      for (const btn of fontBtns) {{
        btn.classList.toggle("active", btn.getAttribute("data-font-btn") === font);
      }}
    }}

    function applyWidth(width) {{
      htmlEl.setAttribute("data-width", width);
      try {{ localStorage.setItem("notes_width", width); }} catch (_) {{}}
      for (const btn of widthBtns) {{
        btn.classList.toggle("active", btn.getAttribute("data-width-btn") === width);
      }}
    }}

    function applyWrap(state) {{
      const val = state === "on" ? "on" : "off";
      htmlEl.setAttribute("data-wrap", val);
      wrapBtn.classList.toggle("active", val === "on");
      wrapBtn.setAttribute("aria-pressed", val === "on" ? "true" : "false");
      try {{ localStorage.setItem("notes_wrap", val); }} catch (_) {{}}
    }}

    function applyLines(state) {{
      const val = state === "on" ? "on" : "off";
      htmlEl.setAttribute("data-lines", val);
      linesBtn.classList.toggle("active", val === "on");
      linesBtn.setAttribute("aria-pressed", val === "on" ? "true" : "false");
      try {{ localStorage.setItem("notes_lines", val); }} catch (_) {{}}
    }}

    for (const btn of themeBtns) {{
      btn.addEventListener("click", () => applyTheme(btn.getAttribute("data-theme-btn")));
    }}
    for (const btn of fontBtns) {{
      btn.addEventListener("click", () => applyFont(btn.getAttribute("data-font-btn")));
    }}
    for (const btn of widthBtns) {{
      btn.addEventListener("click", () => applyWidth(btn.getAttribute("data-width-btn")));
    }}
    wrapBtn.addEventListener("click", () => {{
      applyWrap(htmlEl.getAttribute("data-wrap") === "on" ? "off" : "on");
    }});
    linesBtn.addEventListener("click", () => {{
      applyLines(htmlEl.getAttribute("data-lines") === "on" ? "off" : "on");
    }});

    try {{
      const savedCollapsed = localStorage.getItem("notes_settings_collapsed");
      if (savedCollapsed === "1") applySettingsCollapsed(true);
      const savedTheme = localStorage.getItem("notes_theme");
      if (savedTheme === "light" || savedTheme === "dark") applyTheme(savedTheme);
      const savedFont = localStorage.getItem("notes_font");
      if (validFonts.includes(savedFont)) applyFont(savedFont);
      const savedWidth = localStorage.getItem("notes_width");
      if (validWidths.includes(savedWidth)) applyWidth(savedWidth);
      const savedWrap = localStorage.getItem("notes_wrap");
      if (savedWrap === "on" || savedWrap === "off") applyWrap(savedWrap);
      const savedLines = localStorage.getItem("notes_lines");
      if (savedLines === "on" || savedLines === "off") applyLines(savedLines);
    }} catch (_) {{}}

    const input = document.getElementById("search");
    const navItems = Array.from(document.querySelectorAll(".nav-item"));
    input.addEventListener("input", () => {{
      const q = input.value.trim().toLowerCase();
      for (const el of navItems) {{
        const hay = el.getAttribute("data-search") || "";
        el.style.display = !q || hay.includes(q) ? "" : "none";
      }}
    }});

    document.addEventListener("keydown", (e) => {{
      const activeTag = document.activeElement ? document.activeElement.tagName.toLowerCase() : "";
      const isTyping = activeTag === "input" || activeTag === "textarea";
      if (e.key === "/" && !isTyping) {{
        e.preventDefault();
        input.focus();
      }} else if (e.key === "Escape" && document.activeElement === input) {{
        input.value = "";
        input.dispatchEvent(new Event("input"));
        input.blur();
      }}
    }});

    const sections = Array.from(document.querySelectorAll(".note-section"));
    function setSectionCollapsed(sec, collapsed) {{
      sec.classList.toggle("collapsed", collapsed);
      const btn = sec.querySelector(".collapse-btn");
      if (btn) btn.setAttribute("aria-expanded", collapsed ? "false" : "true");
    }}

    for (const sec of sections) {{
      const btn = sec.querySelector(".collapse-btn");
      if (btn) {{
        btn.addEventListener("click", () => {{
          setSectionCollapsed(sec, !sec.classList.contains("collapsed"));
        }});
      }}
    }}

    document.getElementById("expand-all-btn").addEventListener("click", () => {{
      for (const sec of sections) setSectionCollapsed(sec, false);
    }});
    document.getElementById("collapse-all-btn").addEventListener("click", () => {{
      for (const sec of sections) setSectionCollapsed(sec, true);
    }});

    const progressBar = document.getElementById("reading-progress");
    const backToTop = document.getElementById("back-to-top");

    const outlineNumEl = document.getElementById("outline-num");
    const outlineTitleEl = document.getElementById("outline-title");
    const outlineListEl = document.getElementById("outline-list");
    let currentOutlineSectionId = null;

    function renderOutlineForSection(secId) {{
      const info = OUTLINE_DATA[secId];
      if (!info) return;
      outlineNumEl.textContent = "#" + info.num;
      outlineTitleEl.textContent = info.title;
      outlineListEl.innerHTML = "";

      if (!info.headings || info.headings.length === 0) {{
        const p = document.createElement("p");
        p.className = "outline-empty";
        p.textContent = "No subheadings in this section.";
        outlineListEl.appendChild(p);
        return;
      }}

      for (const h of info.headings) {{
        const li = document.createElement("li");
        const a = document.createElement("a");
        a.className = `outline-link level-${{h.level}}`;
        a.href = `#${{h.id}}`;
        a.textContent = h.text;
        a.title = h.text;
        a.setAttribute("data-outline-target", h.id);
        li.appendChild(a);
        outlineListEl.appendChild(li);
      }}
    }}

    function highlightActiveSubheading() {{
      const links = Array.from(outlineListEl.querySelectorAll(".outline-link"));
      if (links.length === 0) return;

      let activeId = links[0].getAttribute("data-outline-target");
      for (const link of links) {{
        const targetId = link.getAttribute("data-outline-target");
        const targetEl = targetId ? document.getElementById(targetId) : null;
        if (!targetEl) continue;
        const rect = targetEl.getBoundingClientRect();
        if (rect.top <= window.innerHeight * 0.28) {{
          activeId = targetId;
        }}
      }}

      for (const link of links) {{
        link.classList.toggle("active", link.getAttribute("data-outline-target") === activeId);
      }}
    }}

    if (sections.length > 0) {{
      currentOutlineSectionId = sections[0].id;
      renderOutlineForSection(currentOutlineSectionId);
      highlightActiveSubheading();
    }} else {{
      outlineNumEl.textContent = "--";
      outlineTitleEl.textContent = "No compiled sections";
      outlineListEl.innerHTML = "<p class='outline-empty'>Open an HTML file from the left sidebar.</p>";
    }}

    function updateScrollUI() {{
      const scrollTop = window.scrollY || document.documentElement.scrollTop || 0;
      const docHeight = document.documentElement.scrollHeight - window.innerHeight;
      const pct = docHeight > 0 ? Math.min(100, Math.max(0, (scrollTop / docHeight) * 100)) : 0;
      progressBar.style.width = pct.toFixed(2) + "%";
      backToTop.classList.toggle("visible", scrollTop > 400);
      highlightActiveSubheading();
    }}

    backToTop.addEventListener("click", () => {{
      window.scrollTo({{ top: 0, behavior: "smooth" }});
    }});

    window.addEventListener("scroll", updateScrollUI, {{ passive: true }});
    window.addEventListener("resize", updateScrollUI, {{ passive: true }});
    updateScrollUI();

    const navByTarget = new Map();
    for (const item of navItems) {{
      const target = item.getAttribute("data-target");
      if (target) navByTarget.set(target, item);
    }}

    function setActiveNav(id) {{
      for (const item of navItems) {{
        if (!item.classList.contains("external-html-item")) {{
          item.classList.toggle("active", item.getAttribute("data-target") === id);
        }}
      }}
      const activeEl = navByTarget.get(id);
      if (activeEl) {{
        activeEl.scrollIntoView({{ block: "nearest", behavior: "smooth" }});
      }}
      if (id && id !== currentOutlineSectionId && OUTLINE_DATA[id]) {{
        currentOutlineSectionId = id;
        renderOutlineForSection(id);
      }}
      highlightActiveSubheading();
    }}

    if ("IntersectionObserver" in window && sections.length > 0) {{
      const visibleIds = new Set();
      const observer = new IntersectionObserver(
        (entries) => {{
          for (const entry of entries) {{
            if (entry.isIntersecting) {{
              visibleIds.add(entry.target.id);
            }} else {{
              visibleIds.delete(entry.target.id);
            }}
          }}
          if (visibleIds.size > 0) {{
            const firstVisible = sections.find((s) => visibleIds.has(s.id));
            if (firstVisible) setActiveNav(firstVisible.id);
          }}
        }},
        {{
          rootMargin: "-12% 0px -65% 0px",
          threshold: [0, 0.1],
        }}
      );
      for (const sec of sections) observer.observe(sec);
    }}

    for (const btn of document.querySelectorAll(".copy-btn")) {{
      btn.addEventListener("click", async () => {{
        const wrapper = btn.closest(".code-block-wrapper");
        const codeTarget = wrapper ? wrapper.querySelector("code") || wrapper.querySelector("pre") : null;
        if (!codeTarget) return;

        const lineSpans = codeTarget.querySelectorAll(".code-line");
        const text = lineSpans.length > 0
          ? Array.from(lineSpans).map((s) => s.textContent).join("\\n")
          : codeTarget.innerText;
        if (!text) return;

        try {{
          await navigator.clipboard.writeText(text);
        }} catch (_) {{
          const ta = document.createElement("textarea");
          ta.value = text;
          ta.style.position = "fixed";
          ta.style.opacity = "0";
          document.body.appendChild(ta);
          ta.select();
          document.execCommand("copy");
          document.body.removeChild(ta);
        }}

        const prev = btn.textContent;
        btn.textContent = "Copied!";
        btn.classList.add("copied");
        setTimeout(() => {{
          btn.textContent = prev || "Copy";
          btn.classList.remove("copied");
        }}, 1500);
      }});
    }}
  </script>
</body>
</html>
"""


def main():
    if not SRC_DIR.exists():
        raise FileNotFoundError(f"Source directory not found: {SRC_DIR}")

    section_notes, html_links = collect_notes(SRC_DIR, DEST_HTML)
    DEST_HTML.parent.mkdir(parents=True, exist_ok=True)
    html_out = render_bundle(section_notes, html_links, SRC_DIR)
    DEST_HTML.write_text(html_out, encoding="utf-8")
    print(f"Wrote {len(section_notes)} sections and {len(html_links)} HTML links to {DEST_HTML}")


if __name__ == "__main__":
    main()