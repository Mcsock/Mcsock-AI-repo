# Data model: Independent hook doctor

All data is in memory. The doctor writes only to its temporary folder.

## Case

| Field | Meaning |
|---|---|
| Name | The name of the function, for example `gate_icm_new_folder`. The start of the name gives the code |
| Quotes | One or more parts of the constitution. Each part MUST be in one rule |
| Agents | The agents for which the case runs. The default is all three |
| Setup | Two skills installed or not installed. A usual project or a copy of this repo |

A case plays events with one player and compares the answers. A case fails if an answer is different, if the format is incorrect or if the hook prints an error.

## Rule

A rule is one sentence with "MUST", or one list item of a definition, in sections I to IV of the constitution. A rule with no quote in a case is a rule without a case. The current checks of the codes SAFE-INPUT, SAFE-OUTPUT, SAFE-SPEED and SAFE-INSTALL also have quotes.

## Known gap

The list has four codes: `START-NAMED`, `GATE-SKILL`, `GATE-NAMED` and `STOP-NAMED`. The case of such a code must fail. If it passes, the list is old and the doctor reports a failure.

## Break

| Field | Meaning |
|---|---|
| Cases | The names of the cases that MUST find the break. Each named case must find it |
| File | The file in the copy of the hook code |
| Old text | The text to replace. It MUST be in the file one time |
| New text | The incorrect behavior |
| Agents | The agents that use the changed code |

## Type of event

The agent, the kind of record or tool, and the set of its field names. There are three sources: the simulated events, the session files of the agent and the hook log.
