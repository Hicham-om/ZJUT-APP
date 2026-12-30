# Software Engineering Lab requirement review

The supplied report template allows a student-selected topic. ZJUT APP uses the campus activities, lost property and marketplace workflows in place of the sample course administration workflows. The template’s non-functional targets are compared below without treating classroom results as campus deployment evidence.

## Functional evidence

| Requirement | Evidence |
| --- | --- |
| Student sign-in and ownership | Unique case-insensitive student ID and stable owner key. Registration, sign-in and password changes in app.py and moderation.py. |
| Find a compatible game | campus.py selects candidates and native/matchmaking.rs checks schedule conflicts. Tests cover posting order, availability, the last spot and leaving. |
| Report lost and found items | Opposite reports on the same campus and category within seven days can trigger alerts. The author manages the report. |
| Sell items in CNY | Listing prices use integer fen. Messaging is tied to the listing and restricted to the participants. |
| Role-based access | Founder-only admin appointments, bans with reasons, private chat checks and server-side role validation. |
| Correct an ID | Support is accessible before sign-in. Staff review both identities manually. The test confirms that changing an ID releases the old ID, invalidates previous sessions and keeps the holder’s messages private. |
| Four interface languages and seasonal themes | English, Simplified Chinese, Arabic and Russian in ui/i18n.ts. The seasonal banner follows Hangzhou time or the manual setting. |

## Non-functional evidence

| Template target | Finding and scope |
| --- | --- |
| Mean response below 2 seconds | Local sample passed. Mean booking time was 4.78 ms, p95 was 5.20 ms and the mean for 20 overview reads was 8.55 ms. Rendering and external networking were excluded. |
| 1,000 bookings per minute | Local sample passed. The in-process client booked 1,000 non-overlapping games sequentially in 4.78 seconds. |
| Redundant failover within 30 seconds and average repair below an hour | Open. A small SQLite recovery drill completed in 0.127 seconds, including validation and a fresh sign-in. No redundant service or mean repair record exists. |
| Ready within 1 minute | One packaged Windows run passed. Launch, listing, preview chat and shutdown took 6.58 seconds together. |
| 4,000 simultaneous users | Open. A shared deployment and capacity tests are required. A two-client race verified consistency only. |
| Archive above one million transactions | Open. Agree on which records count, define retention periods, test backup restoration and verify an archival job before allowing automatic removal. The app leaves student records intact. |
| Firewall and role checks | Partial. Loopback binding, a private window token and role checks are in place. A managed campus firewall and identity provider require university involvement. |
| At most two outages per year | Open. Requires uptime monitoring over a year. |
| Scale under peak demand | Open. Measure peak concurrent access on a shared service with representative databases and images. |

## Reproduce the local checks

From the project folder after building, use PowerShell with a Python 3.11 virtual environment.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe lab_check.py
.\.venv\Scripts\python.exe recovery_check.py
Measure-Command { & '.\dist\ZJUT APP.exe' --smoke-test | Out-Null }
$LASTEXITCODE
```

All 16 tests passed in the recorded run. The last command should print zero. Timings vary by machine. These checks create temporary records and do not connect to university services.

## Report and presentation

The report follows the supplied Word template and includes an AI-use declaration below 100 words, roles, requirements, architecture, a flowchart, data dictionary, use cases, sequence, activity and class diagrams, prototype examples and conclusions. Complete the names, IDs, actual work and contribution shares before submission. Confirm the date on the cover. Keep the completed copy outside the repository.

The deck has 12 slides with speaker notes. Click once on slides 3, 4, 5, 7, 9 and 10 to reveal the result. Rehearse in PowerPoint Slide Show mode before presenting.
