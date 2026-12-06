# /today - Your routine and what is due today

Tell the user exactly what to do today. Read `docs/DAILY_ROUTINE.md`, `docs/CURRENT_STATE.md`, `job_search_tracker.csv` and `job_search_outreach.csv`, then reply with:
1. Today's date and the 7-day freshness cutoff.
2. A short snapshot: roles applied (count and last 3), roles built but not applied (oldest first), contacts emailed.
3. **Due today:** outreach rows with status `queued` or `active` and `due_date` on or before today (name, company, step, channel, what to send), and any unsent emails from yesterday.
4. The numbered daily steps from `DAILY_ROUTINE.md` with today's specifics filled in (which command to run first, which applications to start with, which export folder to use).
5. If today is Sunday, the weekly steps. Always list any unchecked one-time items.
6. One line: "Tell me what you finish and I'll update everything."
Keep it short and plain. Do not run `/hunt` or `/outreach` yourself; tell the user which to run unless they ask.
