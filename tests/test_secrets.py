import pytest

from docsync.secrets import SecretDetectedError, ensure_safe_text


@pytest.mark.req("NFR-001")
def test_detector_rejects_credential_shapes_and_canaries() -> None:
    """Credential shapes and test canaries raise a fixed typed failure."""
    rejected_values = [
        "password=hunter2",
        "token: ghp_0123456789abcdefghijklmnopqrstuvwxyz",
        "api_key=AKIAIOSFODNN7EXAMPLE",
        "credential = example-credential",
        "key=example-key",
        "client_secret=example-client-secret",
        "aws_secret_access_key=example-aws-secret",
        "test-token",
        "test-secret",
        "test-password",
        "test-api-key",
        "test-canary",
    ]

    for value in rejected_values:
        with pytest.raises(SecretDetectedError) as error:
            ensure_safe_text(value)

        assert str(error.value) == "secret-like value detected"
        assert value not in str(error.value)


@pytest.mark.req("NFR-001")
def test_detector_accepts_safe_text() -> None:
    """Ordinary documentation text remains accepted."""
    assert ensure_safe_text("Guide for setting up a local development environment") is None
