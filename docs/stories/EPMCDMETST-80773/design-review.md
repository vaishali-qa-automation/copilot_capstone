# Design Review - EPMCDMETST-80773

**Reviewed:** architecture.md rev 3   **Verdict:** APPROVE   **Review round:** 2

## 1. Summary
The revised architecture resolves the Round 1 NFR-001 finding. It defines a fail-closed secret-handling policy for heading labels, complete rendered index text, filenames, and the complete generated README, with fixed safe output and no README modification. Its test strategy explicitly requires secret scans of stdout, stderr, and the generated README with zero hits. All requirements remain mapped to components, and no BLOCKER or MAJOR finding remains open.

Architecture rev 3 reconciles the exact empty/missing docs stdout text to `Not Found: no Markdown files found in docs/` in §§5–7, matching the latest requirements and acceptance criteria. This reconciliation does not change the resolved NFR-001 decision or any requirement/component mapping, so the existing APPROVE remains valid and no new finding or required architecture change is added.

## 2. Findings
| ID | Severity (BLOCKER/MAJOR/MINOR) | Area | Finding | Recommendation | Status (Open/Resolved/Accepted) |
|---|---|---|---|---|---|
| F-001 | BLOCKER | Security / NFR-001 | Round 1 found no explicit secret-handling policy or secret-output scan. | Define a concrete fail-closed policy and require secret scans of stdout, stderr, and generated README. | Resolved |

## 3. Requirement Coverage Gaps
No requirement/component orphan was found in either direction. FR-001 through FR-007 and NFR-001 through NFR-002 are mapped in §12, and the listed components implement their mapped requirements. NFR-001 is now satisfied by the policy in §8 and the scan requirements in §10.

## 4. Agreed Design Decisions
| ID | Decision | Rationale | Decided by |
|---|---|---|---|
| D-001 | No human decisions were supplied for Round 1; the review therefore records no approved design exception to F-001. | The requirements do not specify whether secret-like heading values should be redacted or cause a safe failure, so that policy remains a human decision. | Human (none supplied) |
| D-002 | NFR-001 uses fail-closed rejection with fixed `Error: secret-like value detected` stderr, empty stdout, exit 1, and no README modification. | This policy prevents credentials, tokens, keys, passwords, and test canaries from reaching stdout, stderr, or README without relying on redaction. | Architecture rev 2 |

## 5. Required Changes to architecture.md
- None. F-001 is resolved by architecture.md rev 2.
