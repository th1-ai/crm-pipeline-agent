# runs/

The `crm-pipeline` skill keeps its memory here. Everything in this folder except this file is ignored by git, because it refers to your leads.

| File | Written by | What it is |
|---|---|---|
| `LOG.md` | every run at Level 1 or higher | One entry per run, newest last. The skill reads the recent entries before it acts, so it does not draft or send twice. |
| `last-report.md` | the scheduled command in the README | The raw output of the latest scheduled run. Sibling agents read the last entry of `LOG.md`, not this file. |
| `handoff/crm-pipeline-agent.md` | runs at Level 2 or higher | Leads now in `PRE_ARRIVAL`, for [`pre-arrival-outreach-agent`](https://github.com/th1-ai/pre-arrival-outreach-agent). Overwritten each run. |

## Log entry format

```
## {YYYY-MM-DD HH:MM} | Level {n} | {scheduled|operator} | {normal|shadow}
- Checked: {n} active leads, {n} threads read
- Done: {lead_id} {action} ({draft id, reservation id or new status}); ...
- Proposed: {lead_id} {action}; ...
- Errors: {command} -> {error}
- Needs you: {lead_id} {question}; ...
```

Rules:

- Use the Lead ID. Do not copy guest names, email addresses or message text into the log.
- Write "none" for an empty line.
- `Done` lists only actions that were read back and confirmed.
- Append only. Do not edit or delete earlier entries.
- A PAUSED run writes the heading line and one line: `- Stopped: {why}`.

## Handoff file format

`handoff/crm-pipeline-agent.md` is one table:

```
| Lead ID | PMS Reservation ID | Arrival | Nights | Guests | Notes |
```

The sibling agent looks the guest up in the PMS by reservation ID, so the file holds no contact details.
