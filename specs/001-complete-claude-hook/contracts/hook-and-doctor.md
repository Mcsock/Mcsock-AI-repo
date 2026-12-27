# Contract: hook messages and doctor results

The JSON format for Claude Code does not change. This page shows what a person or an agent can read.

## Refusal before an edit

- Each missing step is one line that starts with `- `. If a new request has no research and another step is missing, the research is also a line in this list.
- For a Spec Kit feature, each missing file is one line with the full path of the file.
- If only research for a new request is missing, the current message stays: the same command passes when it is sent again.

## Doctor result

```text
WAIT LIVE-MATCH [codex]: <difference>: <work for the owner>
FAIL <CODE> [<agent>]: <reason>
hook doctor: <n> passed, <n> failed, <n> waiting, <n> skipped in <s> s
```

| FAIL | WAIT | Exit code | `Stop` |
|---|---|---|---|
| no | no | 0 | does not remind |
| no | yes | 0 | does not remind |
| yes | yes or no | 1 | reminds, with the FAIL lines |

If the doctor takes too much time or cannot run, `Stop` reminds with `could not run`.
