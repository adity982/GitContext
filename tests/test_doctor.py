import json
import sqlite3
import subprocess
from pathlib import Path

from gitcontext.doctor import PINNED_COMMIT, diagnose, render


def _completed(command, returncode=0, stdout="", stderr=""):
    return subprocess.CompletedProcess(command, returncode, stdout, stderr)


def test_doctor_reports_a_ready_pinned_corpus(tmp_path, monkeypatch):
    monkeypatch.setattr("gitcontext.doctor.shutil.which", lambda command: f"/bin/{command}")
    repository = tmp_path / "data" / "requests" / ".git"
    repository.mkdir(parents=True)
    (tmp_path / "data" / "prs.json").write_text(
        json.dumps([{"number": 1}]), encoding="utf-8")
    database = tmp_path / "data" / "index" / "metadata.sqlite"
    database.parent.mkdir(parents=True)
    with sqlite3.connect(database) as connection:
        connection.execute("CREATE TABLE state (key TEXT PRIMARY KEY, value TEXT)")
        connection.executemany("INSERT INTO state VALUES (?, ?)", [
            ("repo", "psf/requests"), ("commit", PINNED_COMMIT), ("count", "908")])

    def run(command):
        if command[:3] == ["gh", "auth", "status"]:
            return _completed(command)
        return _completed(command, stdout=f"{PINNED_COMMIT}\n")

    report = diagnose(tmp_path, run)
    assert report["ready"] is True
    assert all(check["status"] == "pass" for check in report["checks"])
    assert "Ready for retrieval-only questions." in render(report)


def test_doctor_explains_missing_setup_without_creating_data(tmp_path, monkeypatch):
    monkeypatch.setattr("gitcontext.doctor.shutil.which", lambda command: None)
    report = diagnose(tmp_path)
    failures = {check["name"]: check["detail"] for check in report["checks"]
                if check["status"] == "fail"}
    assert report["ready"] is False
    assert "github_cli" in failures
    assert "pinned_repository" in failures
    assert "fetch-prs" in failures["pr_evidence"]
    assert "gitcontext.cli index" in failures["evidence_index"]
    assert not (tmp_path / "data").exists()
