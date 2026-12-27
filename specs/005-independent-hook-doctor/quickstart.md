# Quickstart: Check the independent hook doctor

Run all commands from the root of the repo. The [contract](contracts/doctor-output.md) gives the statuses.

1. Unit tests of the doctor. They break a hook for each of the four codes and each agent. The result is `OK`.

   ```powershell
   python -X utf8 scripts/test_hook_doctor.py
   ```

2. Usual run. It takes approximately two minutes. No line has `FAIL`, except for real defects. Four codes have `GAP` for each agent. `LIVE-MATCH [codex]` can have `WAIT`.

   ```powershell
   python -X utf8 scripts/hook_doctor.py
   ```

3. Proof that the cases find errors. Each break has `PASS`.

   ```powershell
   python -X utf8 scripts/hook_doctor.py --prove
   ```

4. One case. The output shows the events, the answers and the result.

   ```powershell
   python -X utf8 scripts/hook_doctor.py --case gate_icm_new_folder codex
   ```

5. Documents. The exit code is 0.

   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts/check-icm.ps1
   ```
