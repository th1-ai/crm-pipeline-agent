# CRM Pipeline Agent

A Claude Code skill that turns a Google Sheet into a working CRM for boutique-property operators. It tracks every inquiry from first contact through to post-stay, flags stale leads, drafts threaded follow-ups in the operator's voice, and matches inquiries to bookings in your PMS so the funnel updates itself.

Built on the **WAT framework** (Workflows, Agents, Tools): probabilistic AI handles reasoning, deterministic scripts handle execution.

This repo is the skill (the workflow and the rules). It does not include the scripts. You supply an email/Sheets CLI, a PMS lookup and a small CRM helper script; see [What you need](#what-you-need).

---

## What it does

- **Tracks the full lead lifecycle** — `NEW → REPLIED → FOLLOW_UP_DUE → FOLLOW_UP_SENT → NEGOTIATING → BOOKED → PRE_ARRIVAL → CHECKED_IN → CHECKED_OUT → POST_STAY`, plus `LOST` and `STALE`
- **Converts leads to BOOKED** — checks each active lead's email against your PMS lookup first, so a guest who already booked never gets a follow-up
- **Advances the post-booking lifecycle** — `BOOKED → PRE_ARRIVAL → CHECKED_IN → CHECKED_OUT → POST_STAY`, driven by PMS dates and status. The skill only reads the PMS.
- **Flags stale leads** — sets `FOLLOW_UP_DUE` after `follow_up_hours` without a reply; sets `STALE` once `max_follow_ups` are used and `stale_days` have passed
- **Drafts threaded follow-ups** — reads the thread, then drafts a reply on the same thread, from the same inbox, in the guest's language. Drafts only: you approve and send.
- **Reports funnel metrics** — active leads, pipeline value, conversion rate, follow-ups due, recent wins and losses

---

## What you need

- [Claude Code](https://code.claude.com/docs/en/overview) installed
- A Google Sheet with `Pipeline` and `Config` tabs (schema in the [SKILL file](.claude/skills/crm-pipeline/SKILL.md))
- One or more email accounts that a command-line tool can read and create drafts in (the reference setup uses Gmail through a Google Workspace CLI)
- A PMS lookup script that finds reservations by guest email. The reference setup is Cloudbeds.
- A CRM helper script that holds the deterministic logic (status transitions, follow-up timing, summary stats). The reference path is `tools/crm_pipeline.py`. Point `{{CRM_TOOL}}` at your equivalent.

### What the CRM helper script must do

The skill calls these subcommands. Your script can use other flags, as long as you update the commands in the SKILL file to match.

| Subcommand | What it does |
|---|---|
| `check-bookings --format json` | Matches active leads to PMS reservations by email; sets `BOOKED` |
| `check-lifecycle --format json` | Advances `BOOKED` leads through to `POST_STAY` from PMS status and dates |
| `check-stale --format json` | Sets `FOLLOW_UP_DUE` or `STALE` from the `Config` tab thresholds |
| `get-lead --lead-id … \| --email …` | Returns one lead row |
| `update-status --lead-id … \| --email … --status … [--reason …]` | Changes one lead's status |
| `add-lead` | Adds a row to the `Pipeline` tab |
| `summary --format json` | Returns the funnel numbers |

If you do not have this script yet, you can ask Claude Code to write it for your sheet and PMS. Test it on a copy of the sheet first.

---

## Quick start

1. **Clone the repo** and open it:

   ```bash
   git clone https://github.com/th1-ai/crm-pipeline-agent.git
   cd crm-pipeline-agent
   ```

2. **Copy the env template** and fill it in. Your helper scripts read this file:

   ```bash
   cp .env.example .env
   ```

3. **Start Claude Code** from the project root:

   ```bash
   claude
   ```

4. **Fill in the placeholders.** Either edit [`.claude/skills/crm-pipeline/SKILL.md`](.claude/skills/crm-pipeline/SKILL.md) by hand using the [Customising](#customising) table, or paste this:

   > Read the README and set this skill up with me. Ask me for each placeholder in the Customising table, one at a time, then write my answers into `.claude/skills/crm-pipeline/SKILL.md`. Do not invent a value I have not given you.

5. **Use the skill**:

   > "Show me the pipeline."

   Claude Code loads the `crm-pipeline` skill when your request matches it. You can also call it directly with `/crm-pipeline`.

### Verify it works

- Type `/` in Claude Code. `crm-pipeline` is in the list.
- Run your CRM helper's `summary --format json` command in a terminal. It returns JSON without an error.
- Ask "Show me the pipeline." The numbers match the sheet.
- Add a test lead with your own email address, then ask Claude to run the full pipeline check. The follow-up arrives as a **draft** in the right inbox, and nothing is sent.

### Troubleshooting

- **The skill is not in the `/` list.** Start `claude` from the repo root, and check that the file is at `.claude/skills/crm-pipeline/SKILL.md` and that its first line is `---`.
- **Claude says setup is not finished.** A double-brace placeholder is still in the SKILL file. Replace it, or delete the line if it does not apply (for example the rentals inbox).
- **"command not found" or a tool error.** The skill stops and reports the error. It does not edit the sheet by hand. Fix the path in the SKILL file or the script, then run again.
- **A follow-up draft is on a new thread.** The lead has no Email Thread ID, or your email CLI does not take a thread ID on draft creation.

---

## File structure

```
crm-pipeline-agent/
├── README.md                                       # This file
├── .env.example                                    # Settings for your helper scripts
├── .gitignore
├── LICENSE
└── .claude/
    └── skills/
        └── crm-pipeline/
            └── SKILL.md                            # The skill definition
```

---

## Customising

The skill file uses placeholders so it can be adapted to any sheet + email + PMS stack. Replace all of them before the first run:

| Placeholder | What to put | Example |
|---|---|---|
| `{{SHEET_ID_LEADS}}` | Google Sheet ID for the pipeline | `1AbCdEf...` |
| `{{INBOX_PRIMARY}}` | Main outbound inbox | `info@yourhotel.com` |
| `{{INBOX_BOOKINGS}}` | Inquiry / OTA inbox | `bookings@yourhotel.com` |
| `{{INBOX_RENTALS}}` | Whole-property / villa inbox (optional) | `rentals@yourhotel.com` |
| `{{EMAIL_CLI}}` | Command-line tool for email (read threads, create drafts) | `gws` |
| `{{PMS_LOOKUP_TOOL}}` | Script that looks up reservations by email | `tools/lookup_guest.py` |
| `{{CRM_TOOL}}` | Your CRM helper script | `tools/crm_pipeline.py` |

The example tool paths come from a Cloudbeds-based reference setup. Yours will differ.

`.env.example` holds the same values, plus `PMS_API_TOOL` and `PMS_PROPERTY_ID`, for your helper scripts to read. The skill itself does not call the PMS API directly, so those two are not placeholders.

The follow-up timing lives in the sheet's `Config` tab (`follow_up_hours`, `max_follow_ups`, `stale_days`), not in the skill file.

`{{CRM_TOOL}}` is deterministic on purpose. The AI side of this skill decides which leads need attention, what tone the follow-up takes, and which inbox to thread on. The status transitions, the timing thresholds and the summary stats live in code, so they are auditable and repeatable.

---

## How memory works

This is a skill-only repo, so it has no memory folder of its own. If you want Claude to keep learnings between sessions (for example "leads from source X close within 48 hours or not at all"), write them as short notes in a `CLAUDE.md` file at the project root. Claude Code loads that file at the start of every session. Keep guest-specific facts on the lead's `Notes` column in the sheet, not in `CLAUDE.md`.

---

## Related agents

This skill works well alongside:

- [`email-triage-agent`](https://github.com/th1-ai/email-triage-agent) — the upstream classifier that recognises a booking inquiry and creates the lead
- [`booking-inquiry-agent`](https://github.com/th1-ai/booking-inquiry-agent) — drafts the warm initial reply that sets a `NEW` lead to `REPLIED`
- [`email-processor-agent`](https://github.com/th1-ai/email-processor-agent) — the scheduled runner that wires triage + booking-inquiry + this CRM together
- [`morning-routine-agent`](https://github.com/th1-ai/morning-routine-agent) — the daily briefing, which includes a lead-status section
- [`pre-arrival-outreach-agent`](https://github.com/th1-ai/pre-arrival-outreach-agent) — picks up the guest once the lead reaches `PRE_ARRIVAL`

The full set of 21 agents is at [th1.ai/agent-stack](https://th1.ai/agent-stack).

---

## License

MIT — see [LICENSE](LICENSE).
