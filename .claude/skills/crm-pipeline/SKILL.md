---
name: crm-pipeline
description: Run the hotel lead pipeline kept in a Google Sheet. Matches leads to PMS bookings, advances the post-booking lifecycle, flags stale leads, drafts threaded follow-up emails for operator approval, and reports funnel metrics. Use when the operator says "pipeline", "leads", "CRM", "follow-ups", "lead status" or "show me the leads", asks to add, look up or close a lead, or when a morning routine, an email processor or a scheduled check needs the lead status.
---

# CRM Lead Pipeline

Keep the lead pipeline current: match bookings, advance the lifecycle, flag stale leads, draft follow-ups, and report the funnel.

All sheet reads and writes go through the operator's CRM helper script, `{{CRM_TOOL}}`. The script holds the status rules and the timing, so every change is repeatable and auditable. Your job is the judgment: which leads need attention, what the follow-up says, and what the operator must decide.

## Before you start

- **Setup check.** If this file still contains a double-brace token, setup is not finished. Stop, and offer to walk the operator through the "Customising" table in the README.
- **Tool check.** If `{{CRM_TOOL}}`, `{{EMAIL_CLI}}` or `{{PMS_LOOKUP_TOOL}}` is missing or returns an error, stop and report the exact command and error. Do not edit the sheet by another route and do not guess a result: a hand edit bypasses the status rules and leaves the pipeline wrong without a trace.
- Tokens in single braces, such as `{lead_id}`, are runtime values that you fill in from tool output.
- The command flags below are the reference contract. If the operator's tools use different flags, follow the tools.

## Pipeline sheet

**Sheet ID:** `{{SHEET_ID_LEADS}}`

**Pipeline tab columns:**

`Lead ID | Created | Guest Name | Email | Phone | Source | Dates Requested | Nights | Guests | Room Interest | Est. Value | Status | Last Activity | Next Follow-up | Follow-up Count | Notes | PMS Reservation ID | Email Thread ID | Closed Reason | Assigned To`

**Status lifecycle:**

```
NEW -> REPLIED -> FOLLOW_UP_DUE -> FOLLOW_UP_SENT -> NEGOTIATING -> BOOKED
BOOKED -> PRE_ARRIVAL -> CHECKED_IN -> CHECKED_OUT -> POST_STAY
Any status before BOOKED can also end in LOST or STALE
```

**Config tab** (key/value pairs read by the script):

- `follow_up_hours`: hours without a guest reply before a lead is due a follow-up (default: 72)
- `max_follow_ups`: follow-up attempts before giving up (default: 2)
- `stale_days`: days of silence, after the last follow-up, before a lead is marked `STALE` (default: 14)

## Full run

Run the steps in this order. Bookings come first so that a guest who has already booked does not get a follow-up.

### 1. Match bookings

```bash
{{CRM_TOOL}} check-bookings --format json
```

Matches active leads (`NEW`, `REPLIED`, `FOLLOW_UP_DUE`, `FOLLOW_UP_SENT`, `NEGOTIATING`) against PMS reservations by email. A lead with a matching current or future reservation becomes `BOOKED`.

To check one lead by hand:

```bash
{{PMS_LOOKUP_TOOL}} --email "{lead_email}"
```

Ask the operator before you accept a match when:

- one email has more than one reservation,
- the reservation dates are far from the dates the lead asked for (it can be a different trip),
- the reservation is cancelled or a no-show.

### 2. Advance the post-booking lifecycle

```bash
{{CRM_TOOL}} check-lifecycle --format json
```

Advances `BOOKED -> PRE_ARRIVAL -> CHECKED_IN -> CHECKED_OUT -> POST_STAY` from the PMS reservation status and dates. This skill only reads the PMS. It never creates or changes a reservation.

### 3. Flag stale leads

```bash
{{CRM_TOOL}} check-stale --format json
```

