# Code Review - <STORY-ID>

**Scope:** <commit range / files>   **Verdict:** APPROVE | CHANGES_REQUIRED   **Review round:** <n>

## 1. Checklist
| Review Area | Review Question | Result (Pass/Fail/N-A) | Evidence |
|---|---|---|---|
| Correctness | Does each component behave as specified in requirements.md? | | |
| Security | Are secrets excluded from output? Is user input validated? | | |
| Error Handling | Are all API failures, missing files, and empty repos handled gracefully? | | |
| Test Coverage | Do tests cover the happy path AND the 'Not Found' / missing-field edge cases? | | |
| Code Clarity | Are function names self-explanatory? Is logic easy to follow without comments? | | |
| DRY Principle | Is there duplicated logic that can be refactored into a shared function? | | |
| Dependency Safety | Are any known-vulnerable package versions used? | | |

## 2. Findings
| ID | Severity (BLOCKER/MAJOR/MINOR/NIT) | Area | File:line | Finding | Suggested fix | Status |
|---|---|---|---|---|---|---|

## 3. Dependency Audit
<tool and output summary, or "Not Found: pip-audit unavailable - manual check needed">

## 4. Summary
<what is good, what must change>
