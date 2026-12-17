# <type>(<STORY-ID>): <short title>

## Summary
<2-3 sentences: what was built and why>

## Changes Made
- `path/to/file` - <added/modified>: <reason>

## Test Evidence
```
<pasted test run output, or link to CI results>
```
Verification report: `docs/stories/<STORY-ID>/verification-report.md`

## Known Limitations
- <anything marked `Not Found` or out of scope>

## Reviewer Checklist
- [ ] Requirements in `requirements.md` are all implemented or listed under Known Limitations
- [ ] Architecture matches `architecture.md` (deviations explained)
- [ ] No secrets in code, tests, docs or output
- [ ] Error handling covers API failures, missing files and empty repos
- [ ] Tests cover happy path and 'Not Found' / missing-field cases; CI is green
- [ ] No known-vulnerable dependencies
- [ ] Code is readable and free of duplicated logic
- [ ] CHANGELOG.md entry is accurate
- [ ] Docs updated
