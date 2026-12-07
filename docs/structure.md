# How files are organized

The files are the source of truth. If it isn't written in a file here, it isn't decided.

## Repo layout
```
project.json          status, parts, phases, services, where metrics live
docs/decisions.md     every decision, dated, one row each
docs/roadmap.md       what each phase means and the "later" list
docs/structure.md     this file
laptop/               offline Windows app
  ownbrain.py         the whole app (ask, test, check, web page)
  page.html           the web page it serves
  setup.bat start.bat test.bat
  sample-notes/       starter notes, copied to notes/ on first run
  notes/              YOUR notes (ignored by git, never uploaded)
  logs/               usage, gaps, scores as CSV (ignored by git)
web/index.html        online passcode version
```

## Note rules (these make a small model accurate)
1. One folder per subject. Folder names are plain words: `Truck costs`, not `misc2`.
2. The file name is the note's title. The AI cites it, so make it say what's inside.
3. Short, plain facts, one per line. Long notes get cut off at about 12,000 characters per folder.
4. `_tests.txt` in each folder: one test per line, `question | expected answer`. Files starting with `_` are never read as notes.
5. `Playbook/` holds rules every folder's AI follows.
6. When a fact changes, edit the note. Don't keep two versions.

## Logs (CSV, open in Excel)
- `usage.csv`: when, folder, question, answered (yes/no)
- `gaps.csv`: when, folder, question
- `scores.csv`: when, folder, score, total, model
