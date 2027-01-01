# ZJUT APP presentation script

Allow about seven minutes for the talk and two minutes for the live demo. In desktop PowerPoint, start Slide Show with F5. At each italic cue, press Space once to reveal the next part. The next press moves forward. The slides also contain presenter notes.

## Before you present

Download the EXE and PowerPoint from the GitHub release before class. Start the EXE and choose **Switch to Classroom demo** if the regular app opens. **Demo sign-in details** lists the fictional Founder and student accounts. The EXE remembers the last mode, so close and reopen it in advance to confirm you can return to the same demo.

## Talk

### 1. ZJUT APP

Good morning. I’m Hicham Ouikrim. Our project is a Windows desktop app for students at Zhejiang University of Technology. I’ll start with an everyday problem. What happens when nine people want to play five-a-side football?

### 2. What can students do on campus?

A student who needs a teammate, has lost a key or wants to buy a bike has the same question. Who should I talk to? Our app connects each post to its author. Students can see messages and notifications in one place.

English is the default. The interface also supports Simplified Chinese, Arabic with a right-to-left layout, and Russian. The winter theme follows Hangzhou time. Students can change the season in Profile.

### 3. One open spot in a five-a-side game

Lin has nine players and needs ten. Sam is free from four to seven tomorrow. The game runs from five to six at Pingfeng, so it fits. The app checks the activity, campus, skill level and existing bookings.

*Click once.*

Sam accepts the invitation. Now the team has ten players. An invitation alone never reserves the spot. If two people try to join at once, the database checks the final place again.

### 4. A possible match for lost keys

Lin finds keys on the library steps and posts a photo. Sam reports missing keys. The system looks for opposite reports on the same campus, in the same category, with dates at most seven days apart.

*Click once to show the alert.*

Sam can contact Lin privately. The app only suggests a match. The finder can ask about a detail left out of the photo before arranging a handoff.

### 5. A bicycle listed for ¥260 sells for ¥240

Here Sam opens Lin’s bicycle listing and asks about the price. The conversation stays attached to that listing and only the participants can open it through the app.

*Click once.*

Sam offers 230 yuan. Lin counters with 240 including the lock, and Sam agrees. The students arrange pickup. The seller can mark it sold. The app does not process payments.

### 6. How the Windows app works

The EXE bundles a Qt window and a small local service. We write the interface in TypeScript with React. The build turns TypeScript into JavaScript. HTML provides the structure and CSS sets the layout, colors and seasonal effects.

Python handles the application rules using Flask. It sends SQL statements to SQLite. A compiled Rust library checks time conflicts in batches. Qt displays the result, so the professor only needs the EXE.

### 7. How a ¥39.90 price reaches SQLite

Suppose I enter 39.90 in a listing form. React sends the characters to the local Flask service. Python validates the format and splits the whole yuan from the two decimal digits.

*Click once.*

Python calculates 39 times 100 plus 90. SQLite stores the integer 3990 in price_fen. The SQL command uses placeholders, so the value is supplied separately from the instruction. On success the transaction commits. When I reopen the item, the interface displays 39.90 yuan.

### 8. Who can change an account?

The founder can appoint a friend as an admin or remove that role. An admin can ban or unban student accounts and must give a reason. Staff cannot ban the founder or another admin.

The Python service checks the current role again when an action arrives. A ban invalidates the student’s sessions. The dashboard records who acted, the affected account and the reason. The names and numbers shown here are fictional.

### 9. When another account has your student ID

A student who cannot register can contact support from the sign-in screen. Staff use the reply details to reach the requester and open a private chat with the account holder.

*Click once.*

Staff must verify both people independently and confirm the correct unused ID. The app keeps the holder’s internal account key, signs out old sessions and releases the old ID. The new registrant cannot see the holder’s messages. The checkbox records a human decision. The university has no live connection to this demo.

### 10. Two players try to take the last spot

In one test two different accounts request the last spot at the same time. SQLite starts a write transaction before the app reads the latest roster. Only one player can take the spot.

*Click once.*

The first request succeeds, the second gets a conflict, and the roster stops at ten. This is one of sixteen automated tests, which also cover message privacy, password changes and ID correction.

### 11. What the classroom tests measured

The Windows executable started, opened the marketplace, checked a chat preview and exited in about 6.6 seconds. That includes the test actions and shutdown.

We also ran one thousand consecutive bookings in a temporary database. Those took 4.78 seconds. The average booking took 4.78 milliseconds, and twenty dashboard data reads averaged 8.55 milliseconds. These measurements exclude network and screen rendering. They cannot tell us how four thousand simultaneous students would experience the app.

### 12. From a laptop demo to a campus service

Today’s demo runs under one Windows profile. Students can share the EXE, but each laptop keeps separate accounts, messages, bans and support requests. A local administrator can access the files. This is why we use fictional student data in class.

For campus use, we would move authentication and data to a shared server, connect to approved university sign-in, and test recovery under load. I’ll finish by switching between two demo accounts and showing the last football spot being filled.

## Live demonstration

