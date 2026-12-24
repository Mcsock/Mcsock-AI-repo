---
title: Pipeline order
type: reference
description: Order of the layers.
---

# Pipeline order

## Inputs
- Reference: `../CONTEXT.md`

```mermaid
flowchart LR
    R[Request] --> I[ICM if structural] --> G[Global rules] --> T[Task router]
    T --> D[Design combos] --> V[Verify]
    T --> B[Backend combos] --> V
```

Routes: [routing-matrix.md](routing-matrix.md), [design-guide.md](design-guide.md), [backend-guide.md](backend-guide.md).

## Check
`scripts/check-icm.ps1` passes.
