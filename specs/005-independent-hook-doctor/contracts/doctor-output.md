# Contract: Command and report of the doctor

## Command

| Command | Result |
|---|---|
| `python -X utf8 scripts/hook_doctor.py` | The usual run: installation, cases, real sessions and suites |
| `... --quick` | The usual run without the suites |
| `... --prove` | Only the proof that the cases find each break |
| `... --case <name> <agent>` | One case, with each event and each answer |

## Lines

```text
<status> <code or check> [<agent or script>]: <detail>
```

A case that fails has this detail:

```text
<case>: expected <result>, got <result>. Rule: "<quote>". Repeat: python -X utf8 scripts/hook_doctor.py --case <case> <agent>
```

| Status | Meaning |
|---|---|
| PASS | The check is correct. The report shows only the number |
| FAIL | A behavior, a suite, a simulated event or a proof is not correct |
| GAP | The constitution has this code, but no hook does it. This is a known gap, not a pass |
| WAIT | Only the owner can do the next step |
| SKIP | The agent is not on this computer, or there is no data |

## Information without a status

- Rules of the constitution that have no case.
- Types of simulated events that no real session confirms.
- For each agent, the codes that never refused or reminded in a real session.

## End status

| Status | Meaning |
|---|---|
| 0 | No FAIL and no GAP |
| 1 | One FAIL or more |
| 2 | No FAIL, but one GAP or more |