1. Sign in as Lin Wei. In **Play Together**, choose **Host a game**. Use football at Pingfeng tomorrow from 17:00 to 18:00, any level, nine players and ten total places. Enter South football field as the location.
2. Sign out from Profile and sign in as Maya Chen. Select **Find a match** and offer football at Pingfeng tomorrow from 16:00 to 19:00. Open the new match, show the team at nine, and choose **Confirm spot**. Point to ten. Show that a chess request at 17:00 is blocked and one starting at 18:00 is accepted.
3. For a second example, have Lin publish a bicycle listing before class. As Maya, open that listing, select **Send a message** and ask about the price. Switch to Lin to show the reply. Built-in sample listings have a chat preview.
4. Sign in as Demo Founder and open **Admin dashboard** in the top navigation. Search for Lin in **Accounts**, choose **Make admin**, and show the audit entry in **Recent changes**. Return to **Accounts** to choose **Remove admin**. Open Sami Noor’s sample case under **ID requests**. Explain the identity check, then use `D31282400004` to demonstrate **Correct ID**.
5. Open **Social** as Lin Wei to show the sample feed. Search for `@mayachen`, open her profile and send a private message. Return as Demo Founder, create a social username if needed, and use **Moderate post** to show the removal and publishing-pause options. Explain that a paused student can still join a game and use team chat.
6. End with the main engineering lesson. “A student can correct their login without losing their history, because the app ties records to a stable account key.”

## Questions the professor may ask

### Which parts are programming languages?

TypeScript is the language we use to write the interactive interface. React is a library. The build turns TypeScript into JavaScript. HTML describes the elements and CSS controls layout, color and the seasonal effects. Python handles validation, permissions, messages and the desktop launcher. Flask handles local requests. Rust supplies the compiled schedule checker. SQL is the language used to read and change relational data. SQLite is the database engine that executes it. PySide6 gives Python access to the Qt desktop window.

### Does Python convert a form into SQL?

We write an SQL command in advance. Python validates each form field, computes values and supplies them separately. For example, the input `39.90` arrives as text. Python splits it at the decimal point and calculates `39 * 100 + 90`. A single decimal digit is padded, so `39.9` gives the same result. A third decimal place is rejected.

This is the listing insert from `campus.py`, with whitespace adjusted.

```python
with db():
    lid = db().execute(
        """INSERT INTO listings
           (title, category, campus, price_fen, condition, description,
            photo, seller, created)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        fields + (me(), now()),
    ).lastrowid
```

The fourth value is the integer 3990. The server takes the seller from the session. The nine question marks keep SQL syntax separate from values. The connection commits on success and rolls back if an exception interrupts the transaction. The app uses the resulting ID to refer to the new row. To read the price again we could use this parameterized query.

```python
row = db().execute(
    "SELECT title, price_fen FROM listings WHERE id = ?", (lid,)
).fetchone()
```

The interface divides the stored amount by 100 and formats it in yuan. Storing integer fen avoids rounding errors for these prices. The desktop data file is `%LOCALAPPDATA%\ZJUT APP\instance\finds.sqlite3`. Uploaded photos are stored as binary values. Sample photos ship with the application. A complete backup should include the entire instance directory after closing the app. Keep the signing key and database private.

### Why did we use Rust?

A player may be available for football but already have a volleyball booking. SQL finds candidates based on the basic rules. Python passes batches of times and internal numeric player identifiers to Rust. Rust groups bookings by player, sorts them and keeps the latest ending time seen so far. It can then use binary search to check each candidate. A booking ending at 17:00 allows a new game starting at 17:00.

The compiled library runs inside the app and ships with the EXE. A Python fallback makes the rule easy to compare in tests. The final booking still checks capacity and conflicts inside SQLite. The timing on slide 11 measures the local booking workflow. It does not establish how much faster Rust makes the whole application.

### Why do the messages stay with the same person after an ID correction?

The ID typed at login is unique but editable. The app generates a separate internal owner key. Reports, messages and bookings refer to that key. Staff update the login ID after verifying both people. The session version changes, so old sessions expire. A new registrant receives a different owner key.

### How secure is the classroom prototype?

Passwords use salted hashes. Python checks permissions for protected requests. The desktop service listens only on the current computer and requires a per-launch window token. A participant can read their own conversations, and the dashboard does not provide access to everyone's chats. Bans apply to accounts in this local database. They cannot verify a student's enrollment or block someone on another computer.

Someone with access to the local files can read the database or change roles. The public classroom demo uses fictional accounts in a separate database. The public EXE carries no personal founder password or verifier. A campus deployment needs centralized sign-in, university verification, secure connections, access logs, backup and recovery tests.

### What exactly did the tests prove?

Sixteen automated tests passed. They include a race for the last place, access to private messages, a schedule comparison against Python, role checks and support corrections. The in-process timing uses one temporary database and one account booking 1,000 separate games with no overlapping times. It excludes the user interface and external network. The Windows smoke test includes startup, a sample listing, a preview chat and shutdown. A year of reliability data, supervised failover and 4,000 concurrent users remain unverified.

## Technical references

- [Python database parameters and transactions](https://docs.python.org/3/library/sqlite3.html)
- [SQLite transaction behavior](https://www.sqlite.org/lang_transaction.html)
- [Werkzeug password hashing](https://werkzeug.palletsprojects.com/en/stable/utils/)
- [OWASP authorization guidance](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html)
- [Rust programming language](https://rust-lang.org/)
- [Photo sources](https://github.com/Hicham-om/ZJUT-APP/blob/main/docs/photos.md)
