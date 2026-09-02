# Setup — read this before you run anything

You do not need to understand the project to follow this page. It takes about
twenty minutes, most of which is waiting for downloads.

If any step prints something you do not recognise, **stop and paste the whole
output into the group chat**. Do not guess. A wrong setup that half-works is
worse than a broken one, because it produces numbers that look real.

---

## 0. What you need first

| Thing | How to check | If missing |
|---|---|---|
| Python **3.11 or 3.12** | `python3 --version` | macOS: `brew install python@3.12`. Windows: python.org installer, **tick "Add Python to PATH"** on the first screen. |
| Git | `git --version` | macOS: `xcode-select --install`. Windows: git-scm.com. |
| ~2 GB free disk | — | The dataset is 206 MB, the packages about 1.5 GB. |

**Python 3.13 or newer will not work.** Our versions are pinned to releases
that have no installers for 3.13. Install 3.12 alongside whatever you have —
they coexist fine.

**Windows: the "Add Python to PATH" problem.** If `python --version` says
"not recognized" after installing, you missed that checkbox. Re-run the
installer, choose Modify, and tick it. Then close and reopen the terminal —
a terminal opened before the change keeps the old settings.

---

## 1. Get the repository

```bash
git clone https://github.com/pranikaK17/Sigil.git
cd Sigil
```

The repository is private. If the clone asks for a password and rejects your
GitHub password, you need a personal access token or SSH key — ask the lead.

---

## 2. Install everything

**macOS / Linux**

```bash
bash scripts/setup.sh
```

**Windows (PowerShell)**

```powershell
py -3.12 -m venv venv
venv\Scripts\python -m pip install --upgrade pip
venv\Scripts\python -m pip install -r ml\requirements.txt -r backend\requirements.txt
venv\Scripts\python scripts\check_env.py
```

This creates a folder called `venv/` holding a private copy of Python with our
exact package versions. It is gitignored — it is yours, not the team's. Running
setup twice is harmless.

The last line should be:

```
OK: environment ready.
```

If instead you see `MISS` next to a package, re-run the install command. If it
still fails, paste the error in the chat — do not install a different version
to make the error go away. The pinned versions are pinned for a reason.

---

## 3. The `venv/bin/python` prefix

Every command in this project starts with the path to *our* Python, not your
system one:

| Your machine | Prefix |
|---|---|
| macOS / Linux | `venv/bin/python` |
| Windows | `venv\Scripts\python` |

So where these docs say `python ml/src/make_folds.py`, you actually type:

```bash
venv/bin/python ml/src/make_folds.py       # macOS / Linux
venv\Scripts\python ml\src\make_folds.py   # Windows
```

Using plain `python` will usually fail with `ModuleNotFoundError` — that error
almost always means you forgot the prefix.

---

## 4. Get the data

```bash
venv/bin/python ml/src/fetch_data.py
```

Downloads 72 MB, unpacks to `data/raw/data.csv` (206 MB) and
`data/raw/labels.csv`. Takes a minute or two on decent WiFi.

The CSVs are **gitignored on purpose** — 206 MB does not belong in a git
repository. Every person runs this once on their own machine. A fresh clone
cannot run the pipeline until you do.

Check it worked:

```bash
venv/bin/python ml/src/ingest.py
```

Expected output:

```
dataset uci_401: 801 patients, 20531 features
class counts:
  BRCA    300
  KIRC    146
  LUAD    141
  PRAD    136
  COAD     78
binary task BRCA_vs_rest: 300 positive (BRCA), 501 negative
missing cells: 0   constant columns: 267
```

**If your numbers differ from these, stop and say so.** A different row count
means a different download, and every result afterwards would be incomparable
to everyone else's.

---

## 5. Confirm the shared files

Two files were produced on Day 1 and are committed to the repository. You do
not regenerate them — you read them.

```bash
venv/bin/python ml/src/seal.py --verify
venv/bin/python -m pytest ml/tests -q
```

Expected:

```
seal intact: 8735533aa890057016c617d32da280c444cf6952b50562978570892740e1c2b4
sealed on 2026-09-02
```

