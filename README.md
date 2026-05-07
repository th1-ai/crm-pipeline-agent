# CRM Pipeline Agent

A Claude Code skill that turns a Google Sheet into a working CRM for boutique-property operators. Tracks every inquiry from first contact through to post-stay, auto-detects stale leads, drafts threaded follow-ups in the operator's voice, and matches inquiries to bookings in your PMS so the funnel updates itself.

Built on the **WAT framework** (Workflows, Agents, Tools): probabilistic AI handles reasoning, deterministic scripts handle execution.

---

## What it does

- **Tracks the full lead lifecycle** — `NEW → REPLIED → FOLLOW_UP_DUE → FOLLOW_UP_SENT → NEGOTIATING → BOOKED → PRE_ARRIVAL → CHECKED_IN → CHECKED_OUT → POST_STAY`, plus `LOST` and `STALE`
- **Detects stale leads** — flips status to `FOLLOW_UP_DUE` after `follow_up_hours`, drafts a follow-up; flips to `STALE` after `stale_days` if no further action
- **Drafts threaded follow-ups** — pulls the original Email Thread ID and replies on the same thread, in the same inbox, in the guest's language
- **Auto-converts to BOOKED** — runs the lead's email against your PMS lookup, and if a matching reservation exists, advances the status automatically
- **Advances post-booking lifecycle** — `BOOKED → PRE_ARRIVAL → CHECKED_IN → CHECKED_OUT → POST_STAY` driven by PMS dates/status, no manual updating
- **Reports funnel metrics** — active leads, pipeline value, conversion rate, follow-ups due, recent wins/losses

---

## What you need

- [Claude Code](https://claude.ai/code) installed
- A Google Sheet with `Pipeline` and `Config` tabs (schema in the SKILL file)
- One or more email accounts you can read and create drafts from (the reference setup uses Gmail via the Google Workspace CLI)
- A PMS with API access — reservations + email-lookup endpoints. Reference setup is Cloudbeds.
- A small CRM helper script that holds the deterministic logic (status transitions, follow-up timing, summary stats). The reference path is `tools/crm_pipeline.py` — point `{{CRM_TOOL}}` at your equivalent.

---

## Quick start

1. **Clone the repo** into a Claude Code project:

   ```bash
   git clone https://github.com/th1-ai/crm-pipeline-agent.git
   cd crm-pipeline-agent
   ```

2. **Copy the env template** and fill it in:

   ```bash
   cp .env.example .env
   ```

3. **Edit [`.claude/skills/crm-pipeline/SKILL.md`](.claude/skills/crm-pipeline/SKILL.md)** — replace placeholders described in [Customising](#customising) with your tooling.

4. **Open in Claude Code** from the project root:

   ```bash
   claude
   ```

5. **Invoke the skill**:

   > "Show me the pipeline."

   Claude Code will pick up the `crm-pipeline` skill automatically.

---

## File structure

```
crm-pipeline-agent/
├── README.md                                       # This file
├── .env.example                                    # Sheet ID, inboxes, PMS, CRM tool
├── .gitignore
├── LICENSE
└── .claude/
    └── skills/
        └── crm-pipeline/
            └── SKILL.md                            # The skill definition
```

---

## Customising

The skill file uses placeholders so it can be adapted to any sheet + email + PMS stack. Replace the following before first run:

| Placeholder | What to put | Example |
|---|---|---|
| `{{SHEET_ID_LEADS}}` | Google Sheet ID for the pipeline | `1AbCdEf...` |
| `{{INBOX_PRIMARY}}` | Main outbound inbox | `info@yourhotel.com` |
| `{{INBOX_BOOKINGS}}` | Inquiry / OTA inbox | `bookings@yourhotel.com` |
| `{{INBOX_RENTALS}}` | Whole-property / villa inbox (optional) | `rentals@yourhotel.com` |
| `{{EMAIL_CLI}}` | Command-line wrapper to email + Sheets | `gws` |
| `{{PMS_LOOKUP_TOOL}}` | Script that looks up reservations by email | `tools/lookup_guest.py` |
| `{{PMS_API_TOOL}}` | Script/library wrapping your PMS API | `tools/cloudbeds_api.py` |
| `{{PMS_PROPERTY_ID}}` | Property ID in your PMS | `123456789` |
| `{{CRM_TOOL}}` | Project-local CRM helper script | `tools/crm_pipeline.py` |

Reference example tool paths from a Cloudbeds-based reference setup: `tools/lookup_guest.py`, `tools/cloudbeds_api.py`, `tools/crm_pipeline.py`. Yours will differ.

The `{{CRM_TOOL}}` is intentionally deterministic — the AI side of this skill is reasoning about which leads need attention, what tone the follow-up should take, and which inbox to thread on. The status transitions, the timing thresholds, and the summary stats live in code so they're auditable and idempotent.

---

## How memory works

This is a skill-only repo, so there's no per-skill memory folder by default. If you want persistent learnings (e.g. "leads from source X always close in 48h or never", or "guest Y's mother-in-law is allergic to nuts — keep that on the lead, not just the booking"), add a `.claude/agent-memory/crm-pipeline/` folder and write short notes there — Claude Code will pick them up automatically.

---

## Related agents

This skill works well alongside:

- [`email-triage-agent`](https://github.com/th1-ai/email-triage-agent) — the upstream classifier that recognises a booking inquiry and creates the lead
- [`booking-inquiry-agent`](https://github.com/th1-ai/booking-inquiry-agent) — drafts the warm initial reply that sets a `NEW` lead to `REPLIED`
- [`email-processor-agent`](https://github.com/th1-ai/email-processor-agent) — the scheduled runner that wires triage + booking-inquiry + this CRM together
- [`pre-arrival-outreach-agent`](https://github.com/th1-ai/pre-arrival-outreach-agent) — picks up the lead once it transitions to `PRE_ARRIVAL`

---

## License

MIT — see [LICENSE](LICENSE).
