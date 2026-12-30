Most productivity apps assume always-on fiber internet, cloud subscriptions, and an attention economy designed around endless tabs. When you are studying Computer Science at NUST in Bulawayo while juggling campus projects, print-shop operations, and intermittent cellular links, cloud-only tools break down fast.

That is why we built [Zwanane](https://github.com/theteqmaster-cyber/zwanane) under **M.P.A.S** — a unified, local-first Flutter operating system running natively on Linux desktop and Android, backed by a single fast SQLite database you completely own.

## The Honest Problem: Noise Inside Study Libraries

A typical semester vault quickly grows past 200 PDFs, lecture slides, past tests, and random notes. Opening a giant folder creates friction before you read a single paragraph.

In **Zwanane v1.1.4**, we solved this with **Focus Room**:

- **Active Module Filtering:** Instead of staring at 200 files, you mark your 3 or 4 active modules in Course Settings. Focus Room strips away every other course so you see the honest truth — often just the 3 lecture slides and 2 notes that matter right now.
- **Desktop-First Split Workspace:** LeftV and RightV resizable split panes let you read an Ulwazi PDF thumbnail card side-by-side with your pure Notak Markdown notes, while expandable drawers hold course tasks (Okum) and Focusy AI.
- **Auto-Detected Smart Markdown:** Handwritten notes keep clean lined paper ergonomics, while structured technical snippets copied from AI tools automatically render headings, code blocks, and tables cleanly.

## Making Time Honest with Timio & Uplite

Tracking study hours with raw checkboxes is easy to game. We built **Timio** as an interactive 48-hour sliding timeline (left-to-right on desktop, top-to-bottom on mobile) paired with a curated analytics ledger.

- **Moment of Madness Bypass:** Need a 5-minute quick break? Instead of abandoning the timer, Timio logs an explicit 5-minute bypass block on your timeline so analytics reveal exactly where focus leaks happen.
- **Uplite Study Pulses:** Rather than waiting passively for you to remember your notes, Uplite surfaces gentle WhatsApp-style nudges — flagging an untouched active course after 4 days, surfacing a random Ulwazi book, or sending a 3-day reading chart straight to your inbox.

## Real-World Utility: Qprint Studio & mReceipt

Student life is never purely academic. Zwanane ships **Qprint Studio** — a clean-canvas print-shop counter manager tracking B&W, Colour, Typing, CV, and Project jobs with ZAR/USD conversion, client debt tracking, and analytics — alongside **mReceipt** with local Vision-OCR receipt sanitization.

## Hardening Lessons from Production

Running a real daily-driver OS teaches discipline fast. When an external autonomous agent once wrote malformed timestamps into Zwanane's SQLite database, we immediately built strict schema isolation, added defensive `SafeParsers` across every model, and locked in **173 passing unit tests** so corrupt external rows can never crash the dashboard again.

> Great local software does not ask for permission from the cloud. It opens in milliseconds, respects your focus, and keeps working when the network drops.

Explore the full open-source codebase at [github.com/theteqmaster-cyber/zwanane](https://github.com/theteqmaster-cyber/zwanane) or view more architecture work at [mphathisi.com](https://mphathisi.com).
