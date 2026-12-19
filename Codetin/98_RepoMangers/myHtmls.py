from __future__ import annotations

import html
import shutil
from pathlib import Path

# ==============================================================================
# CONFIGURATION - Edit these two paths before running the script
# ==============================================================================
PROJECT_PATH = Path(r"D:\Github\Programming-DSA")
DESTINATION_PATH = Path(r"D:\Github\Programming-DSA_html_export")
# ==============================================================================


def collect_and_index_html(project_dir: Path, dest_dir: Path) -> Path:
    dest_dir.mkdir(parents=True, exist_ok=True)
    index_file = dest_dir / "index.html"

    html_files = sorted(
        p for p in project_dir.rglob("*.html")
        if p.is_file() and p.resolve() != index_file.resolve()
    )

    copied_names: list[str] = []
    for src_file in html_files:
        dest_file = dest_dir / src_file.name
        shutil.copy2(src_file, dest_file)
        copied_names.append(dest_file.name)

    links_html = "\n".join(
        f'    <li><a href="{html.escape(name)}">{html.escape(name)}</a></li>'
        for name in copied_names
    )

    index_file.write_text(
        f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>HTML Index</title>
</head>
<body>
  <h1>HTML Files</h1>
  <ul>
{links_html}
  </ul>
</body>
</html>
""",
        encoding="utf-8",
    )
    return index_file


if __name__ == "__main__":
    collect_and_index_html(PROJECT_PATH, DESTINATION_PATH)