# Ownbrain (laptop version)

A private notebook that runs on your own laptop. Each folder in `notes/` holds plain .md or .txt notes. Each folder's AI answers only from that folder and the `Playbook` folder, names the note it used, or says "Not in my notes." It works with Wi-Fi off. Nothing leaves your computer.

## Set up (one time, about 20 minutes)
1. Install **Python 3.11+** from python.org. Tick "Add python.exe to PATH".
2. Install **Ollama** from ollama.com/download/windows.
3. Double-click **setup.bat**. It installs one package and downloads the AI model (about 2 GB).

## Use it
- Double-click **start.bat**. Your browser opens Ownbrain at http://127.0.0.1:5050. Only this computer can reach it.
- Make a folder for a subject, add notes, and ask questions in the Ask tab.
- Run **test.bat** (or the Tests tab) after every change. The score should stay the same or go up.

## Files
- `notes/<folder>/*.md` are your notes. Edit them in Notepad. On first run, `sample-notes/` is copied here to get you started.
- `notes/<folder>/_tests.txt` has test questions, one per line: `question | expected answer`.
- `logs/gaps.csv` lists every question your notes couldn't answer.
- `logs/usage.csv` records each question, so you can see how many days you used it.
- `logs/scores.csv` has every test score.

## If something goes wrong
- "Ollama is not running": open the Ollama app from the Start menu.
- Too slow on the 4 GB graphics card: run `ollama pull llama3.2:1b`, then set `OWNBRAIN_MODEL=llama3.2:1b` before starting, or change `MODEL` at the top of ownbrain.py.
- Small models make mistakes. Check anything important against the note it names.

## Test with Wi-Fi off
Turn off Wi-Fi, run start.bat, and ask a question. If it answers, Phase 1 is done.