```
10 passed
```

If the seal check says **SEAL BROKEN**, something in `commitment/` was edited.
That is serious — tell the lead immediately and do not re-seal it yourself.

---

## 6. How to run any task in this project

Every script follows the same three rules, so once you can run one you can run
all of them:

1. **Zero arguments.** `venv/bin/python ml/src/<name>.py`. Nothing else to type.
2. **It prints what it did**, and the last line starts with `OK:`. No `OK:` line
   means it did not finish, even if there is no visible error.
3. **It writes into `artifacts/`.** That folder is how the six of us exchange
   work. Nobody imports anybody else's code.

If a script stops with `ERROR: missing input:` it tells you which command to
run first. Run that, then come back.

### Running order

```
fetch_data.py  ->  ingest.py  ->  make_folds.py  ->  clean.py  ->  screen.py  ->  (Day 3 onwards)
```

`make_folds.py` is already done and its output is committed. You will not
normally re-run it — see the warning below.

---

## 7. Three rules that outrank everything

**Never make your own train/test split.** Not with `train_test_split`, not by
slicing an array. The one split lives in `artifacts/folds/fold_manifest.json`.
Every script reads it. `ml/tests/test_no_leakage.py` fails the build if any
script tries otherwise. This is the single most common way student projects
accidentally cheat, and it is the first thing a judge checks.

**Never edit `commitment/`.** Its hash is published. Changing one character
changes the hash and destroys the argument that we chose our metrics before we
saw our results.

**Never re-run `make_folds.py`** without telling the lead. It would rewrite the
split everyone else has already computed against, and every saved artifact in
the repository would silently become inconsistent.

---

## 8. Git, the short version

```bash
git pull                    # ALWAYS before you start and before you push
git add artifacts/results/whatever.json
git commit -m "bandwidth sweep done, best c=0.2"
git push
```

- Commit the *output files* your task produced, plus anything you edited.
- Never commit `venv/`, `data/raw/*.csv`, or `.npz` / `.png` files — the
  `.gitignore` already blocks these; do not force them in.
- Never use `--force`.
- Say in the chat before editing a shared file that is not part of your task.

---

## 9. When something breaks

| What you see | What it means | Fix |
|---|---|---|
| `ModuleNotFoundError: No module named 'numpy'` | You used system Python | Add the `venv/bin/python` prefix |
| `python: command not found` (Windows) | PATH checkbox missed | Re-run installer, Modify, tick "Add Python to PATH", reopen terminal |
| `ERROR: missing input: data/raw/data.csv` | Data not downloaded | `venv/bin/python ml/src/fetch_data.py` |
| `ERROR: missing input: artifacts/folds/...` | You skipped `git pull` | `git pull` |
| `AttributeError: ... NumpyMimic` | Wrong `autoray` version | Re-run the install; the pin is in `ml/requirements.txt` |
| `No module named 'pkg_resources'` | Missing `setuptools` | Same — re-run the install command |
| Script prints nothing and exits | Almost always a wrong working directory | `cd` into the repo root and try again |
| A number differs from a teammate's | Possibly a different dataset or split | Stop. Post both numbers in the chat. |

Add anything new you hit, with its fix, to the table in
[documentation.md](documentation.md). The next person saves an hour.

---

## 10. Where to read next

| You are about to… | Read |
|---|---|
| Run an ML stage | [docs/PIPELINE.md](docs/PIPELINE.md) |
| Write or read an artifact file | [docs/CONTRACTS.md](docs/CONTRACTS.md) |
| Write any code | [docs/CONVENTIONS.md](docs/CONVENTIONS.md) |
| Report a metric | [docs/EVALUATION.md](docs/EVALUATION.md) |
| Say anything to a judge or a user | [docs/LIMITATIONS.md](docs/LIMITATIONS.md) |
| Look up a word | [docs/GLOSSARY.md](docs/GLOSSARY.md) |
| Find out what you are doing today | [Core-build-plain.md](Core-build-plain.md) |
