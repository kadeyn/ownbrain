# Roadmap

Status lives in `project.json`. This file says what each phase means.

## Phase 1: Working version
Folders of notes, an AI that answers only from the folder, works with Wi-Fi off.
Done when: you ask 5 real questions about one real folder offline and record which were right.

## Phase 2: Prove it's improving
- Ten test questions per folder in `_tests.txt`, scored by `test.bat`.
- Every "Not in my notes" goes to `logs/gaps.csv`.
- Source check: a second pass refuses answers the notes don't support.

## Phase 3: Use it every day (2 to 3 weeks)
No new features. Only fix what breaks. Goal: 4+ days a week (shown on the Overview page).
End-of-week check: Did I use it 4+ days? Did it save real time? What's one thing to cut?

## Phase 4: Only if Phase 3 proves it's useful. Pick one.
- Reminders using Windows Task Scheduler.
- Phone access over Tailscale.
- Sync between devices with Supabase.

## Later list
New ideas go here instead of into the current phase.
- Playbook folder every AI reads (already in v1).
- Read-only code view per folder.
- Offline reference library (public-domain or openly licensed only).
