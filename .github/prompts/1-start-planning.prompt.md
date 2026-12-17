---
description: Start or resume phases 1-4 (requirements, architecture, design review, planning) for a story
agent: planning-orchestrator
---
Run the planning pipeline for story `${input:storyId:JIRA key or ID, e.g. DOCSYNC-1}`.

Story source: `${input:source:Jira key, Confluence URL, or file path (.docx/.md/.txt)}`

Resume from the checkpoint if one exists. Follow your operating rules: one phase at a time, human approval after each.
