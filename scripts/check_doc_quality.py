#!/usr/bin/env python3
"""Content-quality check for a generated document (stdlib only).

  python scripts/check_doc_quality.py OUTPUT.md --required-sections "Overview,Setup,API" [--min-words 50]

Checks: file non-empty, required sections present, no empty sections, no placeholder text
(TODO/TBD/FIXME/lorem ipsum/{{ }}/<placeholder>), no secrets, no broken relative links.
Reports how many fields are 'Not Found'. Exit 0 = pass, 1 = fail.
"""
import argparse
import re
import sys
from pathlib import Path

SECRET_PATTERNS = [
    r"AKIA[0-9A-Z]{16}", r"ghp_[A-Za-z0-9]{36}", r"github_pat_[A-Za-z0-9_]{50,}",
    r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----", r"xox[baprs]-[A-Za-z0-9-]{10,}",
    r"(?i)(?:api[_-]?key|secret|token|password)\s*[:=]\s*['\"][^'\"\s]{8,}['\"]",
]
PLACEHOLDERS = [r"\bTODO\b", r"\bTBD\b", r"\bFIXME\b", r"(?i)lorem ipsum", r"\{\{.*?\}\}", r"<(?:placeholder|insert[^>]*|your[^>]*)>"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--required-sections", default="")
    ap.add_argument("--min-words", type=int, default=30)
    a = ap.parse_args()
    p = Path(a.path)
    if not p.exists() or p.stat().st_size == 0:
        print(f"FAIL: {p} is missing or empty")
        sys.exit(1)
    text = p.read_text(encoding="utf-8", errors="replace")
    fails, warns = [], []

    if len(text.split()) < a.min_words:
        fails.append(f"document has fewer than {a.min_words} words")

    headings = [(m.start(), m.group(2).strip()) for m in re.finditer(r"^(#{1,6})\s+(.+)$", text, re.M)]
    titles = [t.lower() for _, t in headings]
    for sec in [s.strip() for s in a.required_sections.split(",") if s.strip()]:
        if not any(sec.lower() in t for t in titles):
            fails.append(f"required section missing: '{sec}'")

    lines = text.splitlines()
    for i, ln in enumerate(lines):
        if re.match(r"^#{1,6}\s+", ln):
            nxt = next((x for x in lines[i + 1:] if x.strip()), "")
            if not nxt or re.match(r"^#{1,6}\s+", nxt) and len(re.match(r"^#+", nxt).group()) <= len(re.match(r"^#+", ln).group()):
                fails.append(f"empty section: '{ln.strip()}'")

    for pat in PLACEHOLDERS:
        for m in re.finditer(pat, text):
            fails.append(f"placeholder text found: '{m.group()}'")
    for pat in SECRET_PATTERNS:
        if re.search(pat, text):
            fails.append(f"possible secret matches /{pat[:30]}.../")

    for label, target in re.findall(r"\[([^\]]+)\]\(([^)]+)\)", text):
        if re.match(r"^(https?:|mailto:|#)", target):
            continue
        if not (p.parent / target.split("#")[0]).exists():
            warns.append(f"relative link target not found: {target}")

    nf = len(re.findall(r"Not Found", text))
    print(f"Document: {p}  words={len(text.split())}  sections={len(headings)}  'Not Found' fields={nf}")
    for w in warns:
        print("WARN:", w)
    for f in sorted(set(fails)):
        print("FAIL:", f)
    print("RESULT:", "FAIL" if fails else "PASS")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
