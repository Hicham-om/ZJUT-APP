# ZJUT APP

A local student project for Zhejiang University of Technology. It has three sections and a shared inbox. English is the default. Use the language selector for Simplified Chinese, Arabic with right-to-left layout or Russian. Posts and messages stay in the language their authors used.

![Play Together](docs/play.png)

[Lost and Found](docs/lost.png) · [Marketplace](docs/market.png) · [中文](docs/chinese.png) · [العربية](docs/arabic.png) · [Русский](docs/russian.png)

## Software Engineering Lab

- [Animated PowerPoint with presenter notes](presentation/ZJUT-APP.pptx)
- [Speaking script, live demo and technical questions](presentation/Speaking-script.md)
- [Editable team report with student IDs left blank](presentation/ZJUT-APP-Report.docx)
- [Template requirements and verification results](docs/requirements.md)
- [Editable PlantUML source diagrams](docs/uml)

## Run on Windows

Download **ZJUT-APP.exe** from the [Windows release](https://github.com/Hicham-om/ZJUT-APP/releases/latest) or copy the single executable from a classmate. Double-click it on 64-bit Windows 10 or 11. The desktop window includes Python, Qt WebEngine, the interface, SQLite and photos. The first launch may take a few seconds to unpack. No terminal or separate browser is required. This classroom build is unsigned.

Every Windows user has their own database under `%LOCALAPPDATA%\ZJUT APP\instance`. Sending the EXE does not share accounts, messages or reports. Separate computers do not sync. For a two-student demo, use two app accounts in the same Windows profile.

### Founder and student support

The 1.1 Windows release recognizes the designated founder through **Sign in** on each fresh installation. Use the shield or **Profile → Admin dashboard**. The founder grants or removes admin access. Staff can ban and unban students with a reason. Each change is recorded locally. The founder and admins are protected from bans. Remove a moderator's role before banning the account.

The release includes a salted ID fingerprint, founder display name, default campus and scrypt password verifier. These can be extracted and guesses can be checked offline. Use dedicated classroom credentials. Changing the password under **Profile** affects only the current database. Replacing the portable verifier requires a new build. A conflicting older account with a different password cannot be silently taken over. This is a private demo. Anyone with local file access could change local roles or read SQLite data.

1. Use **Contact support** from Sign in, Register or Profile. Enter the disputed ID, a reply address and a short explanation. Requests stay on this Windows profile.
2. Staff open **ID requests** in the dashboard. Use the supplied contact outside the app to reach the requester. **Contact holder** opens a private chat with the current account. Verify both people independently, for example in person with university staff. Never ask for passwords or photos of ID documents.
3. After verification, enter the current holder's own correct, unused ID. Confirm the check and choose **Correct ID**. Existing posts and messages stay with that person. The old session expires. The requester can now register the released ID. **Close request** dismisses a case without changing an ID. Both actions clear its contact and description. Changes are logged with the old and new IDs.

**Theme** in Profile or Sign in follows Hangzhou time. Winter runs December through February, spring March through May, summer June through August and autumn September through November. Choose a season manually to preview it. Reduced motion disables snowfall.

## Build from source

Use 64-bit Python 3.11, stable Rust for MSVC, Visual Studio C++ build tools and PowerShell. The compiled frontend is included. Run `npm ci` and `npm run build` when changing React. The build compiles the Rust schedule checker into the EXE. Running the Python source without the DLL uses a Python fallback.

The repository excludes the private founder configuration. For your own classroom build, install requirements, then run `python configure_founder.py` from the project folder before building to prepare a local verifier. A build without a configuration has student access only.

```powershell
.\build-desktop.ps1
& '.\dist\ZJUT APP.exe' --smoke-test | Out-Null
$LASTEXITCODE
```

## Classroom demo

Choose **Sign in**, then **Register**. Use fictional student IDs such as 20260001 and 20260002 and unique app passwords of at least eight characters. Use the profile button to sign out and switch accounts. Student IDs currently accept 4 to 24 Latin letters or digits. The app does not verify enrollment, connect to university accounts or provide password recovery. Do not enter an official university password.

- **Play Together**. Use the first account to host football tomorrow at Pingfeng from 17:00 to 18:00 with nine players and ten total spots. On the second account select **Find a match**, football, Pingfeng and tomorrow from 16:00 to 19:00. Choose any level. Follow the notification, message the host and join. Both accounts can now open the team chat. Existing examples are fictional, so create your own game for this test.
- **Lost & Found**. Post a lost item and a found item from different accounts with the same category and campus within seven days. Both should receive a possible match. Use a campus pickup desk in the contact field. Other signed-in accounts can see it until the item is returned. Under **My posts**, edit, mark as returned, reopen or delete.
- **Marketplace**. List an item for 39.90 yuan. Use the other account to bookmark it and message the seller. Mark the listing sold from the seller account. Only CNY is supported. Enter zero for a free item. Arrange exchanges directly. There is no payment processing.

Open another student's lost, found or marketplace post and select **Send a message**. The author receives the conversation after you send the first message. Price suggestions are editable drafts. Public contact details are optional. Sample posts open a temporary chat preview with no recipient.

Signed-out visitors see only fictional examples. Photos come from [ZJUT Library and Pexels](docs/photos.md). No stock photo depicts a verified ZJUT listing. Check university photo permissions before public distribution.

## Design

- React and TypeScript source lives under `ui`. The bundled client in `static/zjut.js` uses local fonts, Lucide icons, photos and CSS. With Node.js installed, run `npm ci` and `npm run build` after changing the React source.
- The PySide6 window in `desktop.py` opens the built-in interface. A private loopback service runs inside the same process on an ephemeral port. Only the embedded view receives the launch token. The inbox, games and alerts refresh every four seconds while active. There are no background push notifications.
- `schema.sql` defines accounts, reports and bookmarks. `campus.sql` adds profiles, games, players, availability requests, invitations, listings, favorites, rooms, messages, read receipts and alerts. `app.py` and `campus.py` implement the API.
- Matchmaking checks campus, activity, level and whether the entire game fits the solo player's availability. Times use UTC+8. Both posting orders work. The host's initial count includes the host and any offline players. Each additional account takes one slot. Invitations do not reserve spots. SQLite serializes joins and checks capacity and conflicts inside a write transaction.
- Money is stored as integer fen. Uploaded JPEG, PNG and WebP photos are validated, resized and stored in SQLite. Keep requests under 8 MB and photos under 24 megapixels.
- Stop the app before backing up its entire `instance` folder. It includes `finds.sqlite3` and a private session signing key. Never include this folder in submissions.

## Tests and maintenance

Run the tests with temporary databases

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The executable's smoke test runs against a temporary database, opens a sample listing, and checks its message composer. Exit code 0 means the check passed. Developers can run `python desktop.py` from the build environment or use `python app.py` to debug the web interface with an independent database in the checkout. To permanently remove fictional reports, games and listings from that development database, run

```powershell
.\.venv\Scripts\python.exe -m flask --app app remove-samples
```

Before campus deployment, move authentication and moderation to a shared server, integrate approved university identity checks and plan for HTTPS, retention, abuse controls and backups.
