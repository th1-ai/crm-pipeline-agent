#!/usr/bin/env python3
"""PreToolUse guard for the crm-pipeline skill.

Blocks a Bash command that looks like an email send unless AUTONOMY.md in the
project root has the one line "Level: 3" (PAUSED, a missing file or an unknown
value all block). Exit 0 = no objection,
exit 2 = block (the text on stderr is shown to Claude as the reason).

This is a guard rail, not a security boundary: it reads the command text only.
Set AUTONOMY_SEND_PATTERN (a regular expression) to match your own send command.
"""
import json
import os
import re
import sys

DEFAULT_SEND = r"(?<![A-Za-z])(re)?send"
QUOTED = re.compile(r"'[^']*'|\"(?:\\.|[^\"\\])*\"")
INTERPRETER = re.compile(r"\beval\b|\b(sh|bash|zsh|dash|python3?|node|perl|ruby|osascript)\b[^|;&]*\s-(c|e)\b")


def block(reason):
    print("autonomy-guard: " + reason, file=sys.stderr)
    sys.exit(2)


def read_level(root):
    """Return 0-3, or "PAUSED".

    AUTONOMY.md has exactly one line "Level: <value>". A missing file, a missing
    line, more than one line or an unknown value all count as PAUSED.
    """
    try:
        with open(os.path.join(root, "AUTONOMY.md"), encoding="utf-8") as fh:
            values = re.findall(r"^Level:[ \t]*(\S*)[ \t]*$", fh.read(), re.MULTILINE)
    except OSError:
        return "PAUSED"
    if len(values) == 1 and values[0] in ("0", "1", "2", "3"):
        return int(values[0])
    return "PAUSED"


def main():
    try:
        event = json.load(sys.stdin)
        command = event.get("tool_input", {}).get("command", "")
        if event.get("tool_name") != "Bash" or not isinstance(command, str):
            sys.exit(0)
        pattern = re.compile(os.environ.get("AUTONOMY_SEND_PATTERN") or DEFAULT_SEND, re.IGNORECASE)
        # Text inside quotes is usually an email body, so it is ignored, unless
        # the command passes text to another interpreter (sh -c, eval, python -c).
        bare = QUOTED.sub(" ", command)
        haystack = command if INTERPRETER.search(bare) else bare
        if not pattern.search(haystack):
            sys.exit(0)
        root = os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or "."
        level = read_level(root)
    except SystemExit:
        raise
    except Exception as exc:  # fail closed
        block("could not check the command (%s). Blocked." % exc.__class__.__name__)
    if level == "PAUSED":
        block("AUTONOMY.md is PAUSED (or has no valid Level line). Sending is blocked. Leave the draft and report it.")
    if level < 3:
        block("sending needs Level 3 and AUTONOMY.md says Level %d. Leave the draft and report it." % level)
    sys.exit(0)


if __name__ == "__main__":
    main()
