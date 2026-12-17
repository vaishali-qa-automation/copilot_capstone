---
description: Test authoring rules
applyTo: "tests/**/*.py"
---
- pytest only. File `test_<module>.py`; test names state behaviour: `test_returns_not_found_when_readme_missing`.
- Cover the happy path AND: 'Not Found' / missing-field cases, empty repo, API failure/timeout, invalid input, secrets never present in output.
- Mark integration tests with `@pytest.mark.integration`; unit tests must not touch the network (use fixtures/mocks).
- Link tests to requirements in the docstring or a marker: `@pytest.mark.req("FR-003")`.
- Arrange-Act-Assert, one behaviour per test, no logic in tests, deterministic data only.
