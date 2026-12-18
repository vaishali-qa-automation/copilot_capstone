#!/usr/bin/env python3
"""Fetch a Jira issue via REST and write docs/stories/<KEY>/input/story.md (stdlib only).
Fallback for when the Atlassian MCP server is unavailable.

  export JIRA_URL=https://your-jira.example.com
  export JIRA_PAT=<personal access token>      # Jira Data Center/Server PAT (Bearer)
  python scripts/fetch_jira_story.py PROJ-123 [--insecure]

For Jira Cloud set JIRA_EMAIL as well; basic auth (email:token) is then used.
"""
import base64
import json
import os
import ssl
import sys
import urllib.error
import urllib.request
from pathlib import Path


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        sys.exit(__doc__)
    key = args[0]
    base = os.environ.get("JIRA_URL", "").rstrip("/")
    token = os.environ.get("JIRA_PAT") or os.environ.get("JIRA_PERSONAL_TOKEN")
    if not base or not token:
        sys.exit("Set JIRA_URL and JIRA_PAT (or JIRA_PERSONAL_TOKEN) environment variables.")
    email = os.environ.get("JIRA_EMAIL")
    auth = ("Basic " + base64.b64encode(f"{email}:{token}".encode()).decode()) if email else f"Bearer {token}"
    ctx = ssl._create_unverified_context() if "--insecure" in sys.argv else None
    url = f"{base}/rest/api/2/issue/{key}?fields=summary,description,issuetype,priority,status,labels,components,issuelinks,comment"
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": auth,
            "Accept": "application/json",
            "User-Agent": "copilot-capstone-fetch-jira-story/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=30) as r:
            issue = json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"Jira returned HTTP {e.code} for {key}: {e.reason}")
    except Exception as e:  # network, SSL, DNS
        sys.exit(f"Could not reach Jira: {e}")

    f = issue.get("fields", {})
    name = lambda v: (v or {}).get("name", "Not Found")
    lines = [f"# {key}: {f.get('summary', 'Not Found')}", "",
             f"- **Type:** {name(f.get('issuetype'))}",
             f"- **Status:** {name(f.get('status'))}",
             f"- **Priority:** {name(f.get('priority'))}",
             f"- **Labels:** {', '.join(f.get('labels') or []) or 'Not Found'}",
             f"- **Components:** {', '.join(c['name'] for c in f.get('components') or []) or 'Not Found'}",
             "", "## Description", "", f.get("description") or "Not Found", ""]
    links = f.get("issuelinks") or []
    if links:
        lines += ["## Linked issues", ""]
        for l in links:
            other = l.get("outwardIssue") or l.get("inwardIssue") or {}
            lines.append(f"- {l['type'].get('name')}: {other.get('key')} - {other.get('fields', {}).get('summary', '')}")
        lines.append("")
    comments = (f.get("comment") or {}).get("comments") or []
    if comments:
        lines += ["## Comments", ""]
        for c in comments:
            lines += [f"**{c.get('author', {}).get('displayName', 'unknown')}** ({c.get('created', '')[:10]}):", c.get("body", ""), ""]
    dest = Path("docs/stories") / key / "input" / "story.md"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {dest}")


if __name__ == "__main__":
    main()
