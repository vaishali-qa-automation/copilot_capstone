# Architecture - <STORY-ID>

## 1. Context and Goals
<what is built, drivers from requirements: FR-/NFR- IDs>

## 2. Architecture Overview
```mermaid
flowchart LR
  A[Source] --> B[Component] --> C[Output]
```

## 3. Components and Responsibilities
| Component | Responsibility | Inputs | Outputs | Implements |
|---|---|---|---|---|
| <name> | <one sentence> | | | FR-001 |

## 4. Technology Choices
| Concern | Choice | Alternatives considered | Rationale |
|---|---|---|---|

## 5. Data Flow
```mermaid
sequenceDiagram
  participant U as User
  participant S as System
  U->>S: request
  S-->>U: result
```

## 6. Data Model / Output Document Structure
<fields, types, required vs optional, 'Not Found' behaviour>

## 7. Error Handling Strategy
| Failure | Detection | Behaviour | Requirement |
|---|---|---|---|
| API failure/timeout/rate limit | | | |
| Missing file | | | |
| Empty repository | | | |
| Missing field | | writes `Not Found` | |

## 8. Security
<secrets handling, input validation, redaction, dependency policy>

## 9. NFR Mapping
| NFR | How the design satisfies it |
|---|---|

## 10. Testing Strategy
<unit / integration / content-quality approach; run command>

## 11. Risks and Open Issues
| ID | Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| R-001 | | | | |

## 12. Requirement Traceability
| Requirement | Component(s) |
|---|---|

## 13. Revision History
| Rev | Date | Change | Trigger (finding ID) |
|---|---|---|---|
