# Contract: Output of the two codes

The JSON formats do not change. The [contract of spec 003](../../003-enforce-ste-documents/contracts/hook-output.md) defines them for each agent. This page defines only the content.

## Refusal before an edit

- The text has one paragraph for each missing step: research, `icm-architect`, `asd-ste100`.
- Each paragraph for a skill gives the name and the way to load it. In Claude Code, this is the `Skill` tool. In Codex and Antigravity, it is the path of the `SKILL.md`.
- The text says that the same call stays refused until the load.

## Notice when a skill is not installed

The edit passes. One notice names each skill that is not installed and that the edit needs. The hook tells the user one time for each skill in each session.

## Reminder at the end of the turn

The item `icm-load` is a line in the list of the current reminder. It has these parts:

- The number of the structure files and the names of a maximum of five of them.
- The name of the skill and the way to load it.
- The instruction to check these files against the skill after the load.

It does not contain text of a file.
