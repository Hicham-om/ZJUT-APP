# ZJUT APP

A local student project for Zhejiang University of Technology. It includes Play Together, Lost & Found, Marketplace, Social, and a shared inbox. English is the default. Use the language selector for Simplified Chinese, Arabic with right-to-left layout or Russian. Posts and messages stay in the language their authors used.

![Play Together](docs/play.png)

[Lost and Found](docs/lost.png) · [Marketplace](docs/market.png) · [中文](docs/chinese.png) · [العربية](docs/arabic.png) · [Русский](docs/russian.png)

[Compare the three color palettes](docs/palettes.html). The desktop build uses Campus Press, with distinct colors for each section and the original Pingfeng Library photo.

## Software Engineering Lab

- [Animated PowerPoint with presenter notes](presentation/ZJUT-APP.pptx)
- [Speaking script, live demo and technical questions](presentation/Speaking-script.md)
- [Editable team report with student IDs left blank](presentation/ZJUT-APP-Report.docx)
- [Template requirements and verification results](docs/requirements.md)
- [Editable PlantUML source diagrams](docs/uml)

## Run on Windows

Download **ZJUT-APP.exe** from the [Windows release](https://github.com/Hicham-om/ZJUT-APP/releases/latest) or copy the single executable from a classmate. Double-click it on 64-bit Windows 10 or 11. The desktop window includes Python, Qt WebEngine, the interface, SQLite and photos. The first launch may take a few seconds to unpack. No terminal or separate browser is required. This classroom build is unsigned.

Use the expand icon in the header or press **F11** to switch display modes. The app adjusts its layout as you resize the window.

Every Windows user has their own database under `%LOCALAPPDATA%\ZJUT APP\instance`. Sending the EXE does not share accounts, messages or reports. Separate computers do not sync. For a two-student demo, use two app accounts in the same Windows profile.

### Founder and student support

On a fresh installation, choose **Sign in → Register** to create a student account. Existing accounts and roles on this Windows profile continue to work. The public build includes a fictional Founder account for the separate **Classroom demo**.

Founders and admins can open **Admin dashboard** from the top navigation or their profile. **Accounts** searches by display name or student ID across the database and shows 20 accounts per page. The founder manages admin access. Staff can ban and unban students with a reason. **ID requests** and **Recent changes** are on their own tabs. Support requests only reach staff using that same database. Anyone with sufficient local file access could change local roles or read SQLite data.

1. Use **Contact support** from Sign in, Register or Profile. Enter the disputed ID, a reply address and a short explanation. Requests stay on this Windows profile.
2. Staff open **ID requests** in the dashboard. Use the supplied contact outside the app to reach the requester. **Contact holder** opens a private chat with the current account. Verify both people independently, for example in person with university staff. Never ask for passwords or photos of ID documents.
3. After verification, enter the current holder's own correct, unused ID. Confirm the check and choose **Correct ID**. Existing posts and messages stay with that person. The old session expires. The requester can now register the released ID. **Close request** dismisses a case without changing an ID. Both actions clear its contact and description. Changes are logged with the old and new IDs.

**Theme** in Profile or Sign in follows Hangzhou time. Winter runs December through February, spring March through May, summer June through August and autumn September through November. Choose a season manually to preview it. Reduced motion disables snowfall.

Five failed password attempts for a student ID within five minutes pause password checks for 60 seconds. The timeout survives an app restart. A successful password check clears previous misses, and retrying during a timeout leaves the original end time in place.

After registration, students can submit an image of their university student card or booklet. Existing accounts can use **Profile → Verify student ID**. Founders and admins inspect requests in **Admin dashboard → Student verification**. Approval adds a badge beside the student’s name. The image is removed from the review table after approval, rejection, or withdrawal. A corrected student ID needs a fresh verification. The app uses local storage, so use fictional IDs for classroom demos and keep any real verification database and backups private.

An account can create up to five listings, reports, hosted games, matchmaking requests, and social posts combined in any ten-minute window. Edits and messages do not count toward this posting limit. A ban hides the account’s posts, listings, hosted games, reviews, and chat messages from other students. Unbanning restores hidden content.

Founders and admins can open **Moderate post** on a game, report, listing, or social post. Choose removal, a publishing pause, or both. Use **Admin dashboard → Accounts** to set or lift a publishing pause by account. Staff choose a duration and record a reason. Students on a publishing pause can still sign in, find and join games, and send private messages.

## Study Mode and reports

Use **Study Mode** beside the logo to open the academic workspace. The existing Founder account and the Classroom demo founder are verified automatically and receive a Software Engineering bachelor's timetable. For another student, use the photo review queue or **Admin dashboard → Accounts → Verify account** after checking the student's identity. Use **Campus Mode** to return.

Each verified account gets four sample courses, a weekly schedule and a homework tracker. Open a class to read a worked example, save its PowerPoint, take a practice test or draft and submit a text answer. Final submissions are read-only. The example lessons are in English. Study Help supports questions and replies filtered by subject area, major and degree. The schedule, course tiles and homework tracker use offline photos. Six labeled Study Help threads include example answers across majors and degree levels. Academic data and submissions stay in the active SQLite database. The university has no live connection to this prototype.

On another student's game, Lost & Found report, listing, Social post or Study Help message, choose **Report post**. Select a category and optionally add details. The founder and admins receive an in-app notification. Open it or **Admin dashboard → Reported posts** to review the content. Dismiss the report or use **Moderate post** to remove the content, pause publishing or both. Built-in preview items have no student author.

## Build from source

Use 64-bit Python 3.11, stable Rust for MSVC, Visual Studio C++ build tools and PowerShell. The compiled frontend is included. Run `npm ci` and `npm run build` when changing React. The build compiles the Rust schedule checker into the EXE. Running the Python source without the DLL uses a Python fallback.

The default build excludes founder configuration even if a private configuration file exists. For a private classroom demo with a founder, run `python configure_founder.py` from the project folder after installing dependencies, then run `.\build-desktop.ps1 -IncludeFounder`. Keep that EXE and `.dev/founder.json` private. They contain an offline password verifier and an ID fingerprint. Use dedicated demo credentials.

```powershell
.\build-desktop.ps1
& '.\dist\ZJUT APP.exe' --smoke-test | Out-Null
$LASTEXITCODE
```

## Classroom demo

Choose **Switch to Classroom demo** from the **⋯** menu in the header. It opens its own SQLite database at `%LOCALAPPDATA%\ZJUT APP\Classroom demo\instance`. The EXE remembers the last mode when it reopens. To see the same game and team chat, sign in as both Demo Founder and the student in Classroom demo. Use **Switch to regular app** to return to your regular accounts.

Open **⋯ → Demo sign-in details** for the fictional credentials. Each demo account uses `ZjutDemo-704!`.

| Account | Student ID | Starting role |
| --- | --- | --- |
| Demo Founder | `D31282400000` | Founder |
| Lin Wei | `D31282400001` | Student |
| Maya Chen | `D31282400002` | Student |
| Sami Noor | `D31282400003` | Student |

Sign in as Demo Founder and open **Profile → Admin dashboard**. Try **Make admin** and **Remove admin** on Lin Wei, and **Ban** and **Unban** on Maya Chen. Under **ID requests**, Sami Noor has a fictional request you can use to demonstrate **Correct ID**. Use `D31282400004` as the corrected ID. Try the change after any student sign-in demonstrations using the original ID.

Use the profile button to sign out and switch accounts. You can also register fictional students with IDs of 4 to 24 Latin letters or digits and passwords of at least eight characters. The app does not verify enrollment, connect to university accounts or provide password recovery. Do not enter an official university password.

- **Play Together**. Use the first account to host football tomorrow at Pingfeng from 17:00 to 18:00 with nine players and ten total spots. On the second account select **Find a match**, football, Pingfeng and tomorrow from 16:00 to 19:00. Choose any level. Follow the notification, message the host and join. Both accounts can now open the team chat. Existing examples are fictional, so create your own game for this test.
- **Lost & Found**. Post a lost item and a found item from different accounts with the same category and campus within seven days. Both should receive a possible match. Use a campus pickup desk in the contact field. Other signed-in accounts can see it until the item is returned. Under **My posts**, edit, mark as returned, reopen or delete.
- **Marketplace**. List an item for 39.90 yuan. Use the other account to bookmark it and message the seller. Mark the listing sold from the seller account. Only CNY is supported. Enter zero for a free item. Arrange exchanges directly. There is no payment processing.

Open another student's lost, found or marketplace post and select **Send a message**. The author receives the conversation after you send the first message. Price suggestions are editable drafts. Public contact details are optional. Sample posts open a temporary chat preview with no recipient.

Use **Host reviews** on a game to see the host’s rating. After the game ends, players who joined can select **Rate host**. Use **Seller reviews** on a listing or **Rate seller** in its chat after the seller marks it sold. The seller and reviewer must both have sent a message in the listing’s conversation. Each student can leave or update one rating and optional comment per game or listing. Reviews show the author’s display name to signed-in students.

In both modes, the Social feed includes four labeled photo posts. The fictional authors of the new discussions and photo posts have no sign-in or direct messaging. Their posts support replies and staff moderation.

The Classroom demo has labeled five-star and one-star examples for Lin Wei and Maya Chen. Sign in as either student and open **My games** to explore the completed game examples, or open a listing starting with **Demo** in Marketplace to see seller reviews.

New listings, Lost & Found reports and messages carry a unique request ID. If the original submission was saved and its response was lost, retrying the same draft refreshes the saved content. SQLite stores each request ID once per account.

## Social

Sign in and open **Social** to choose a username. From the campus feed, students can publish text or photos, like posts, and leave comments. Use **Search by username** to open a student’s profile, follow them, or start a private conversation. **Following** shows posts from the students you follow and your own posts. Your own profile shows your student ID. Sharing it with other signed-in Social accounts is optional.

In the Classroom demo, Lin Wei, Maya Chen, and Sami Noor already have Social profiles and labeled sample posts. Their usernames are `@linwei`, `@mayachen`, and `@saminoor`.

Signed-out visitors see only fictional examples. Photos come from [ZJUT Library and Pexels](docs/photos.md). No stock photo depicts a verified ZJUT listing. Check university photo permissions before public distribution.

## Design

- React and TypeScript source lives under `ui`. The bundled client in `static/zjut.js` uses local fonts, Lucide icons, photos and CSS. With Node.js installed, run `npm ci` and `npm run build` after changing the React source.
- The PySide6 window in `desktop.py` opens the built-in interface. A private loopback service runs inside the same process on an ephemeral port. Only the embedded view receives the launch token. The inbox, games and alerts refresh every four seconds while active. There are no background push notifications.
- `schema.sql` defines accounts, reports and bookmarks. `campus.sql` adds profiles, games, players, availability requests, invitations, listings, favorites, rooms, messages, read receipts and alerts. `app.py` and `campus.py` implement the API.
- Matchmaking checks campus, activity, level and whether the entire game fits the solo player's availability. Times use UTC+8. Both posting orders work. Choose **Confirm spot** on a match to reserve your time. **Decline invitation** dismisses that offer while your search continues. Confirmed games block overlapping requests and bookings across all activities. A new request can start exactly when your confirmed game ends. SQLite checks capacity and conflicts inside a write transaction.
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
