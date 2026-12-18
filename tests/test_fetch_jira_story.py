import io
import sys

from scripts import fetch_jira_story


def test_jira_request_includes_descriptive_user_agent(monkeypatch, tmp_path):
    captured = {}

    def fake_urlopen(request, *, context, timeout):
        captured["request"] = request
        return io.StringIO('{"fields": {"summary": "Test issue"}}')

    monkeypatch.setenv("JIRA_URL", "https://jira.example")
    monkeypatch.setenv("JIRA_PAT", "test-token")
    monkeypatch.setattr(sys, "argv", ["fetch_jira_story.py", "PROJ-1"])
    monkeypatch.setattr(fetch_jira_story.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.chdir(tmp_path)

    fetch_jira_story.main()

    assert captured["request"].get_header("User-agent") == (
        "copilot-capstone-fetch-jira-story/1.0"
    )
