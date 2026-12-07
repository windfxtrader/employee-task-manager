# Employee Task Manager

## How to run it

Install Python 3.10 or later. From the repository root in Windows PowerShell, run:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

On macOS or Linux, use `python3 -m venv .venv`, then use `.venv/bin/python` for the other two commands. The app starts with an empty task list and creates its database automatically. No seed or credentials are required. Open [http://127.0.0.1:5000](http://127.0.0.1:5000) in a modern browser while the server is running.

### Verify a task survives a restart

Keep the server running and open a second PowerShell window:

```powershell
$task = @{title='Review user access'; description='Check fictional onboarding permissions'; due_date='2026-12-15'; status='Pending'} | ConvertTo-Json
Invoke-RestMethod http://127.0.0.1:5000/api/tasks -Method Post -ContentType 'application/json' -Body $task
```

Note the returned ID. Press Ctrl+C in the server window, rerun the same server command, and open [the task API](http://127.0.0.1:5000/api/tasks) in your browser. Check that the task still has the same ID and values.

## Stack

HTML, CSS, and JavaScript keep the interface light. Flask serves the HTTP API. SQLite stores records in `instance/tasks.sqlite3` so they survive a restart without requiring a separate database service.

## AI prompt

AI tool: ChatGPT/Codex.

Help me upgrade my Employee Task Manager for the EverPro assessment. Keep the interface simple and responsive on desktop and mobile. Use HTML, CSS, and JavaScript for the frontend, Python Flask for the API, and SQLite for storage.

Users must be able to create, edit, delete, and search tasks. Each task must have a title, description, due date, and one of three statuses: Pending, In Progress, or Completed. Search by title or description. Keep the total count based on all saved tasks, even while searching. The frontend must read and write tasks through the API, and tasks must still be there after the server restarts. Use fictional data only.

Build this in stages so I can review, test, and commit each stage. Start with the backend and a way for me to verify that a saved task survives a server restart. Then connect the frontend to the API and test the complete workflow. Explain what was tested and what I should verify myself.

Help me maintain a README with clean-machine setup instructions, the stack and why we chose it, assumptions, test results, and known issues. Save this exact prompt under “AI prompt.” Record any follow-up prompts that change the result and why I sent them. Keep credentials and local database files out of the public repository.

### Follow-up prompts

None so far. Add only prompts actually sent that changed the result, with the reason for each.

## Decisions and assumptions

- Fields are required. A new task defaults to Pending in the form. Dates are calendar dates, the title is limited to 120 characters, and descriptions to 2,000.
- Search matches literal, case-insensitive substrings in the title or description. Total counts every stored task. Tasks are ordered by due date, then by ID.
- This is a local, single-user assessment app. It listens on loopback and uses fictional data. The SQLite file stays outside Git.

## What you tested

Run `python -m unittest -v` using the virtual environment interpreter. The API integration test passed on Python 3.12. It starts a real Flask process, creates a fictional task, stops and restarts the server, and checks that the same record is returned. It also checks search, unfiltered total count, status updates, deletion, and invalid input.

Chromium checks passed at desktop and 375 px viewport widths. They covered create, edit through all three statuses, search by title and description, an empty search result with the overall total unchanged, canceling and confirming deletion, reloading after a server restart, and retrying after a server outage. Windows commands are provided above for you to verify locally before recording.

## Known issues

The app is intended for a small local demonstration. It has no accounts or access controls, and the task list is loaded without pagination. Separate browser tabs refresh independently.
