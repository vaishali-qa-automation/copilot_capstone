#!/usr/bin/env python3
"""Convert a user story file (.docx / .md / .txt) into docs/stories/<STORY>/input/story.md (stdlib only).

  python scripts/extract_story.py path/to/story.docx STORY-123
"""
import shutil
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def para_text(p) -> str:
    return "".join(t.text or "" for t in p.iter(W + "t")).strip()


def docx_to_md(path: Path) -> str:
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    body = root.find(W + "body")
    out = []
    for el in body:
        if el.tag == W + "p":
            txt = para_text(el)
            if not txt:
                continue
            style = el.find(f"{W}pPr/{W}pStyle")
            sid = style.get(W + "val", "") if style is not None else ""
            if sid.lower().startswith("heading"):
                level = "".join(c for c in sid if c.isdigit()) or "1"
                out.append("#" * min(int(level), 6) + " " + txt)
            elif el.find(f"{W}pPr/{W}numPr") is not None:
                out.append("- " + txt)
            else:
                out.append(txt)
        elif el.tag == W + "tbl":
            for row in el.iter(W + "tr"):
                cells = [" ".join(para_text(p) for p in c.iter(W + "p")).strip() for c in row.iter(W + "tc")]
                out.append("| " + " | ".join(cells) + " |")
    return "\n\n".join(out) + "\n"


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, story = Path(sys.argv[1]), sys.argv[2]
    if not src.exists():
        sys.exit(f"File not found: {src}")
    dest = Path("docs/stories") / story / "input" / "story.md"
    dest.parent.mkdir(parents=True, exist_ok=True)
    ext = src.suffix.lower()
    if ext == ".docx":
        dest.write_text(docx_to_md(src), encoding="utf-8")
    elif ext in (".md", ".txt"):
        shutil.copyfile(src, dest)
    else:
        sys.exit(f"Unsupported file type '{ext}'. Use .docx, .md or .txt, or paste the story text.")
    print(f"Wrote {dest}")


if __name__ == "__main__":
    main()
