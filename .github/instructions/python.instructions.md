---
description: Python coding standards
applyTo: "**/*.py"
---
- Python 3.11+, type hints on all public functions, small single-purpose functions with self-explanatory names.
- Handle failures explicitly: API errors/timeouts/rate limits, missing files, empty repositories, missing fields. No bare `except:`; catch specific exceptions and return/raise domain errors with clear messages.
- Validate all external input (paths, repo names, URLs, CLI args) before use.
- Secrets come from environment variables only; redact anything token-like before logging or writing output.
- Missing data in generated output is the literal string `Not Found` - never an empty string, `None` or a guess.
- Use `logging`, not `print`, in library code. No duplicated logic - extract shared helpers (DRY).
