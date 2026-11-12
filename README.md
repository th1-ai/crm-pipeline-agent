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
- **Runs on a schedule, within limits you set** — [`AUTONOMY.md`](AUTONOMY.md) has 4 levels. The default, Level 1, reads and reports only. See [Run it on its own](#run-it-on-its-own).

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
| `check-bookings [--dry-run] --format json` | Matches active leads to PMS reservations by email; sets `BOOKED` |
| `check-lifecycle [--dry-run] --format json` | Advances `BOOKED` leads through to `POST_STAY` from PMS status and dates |
| `check-stale [--dry-run] --format json` | Sets `FOLLOW_UP_DUE` or `STALE` from the `Config` tab thresholds |
| `get-lead --lead-id … \| --email …` | Returns one lead row |
| `update-status --lead-id … \| --email … --status … [--reason …]` | Changes one lead's status |
| `add-lead` | Adds a row to the `Pipeline` tab |
| `summary --format json` | Returns the funnel numbers |

With `--dry-run`, a `check-*` subcommand returns the changes it would make and writes nothing. Scheduled runs at Level 1 need it.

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
- **A scheduled run does nothing.** Read `runs/last-report.md`. `Level: 0` or `Level: PAUSED` in `AUTONOMY.md` stops the run. A missing file or an unknown value counts as PAUSED. A "denied" line means that the command is not in the `allow` list of your `.claude/settings.scheduled.json`.

---

## Run it on its own

The skill can run on a schedule. [`AUTONOMY.md`](AUTONOMY.md) sets how much it does without you:

| Level | A scheduled run |
|---|---|
| PAUSED | does nothing and logs why. A missing `AUTONOMY.md`, a missing level line or an unknown value counts as PAUSED. |
| 0 | does nothing; the skill runs on request only |
| 1 (default) | reads everything, runs the checks as a dry run, reports. Writes only `runs/LOG.md`. |
| 2 | also updates statuses in the sheet and creates follow-up drafts. Sends nothing. |
| 3 | also sends the first follow-up, at most 3 per day, in office hours, on a thread you already answered |

Follow-up 2, first contact, prices, `LOST`, unclear booking matches and anything about money stay with you at every level. The full table and the kill switch are in `AUTONOMY.md`. Each run appends one entry to `runs/LOG.md` ([format](runs/README.md)), reads the recent entries before it acts, and starts its report with "Needs you".

### 1. Make the permissions file

[`.claude/settings.example.json`](.claude/settings.example.json) is an example of least-privilege permissions for a Level 1 run. Claude Code does not load it under that name, so cloning this repo changes nothing. Copy it, then replace the placeholders with the same values as in the SKILL file:

```bash
cp .claude/settings.example.json .claude/settings.scheduled.json
```

- `allow` lists the only commands that run without a person: the dry-run checks, `get-lead`, `summary`, the PMS lookup, a thread read, and edits under `runs/`.
- Replace `{{EMAIL_CLI}} threads get *` with the command that your email CLI uses to read a thread.
- `deny` blocks the send command, `rm`, `curl`, `git push`, reading `.env`, web access, and edits to `AUTONOMY.md` and `.claude/`. A deny rule wins over an allow rule.
- Claude Code matches these rules against the command text. They are a guard rail, not a sandbox.

### 2. Test the command by hand

Run this from the repo root:

```bash
claude -p "/crm-pipeline Scheduled run without the operator. Follow AUTONOMY.md." \
  --settings .claude/settings.scheduled.json \
  --permission-mode dontAsk \
  --max-turns 40 \
  < /dev/null > runs/last-report.md 2>&1
```

- `-p` runs Claude Code without the interactive screen. `/crm-pipeline` loads the skill.
- `--settings` loads your permissions file for this run only. Your normal sessions do not change.
- `--permission-mode dontAsk` denies every command that is not in `allow`, because nobody is there to approve it.
- `--max-turns` stops a run that does not finish.

Then read `runs/last-report.md` and the new entry in `runs/LOG.md`.

### 3. Schedule it

Example for cron on macOS or Linux (`crontab -e`): each day at 07:15, before the morning briefing. Cron has a short `PATH`, so use the full path that `which claude` prints.

```cron
15 7 * * * cd /path/to/crm-pipeline-agent && /full/path/to/claude -p "/crm-pipeline Scheduled run without the operator. Follow AUTONOMY.md." --settings .claude/settings.scheduled.json --permission-mode dontAsk --max-turns 40 < /dev/null > runs/last-report.md 2>&1
```

This line is an example. The command was tested by hand; the cron entry was not. The computer must be on and logged in to Claude Code at that time. The Claude Code docs also describe [Desktop scheduled tasks, cloud routines](https://code.claude.com/docs/en/scheduled-tasks) and [GitHub Actions](https://code.claude.com/docs/en/github-actions) as other ways to schedule a run.

Scheduled runs on a personal Pro or Max plan are subject to Anthropic's usage policy and limits, so use an API key or a team plan for a heavy or business-critical schedule.

### 4. The send guard (optional, on in the example)

The example permissions file registers one hook, [`.claude/hooks/autonomy-guard.py`](.claude/hooks/autonomy-guard.py) (needs `python3`). Before each shell command it looks for a send command. It blocks the command unless the one `Level:` line in `AUTONOMY.md` says `Level: 3`. `PAUSED`, a missing file and an unknown value all block. This check does not depend on the model following the skill.

- By default it matches the word `send` outside quoted text. If your CLI sends with a different word, set the `AUTONOMY_SEND_PATTERN` environment variable to a regular expression that matches it.
- It reads the command text only, so it is a guard rail and not a security boundary.
- To remove it, delete the `hooks` block from your `.claude/settings.scheduled.json`.

### 5. Move up one level at a time

1. Run at Level 1 for 7 days. Read `runs/LOG.md`: the "Proposed" lines must be changes that you agree with.
2. For Level 2, add these lines to `allow` in `.claude/settings.scheduled.json`, then set `Level: 2` in `AUTONOMY.md`:

   ```json
   "Bash({{CRM_TOOL}} check-bookings --format json)",
   "Bash({{CRM_TOOL}} check-lifecycle --format json)",
   "Bash({{CRM_TOOL}} check-stale --format json)",
   "Bash({{EMAIL_CLI}} drafts create *)"
   ```

3. The first 2 runs at the new level are shadow runs: they change nothing new and list what they would have done. Run at Level 2 for 14 days and check the drafts that you sent, edited or deleted.
4. For Level 3, write your send command on the `Send command:` line in `AUTONOMY.md`, add that command and `"Bash({{CRM_TOOL}} update-status *)"` to `allow`, remove the send line from `deny`, and set `Level: 3`. The send guard stays on.
5. To stop everything, set `Level: PAUSED`. The next run stops at its start.

---

## File structure

```
crm-pipeline-agent/
├── README.md                                       # This file
├── AUTONOMY.md                                     # Autonomy level, limits and kill switch (you edit this)
├── .env.example                                    # Settings for your helper scripts
├── .gitignore
├── LICENSE
├── runs/
│   ├── README.md                                   # Run log and handoff formats
│   ├── .gitkeep
│   └── handoff/
│       └── .gitkeep                                # crm-pipeline-agent.md is written here at Level 2+
└── .claude/
    ├── settings.example.json                       # Example permissions + hook for scheduled runs
    ├── hooks/
    │   └── autonomy-guard.py                       # Blocks send commands below Level 3
    └── skills/
        └── crm-pipeline/
            └── SKILL.md                            # The skill definition
```

---

## Customising

The skill file uses placeholders so it can be adapted to any sheet + email + PMS stack. Replace all of them before the first run. `.claude/settings.example.json` uses `{{CRM_TOOL}}`, `{{PMS_LOOKUP_TOOL}}` and `{{EMAIL_CLI}}` again; replace them in your copy of that file.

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

The skill remembers its own runs in `runs/LOG.md` (one entry per run, Lead IDs only, ignored by git). It reads the recent entries before it acts, so it does not draft or send twice.

If you want Claude to keep other learnings between sessions (for example "leads from source X close within 48 hours or not at all"), write them as short notes in a `CLAUDE.md` file at the project root. Claude Code loads that file at the start of every session. Keep guest-specific facts on the lead's `Notes` column in the sheet, not in `CLAUDE.md`.

---

## Related agents

This skill works well alongside:

- [`email-triage-agent`](https://github.com/th1-ai/email-triage-agent) — the upstream classifier that recognises a booking inquiry and creates the lead
- [`booking-inquiry-agent`](https://github.com/th1-ai/booking-inquiry-agent) — drafts the warm initial reply that sets a `NEW` lead to `REPLIED`
- [`email-processor-agent`](https://github.com/th1-ai/email-processor-agent) — the scheduled runner that wires triage + booking-inquiry + this CRM together
- [`morning-routine-agent`](https://github.com/th1-ai/morning-routine-agent) — the daily briefing, which includes a lead-status section. Handoff: the last entry in `runs/LOG.md`.
- [`pre-arrival-outreach-agent`](https://github.com/th1-ai/pre-arrival-outreach-agent) — picks up the guest once the lead reaches `PRE_ARRIVAL`. Handoff: `runs/handoff/crm-pipeline-agent.md`, written at Level 2 and higher.

The full set of 21 agents is at [th1.ai/agent-stack](https://th1.ai/agent-stack).

---

## License

MIT — see [LICENSE](LICENSE).
