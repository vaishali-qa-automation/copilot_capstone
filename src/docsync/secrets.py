"""Central fail-closed secret detection for docsync."""

import re


class SecretDetectedError(Exception):
    """Raised when text contains a secret-like value."""


_ASSIGNMENT_PATTERN = re.compile(
    r"\b(?:"
    r"password|passwd|pwd|secret|client[_-]secret|"
    r"aws[_-]secret[_-]access[_-]key|token|credential|key|"
    r"api[_-]?key|access[_-]?key|private[_-]?key"
    r")\b\s*(?:=|:)\s*[^\s,;]+",
    re.IGNORECASE,
)

_PROVIDER_TOKEN_PATTERN = re.compile(
    r"\b(?:"
    r"gh[pousr]_[A-Za-z0-9]{36,}|"
    r"AKIA[0-9A-Z]{16}|"
    r"sk_(?:live|test)_[A-Za-z0-9]{16,}"
    r")\b",
)

_TEST_CANARY_PATTERN = re.compile(
    r"\btest[-_](?:token|secret|password|api[-_]?key|credential|canary)\b",
    re.IGNORECASE,
)


def ensure_safe_text(text: str) -> None:
    """Raise a fixed typed error if text contains a secret-like value."""
    if (
        _ASSIGNMENT_PATTERN.search(text)
        or _PROVIDER_TOKEN_PATTERN.search(text)
        or _TEST_CANARY_PATTERN.search(text)
    ):
        raise SecretDetectedError("secret-like value detected") from None
