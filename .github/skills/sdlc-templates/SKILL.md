---
name: sdlc-templates
description: Markdown templates for every SDLC artifact (requirements, architecture, design review, implementation plan, code review, verification report, PR description). Load before writing any of these documents.
---

# SDLC document templates

Copy the matching template from `templates/` to `docs/stories/<STORY-ID>/` and fill it in. Keep the headings unchanged - orchestrators and quality checks look for them. Replace every `<...>` placeholder; unknown facts become `Not Found`.

| Artifact | Template | Owner agent |
|---|---|---|
| requirements.md | `templates/requirements.md` | requirements-analyst |
| architecture.md | `templates/architecture.md` | architect |
| design-review.md | `templates/design-review.md` | design-reviewer |
| impl-plan.md | `templates/impl-plan.md` | planner |
| code-review.md | `templates/code-review.md` | code-reviewer |
| verification-report.md | `templates/verification-report.md` | verifier |
| pr-description.md | `templates/pr-description.md` | pr-author |
