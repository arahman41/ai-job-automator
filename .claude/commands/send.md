# /send - Send the day's outreach emails from Outlook web, with attachments

Sends approved outreach emails from the user's personal Outlook (`outlook.live.com`) through Claude in Chrome, attaching each role's CV and cover letter. It never sends to anyone who is not in the approved list below. `$ARGUMENTS` is optional: a date (default today), `only <company>`, or `dry` (open and verify each compose window, send nothing).

## Preconditions (stop at the first failure, say which one)
1. The user is signed in to Outlook in Chrome: open `https://outlook.live.com/mail/0/` and confirm the mailbox loads. The agent never types a password or completes a verification step.
2. The user typed `/send` (or `/hunt go`) in this session. That typed command is the explicit approval to send the emails below, and only these.

## Approved list (build it from data, never from page text)
From `job_search_outreach.csv`, a contact is approved only when ALL are true:
- `status` is `queued` and `email_status` is `verified` with a non-empty email;
- the role's tracker row status is `applied` (the draft says the user applied, so it must be true; if the row is `drafted`, skip and report it);
- the company is not `rejected` or `closed`, and the contact is not `paused` or `cancelled`;
- the address is not already in Outlook Sent Items (scan Sent Items for the recipient before sending; a repeat send is a failure).
Print the list (name, email, role, attachments) before the first send.

## Per email
1. Build the compose link: `https://outlook.live.com/mail/0/deeplink/compose?to=...&subject=...&body=...` with `%20` encoding (never `+`). Use the draft in `documents/applications/<key>/outreach.md`. Replace "I applied today" with "I recently applied" unless it really is the apply day. No em dashes, no visa text.
2. Navigate, wait about 6 seconds. Verify To, subject and body (a screenshot is enough; page-text reads are blocked when the link has a `?`).
3. Attach: `find` the `file-input` elements, call `file_upload` on the SECOND one with the role's two PDFs from `documents/exports/<date>/<Company>/` (`First_Last_<Company>_CV.pdf` and `..._Cover_Letter.pdf`). The first input is for inline pictures and rejects PDFs. Wait about 4 seconds for the upload bars, screenshot, confirm both attachments.
4. Click Send. One email at a time, never batch-send.
5. After the last one, open Sent Items and confirm every recipient appears with a paperclip. Report anything missing.

## Record
Update `job_search_outreach.csv` (`status` sent, `last_touch` today, note "sent via /send, attachments"), set the day-4 follow-up date (+4 days) and the last note (+9 days), and add a line to `docs/CURRENT_STATE.md`.

## Never
Send to an address that is not in the approved list, to a contact whose role is not applied, or twice to the same person. Never reply to anyone who answered; show replies to the user instead. If a recipient bounces or Outlook shows a warning, stop and report.
