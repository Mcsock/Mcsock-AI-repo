---
trigger: always_on
description: "Before coding: search prior art across GitHub/Reddit/YouTube/Bilibili/Stack Overflow, and ask the user what domain rules and mechanics they already know."
---

# Pre-Code Research & User Knowledge Intake

Applies to every new project, feature, automation, integration, or non-trivial problem. Skip only for trivial, self-contained edits (typos, minor local refactors, or follow-ups whose details are already settled).

## 1. Ask the User What They Already Know First
- Before designing or writing code, ask the user a concise, targeted question to collect everything they already know about the target app, game, API, or domain.
- Explicitly invite hidden mechanics, exact thresholds/triggers, rules/tiers, preferred workflow sequence, priority order, and known quirks (for example: required overlap %, fill-before-merge order, tier hierarchy, what to prioritize or avoid).
- Wait for the user's answer (or confirmation to proceed) and lock their domain knowledge directly into the design before coding.

## 2. Search Prior Art Across Public Sources Before Writing Code
- Before writing implementation code from scratch, search broadly across **GitHub, Reddit, Stack Overflow, YouTube, Bilibili**, and technical forums/docs to see whether someone has already solved the same problem or built a similar tool.
- Inspect and reference existing repositories, protocols, scripts, and community-reported edge cases/pitfalls before designing your own solution.
- Briefly summarize relevant prior art, reusable approaches, and pitfalls found (or state explicitly when no useful prior art exists) before starting implementation.
