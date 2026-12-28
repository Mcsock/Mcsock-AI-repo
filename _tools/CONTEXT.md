---
title: _tools shelf
type: shelf
description: Scripts copied from icm-architect.
---

# _tools shelf

## Inputs
- Reference: `../skills/icm-architect/scripts/links.py`

`links.py` finds broken links and input paths. `scripts/icm_links.py` runs it for `scripts/check-icm.ps1` and does not open the skipped folders. It is an exact copy of the input above. Do not edit it. After an upstream sync, copy it again.

## Check
`git diff --no-index _tools/links.py skills/icm-architect/scripts/links.py` prints nothing.
