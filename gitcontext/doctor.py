from __future__ import annotations

import json
import shutil
import sqlite3
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable


PINNED_REPOSITORY = "psf/requests"
PINNED_COMMIT = "3c7baaa05ab4aa49cc819ce3a819d260de19c157"


@dataclass(frozen=True)
class Check:
    name: str
    status: str
    detail: str
    required: bool = True


def _command_check(name: str, command: str) -> Check:
    path = shutil.which(command)
    return Check(name, "pass" if path else "fail",
                 path or f"{command} is not available on PATH")


def _run(command: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", check=False)


def diagnose(root: Path, run: Callable[[list[str]], subprocess.CompletedProcess[str]] = _run
             ) -> dict:
    data = root / "data"
    repository = data / "requests"
    checks = [
        Check("python", "pass" if sys.version_info >= (3, 12) else "fail",
              f"Python {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"),
        _command_check("git", "git"),
        _command_check("github_cli", "gh"),
    ]

    if checks[2].status == "pass":
        auth = run(["gh", "auth", "status", "-h", "github.com"])
        detail = "GitHub CLI is authenticated" if auth.returncode == 0 else (
            auth.stderr.strip().splitlines()[-1] if auth.stderr.strip()
            else "GitHub CLI authentication failed")
        checks.append(Check("github_auth", "pass" if auth.returncode == 0 else "fail", detail))
    else:
        checks.append(Check("github_auth", "fail", "Install GitHub CLI before fetching PR evidence"))

    if repository.joinpath(".git").exists() and checks[1].status == "pass":
        revision = run(["git", "-C", str(repository), "rev-parse", "HEAD"])
        head = revision.stdout.strip() if revision.returncode == 0 else ""
        status = "pass" if head == PINNED_COMMIT else "fail"
        detail = (f"{PINNED_REPOSITORY} is pinned at {head}" if head
                  else "Could not read the demo repository revision")
        if head and head != PINNED_COMMIT:
            detail += f"; expected {PINNED_COMMIT}"
        checks.append(Check("pinned_repository", status, detail))
    else:
        checks.append(Check("pinned_repository", "fail",
                            f"Clone {PINNED_REPOSITORY} into {repository}"))

    prs = data / "prs.json"
    try:
        records = json.loads(prs.read_text(encoding="utf-8"))
        valid_prs = isinstance(records, list) and bool(records)
        detail = f"{len(records)} cached merged PRs" if valid_prs else "PR cache is empty"
    except (OSError, json.JSONDecodeError):
        valid_prs = False
        detail = "Run `python -m gitcontext.cli fetch-prs --limit 25`"
    checks.append(Check("pr_evidence", "pass" if valid_prs else "fail", detail))

    database = data / "index" / "metadata.sqlite"
    index_status = "fail"
    index_detail = "Run `python -m gitcontext.cli index`"
    try:
        with sqlite3.connect(f"file:{database.as_posix()}?mode=ro", uri=True) as connection:
            state = dict(connection.execute("SELECT key, value FROM state"))
        count = int(state.get("count", "0"))
        if (state.get("repo") == PINNED_REPOSITORY
                and state.get("commit") == PINNED_COMMIT and count > 0):
            index_status = "pass"
            index_detail = f"{count} chunks indexed at the pinned revision"
        else:
            index_detail = "Index exists but does not match the pinned demo corpus"
    except (OSError, sqlite3.Error, ValueError):
        pass
    checks.append(Check("evidence_index", index_status, index_detail))

    required_ready = all(check.status == "pass" for check in checks if check.required)
    return {
        "ready": required_ready,
        "repository": PINNED_REPOSITORY,
        "commit": PINNED_COMMIT,
        "checks": [asdict(check) for check in checks],
    }


def render(report: dict) -> str:
    lines = ["GitContext setup doctor"]
    for check in report["checks"]:
        marker = "PASS" if check["status"] == "pass" else "FAIL"
        lines.append(f"[{marker}] {check['name']}: {check['detail']}")
    lines.append("Ready for retrieval-only questions." if report["ready"] else
                 "Setup is incomplete; fix the failed checks above.")
    return "\n".join(lines)