Looks at leads in `REPLIED` or `FOLLOW_UP_SENT` where `follow_up_hours` have passed:

- follow-up count below `max_follow_ups`: status becomes `FOLLOW_UP_DUE`
- follow-up count at `max_follow_ups` and more than `stale_days` of silence: status becomes `STALE`

### 4. Draft follow-ups

For each lead in `FOLLOW_UP_DUE`:

1. Get the lead:

   ```bash
   {{CRM_TOOL}} get-lead --lead-id {lead_id} --format json
   ```

2. Read the email thread (Email Thread ID) with `{{EMAIL_CLI}}` before you write anything.
   - The guest has replied since the last message: do not draft a follow-up. Tell the operator, and propose `NEGOTIATING`.
   - The guest declined or asked not to be contacted: do not draft. Propose `LOST` with the reason.
   - No Email Thread ID (phone, walk-in, OTA message): do not start a new thread on your own. List the lead for the operator.
3. Pick the inbox that received the inquiry, from the Source column:
   - `bookings-inbox` → `{{INBOX_BOOKINGS}}`
   - `rentals-inbox` → `{{INBOX_RENTALS}}`
   - `primary-inbox` → `{{INBOX_PRIMARY}}`
   - any other Source: ask the operator which inbox to use.
4. Write the follow-up:
   - **Follow-up 1** (`follow_up_count = 0`): a warm, helpful check-in. Example tone: *"Just wanted to follow up on your inquiry about [dates]. Happy to help if you have any questions about the property or availability."*
   - **Follow-up 2** (`follow_up_count = 1`): a gentle last message. Example tone: *"Wanted to make sure you saw my earlier message. We'd love to host you. If your plans have changed, no worries at all, just let me know."*
   - Personal and not pushy. Write like the host of a small property, not like a sales team.
   - Match the language of the guest's inquiry and the writing style of the operator's earlier messages in the thread.
   - Use only facts that are in the thread or the lead row. Do not state a price, a discount, availability or a hold that the operator has not already given: a wrong promise in a guest's inbox is expensive to take back.
5. Create the draft as a reply on the same thread:

   ```bash
   {{EMAIL_CLI}} drafts create \
     --account {account} \
     --thread-id {email_thread_id} \
     --html-body "{html_body}"
   ```

6. Show each draft to the operator. **Never send.** The operator sends, or tells you to send, each one.

### 5. Record what was sent

Only after the operator confirms that a follow-up went out:

```bash
{{CRM_TOOL}} update-status --lead-id {lead_id} --status FOLLOW_UP_SENT
```

A draft that was not sent stays `FOLLOW_UP_DUE`.

### 6. Report

```bash
{{CRM_TOOL}} summary --format json
```

Give the operator a short report in this shape. Use the numbers from the tool output. Write "none" for an empty section.

```
Pipeline, {date}
Active leads: {n} | Pipeline value: {amount} | Conversion rate: {pct}
New bookings matched: {guest, dates}
Lifecycle moves: {guest, old status -> new status}
Follow-ups drafted, waiting for you: {guest, inbox, follow-up number}
Marked stale: {guest}
Needs your decision: {guest, question}
Errors: {command, error}
```

## Single requests

- **"Show me the pipeline"** / **"lead status"**: run `summary` and report. This reads only, so do not run the other steps unless asked.
- **"What happened to the inquiry from Z?"**: run `get-lead --email {email}`
- **"Add a lead for Y"**: run `add-lead` with the details given. Ask for a missing email or dates. Do not fill gaps with guesses.
- **"Mark X as lost"**: run `update-status --email {email} --status LOST --reason "{reason}"`. Ask for the reason if none was given.

If a name or email matches more than one lead, list the matches and ask which one.

## When this skill runs without the operator

On a scheduled run, or when another agent calls this skill, do steps 1 to 4 and step 6. Leave the drafts in the drafts folder and list them in the report. Do not send, and do not set `FOLLOW_UP_SENT`.
