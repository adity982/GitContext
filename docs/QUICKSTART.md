# Retrieval-only quickstart

This path gets GitContext from a clean checkout to its safe default: ranked
evidence with immutable GitHub links. It does not download or start the
optional Qwen generation model. The embedding model still downloads on the
first indexing run.

## Before you start

Install Python 3.12, Git, and the GitHub CLI. Authenticate the CLI so GitContext
can cache public merged-PR discussions:

```text
gh auth status -h github.com
```

If that reports no active account, run `gh auth login -h github.com` yourself.
GitContext never asks for or stores your token.

## Windows PowerShell

Run these commands from the GitContext checkout:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
git clone https://github.com/psf/requests.git data/requests
git -C data/requests checkout 3c7baaa05ab4aa49cc819ce3a819d260de19c157
.\.venv\Scripts\python.exe -m gitcontext.cli fetch-prs --limit 25
.\.venv\Scripts\python.exe -m gitcontext.cli index
.\.venv\Scripts\python.exe -m gitcontext.cli doctor
.\.venv\Scripts\python.exe -m gitcontext.cli ask "Where does Requests strip redirect authorization?"
```

## Linux

Run these commands from the GitContext checkout:

```bash
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
git clone https://github.com/psf/requests.git data/requests
git -C data/requests checkout 3c7baaa05ab4aa49cc819ce3a819d260de19c157
python -m gitcontext.cli fetch-prs --limit 25
python -m gitcontext.cli index
python -m gitcontext.cli doctor
python -m gitcontext.cli ask "Where does Requests strip redirect authorization?"
```

The final command should return the strongest matching symbols, source
excerpts, and immutable links at the pinned Requests revision. It should also
say that no model explanation was requested.

## Open the browser demo

Start the local server:

```text
python -m uvicorn gitcontext.web:app --host 127.0.0.1 --port 8000
```

On Windows without an activated environment, replace `python` with
`.\.venv\Scripts\python.exe`. Then open <http://127.0.0.1:8000/>. Leave the
experimental generation checkbox off to stay on the retrieval-only path.

## If readiness is incomplete

`doctor` is read-only. It reports the failed prerequisite and exits nonzero;
it does not mutate the checkout or repair the setup. Use the recovery table in
the [main README](../README.md#linux-retrieval-only-setup), run only the named
recovery step, then run `doctor` again.
