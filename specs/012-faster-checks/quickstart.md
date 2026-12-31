# Quickstart: Faster hooks, doctor and tests, third round

Start each command from the root of this repo. Do not run other heavy commands at the same time.

1. Run `python -X utf8 scripts/hook_doctor.py`. The result has no `FAIL`. The time is 390 seconds or less (SC-001). The temporary folder of Windows has no new folder `hook-doctor-*`.
2. Add a sentence of 40 words to `PROGRESS.md` and run the same command. It fails in 15 seconds or less and shows the sentence (SC-002). Remove the sentence.
3. Run `powershell -ExecutionPolicy Bypass -File scripts/check-icm.ps1`. It shows five lines with `[PASS]` in 2.5 seconds or less (SC-003).
4. Compare the answers of the hooks before and after for the recorded sessions. All answers are equal (FR-005).

The [research](research.md) has the measured results.
