import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import assert from "node:assert/strict";
import { fileURLToPath } from "node:url";

import { initGitRepo, makeTempDir, run } from "./helpers.mjs";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const SCRIPTS = path.join(ROOT, "plugins", "gemini", "scripts");
const SCRIPT = path.join(SCRIPTS, "gemini-companion.mjs");

function setupRepo(behavior = "ok") {
  const repo = makeTempDir();
  initGitRepo(repo);
  fs.writeFileSync(path.join(repo, "app.js"), "export const add = (a, b) => a + b;\n");
  run("git", ["add", "."], { cwd: repo });
  run("git", ["commit", "-m", "init"], { cwd: repo });
  const data = makeTempDir();
  const log = path.join(data, "agy-call.json");
  const env = {
    ...process.env,
    AGY_PATH: path.join(ROOT, "tests", "fake-agy.mjs"),
    CLAUDE_PLUGIN_DATA: path.join(data, "another-plugin"),
    GEMINI_COMPANION_DATA: data,
    FAKE_AGY_BEHAVIOR: behavior,
    FAKE_AGY_LOG: log,
    GEMINI_COMPANION_SESSION_ID: "session-a"
  };
  return {
    repo,
    env,
    call: () => JSON.parse(fs.readFileSync(log, "utf8")),
    called: () => fs.existsSync(log),
    companion: (args, extraEnv = {}) => run(process.execPath, [SCRIPT, ...args], { cwd: repo, env: { ...env, ...extraEnv } }),
    hook: (name, args, input) =>
      run(process.execPath, [path.join(SCRIPTS, name), ...args], {
        cwd: repo,
        env: { ...env, GEMINI_COMPANION_DATA: "", CLAUDE_PLUGIN_DATA: data },
        input: JSON.stringify(input)
      })
  };
}

function settingsOf(args) {
  return JSON.parse(args[args.indexOf("--settings") + 1]);
}

async function waitFor(predicate, timeoutMs = 10000) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    const value = predicate();
    if (value) {
      return value;
    }
    await new Promise((resolve) => setTimeout(resolve, 100));
  }
  throw new Error("Timed out waiting for condition.");
}

function isAlive(pid) {
  try {
    process.kill(pid, 0);
    return true;
  } catch {
    return false;
  }
}

test("setup reports ready, signed out and missing states", () => {
  const { companion } = setupRepo();
  assert.equal(JSON.parse(companion(["setup", "--json"]).stdout).ready, true);

  const signedOut = JSON.parse(companion(["setup", "--json"], { FAKE_AGY_BEHAVIOR: "signed-out" }).stdout);
  assert.equal(signedOut.ready, false);
  assert.match(signedOut.nextSteps[0], /sign in with your Google account/);

  const missing = JSON.parse(companion(["setup", "--json"], { AGY_PATH: path.join(ROOT, "missing-agy") }).stdout);
  assert.equal(missing.gemini.available, false);
  assert.match(missing.nextSteps[0], /Install the Antigravity CLI/);
});

test("write tasks stay in the workspace sandbox and never skip permissions", () => {
  const { companion, call, repo } = setupRepo();
  const result = companion(["task", "--write", "--json", "--model", "gemini-x", "--effort", "low", "fix it"]);
  assert.equal(result.status, 0, result.stderr);
  const payload = JSON.parse(result.stdout);
  assert.equal(payload.rawOutput, "Đã xong.");
  assert.deepEqual(payload.touchedFiles, ["app.js"]);

  const { args, prompt, cwd } = call();
  assert.equal(fs.realpathSync.native(cwd), fs.realpathSync.native(repo));
  assert.match(prompt, /fix it$/);
  assert.equal(args[args.indexOf("--mode") + 1], "accept-edits");
  assert.ok(args.includes("--sandbox"));
  assert.ok(!args.includes("--dangerously-skip-permissions"));
  assert.equal(settingsOf(args).toolPermission, "proceed-in-sandbox");
  assert.equal(args[args.indexOf("--model") + 1], "gemini-x");
  assert.equal(args[args.indexOf("--effort") + 1], "low");
});

test("read-only tasks deny edits, commands and network tools", () => {
  const { companion, call } = setupRepo();
  assert.equal(companion(["task", "explain it"]).status, 0);
  const { args } = call();
  assert.ok(!args.includes("--mode"));
  assert.deepEqual(settingsOf(args).permissions.deny, [
    "write_file(*)",
    "command(*)",
    "mcp(*)",
    "read_url(*)",
    "execute_url(*)"
  ]);
});

test("a denied permission is reported as a failure even though agy exits 0", () => {
  const { companion } = setupRepo("denied");
  const result = companion(["task", "--write", "install a package"]);
  assert.equal(result.status, 1);
  assert.match(result.stdout, /permission this run does not grant: command/);
});

test("a signed-out run tells the user how to sign in", () => {
  const { companion } = setupRepo("signed-out");
  const result = companion(["task", "hello"]);
  assert.equal(result.status, 1);
  assert.match(result.stdout, /authentication required/);
  assert.match(result.stdout, /Run `agy` in a terminal/);
});

test("resume continues only this Claude session's conversation", () => {
  const { companion, call } = setupRepo();
  assert.equal(companion(["task", "first"]).status, 0);
  assert.equal(JSON.parse(companion(["task-resume-candidate", "--json"]).stdout).candidate.threadId, "conv-1");
  assert.equal(companion(["task", "--resume", "second"]).status, 0);
  const { args, prompt } = call();
  assert.equal(args[args.indexOf("--conversation") + 1], "conv-1");
  assert.match(prompt, /second$/);

  const other = companion(["task", "--resume", "third"], { GEMINI_COMPANION_SESSION_ID: "session-b" });
  assert.equal(other.status, 1);
  assert.match(other.stderr, /No previous Gemini task thread/);
});

test("reviews are read-only, include the diff and render findings", () => {
  const { companion, call, repo } = setupRepo();
  fs.writeFileSync(path.join(repo, "app.js"), "export const add = (a, b) => a - b;\n");
  for (const command of ["review", "adversarial-review"]) {
    const result = companion([command, ""]);
    assert.equal(result.status, 0, result.stderr);
    assert.match(result.stdout, /Wrong operator/);
    const { args, prompt } = call();
    assert.match(prompt, /\+export const add = \(a, b\) => a - b;/);
    assert.doesNotMatch(prompt, /\{\{[A-Z_]+\}\}/);
    assert.ok(settingsOf(args).permissions.deny.includes("write_file(*)"));
    assert.ok(fs.existsSync(args[args.indexOf("--json-schema") + 1]));
  }
  assert.match(companion(["result"]).stdout, /agy --conversation conv-1/);
});

test("review rejects focus text", () => {
  const { companion } = setupRepo();
  const result = companion(["review", "look at auth"]);
  assert.equal(result.status, 1);
  assert.match(result.stderr, /adversarial-review look at auth/);
});

test("cancel stops a background task and its agy process", async () => {
  const { companion, call, called } = setupRepo("hang");
  const { jobId } = JSON.parse(companion(["task", "--background", "--json", "long job"]).stdout);
  await waitFor(() => called() && JSON.parse(companion(["status", jobId, "--json"]).stdout).job.threadId);
  const { pid } = call();
  assert.equal(isAlive(pid), true);
  const cancelled = companion(["cancel", jobId, "--json"]);
  assert.equal(cancelled.status, 0, cancelled.stderr);
  await waitFor(() => !isAlive(pid));
  assert.equal(JSON.parse(companion(["status", jobId, "--json"]).stdout).job.status, "cancelled");
});

test("session end stops running jobs", async () => {
  const { companion, call, called, hook, repo } = setupRepo("hang");
  companion(["task", "--background", "long job"]);
  await waitFor(called);
  const { pid } = call();
  const ended = hook("session-lifecycle-hook.mjs", ["SessionEnd"], { cwd: repo, session_id: "session-a" });
  assert.equal(ended.status, 0, ended.stderr);
  await waitFor(() => !isAlive(pid));
  assert.deepEqual(JSON.parse(companion(["status", "--all", "--json"]).stdout).running, []);
});

test("session start exports its own data variable so it cannot clash with the Codex plugin", () => {
  const { hook, repo, env } = setupRepo();
  env.CLAUDE_ENV_FILE = path.join(repo, "env.sh");
  assert.equal(hook("session-lifecycle-hook.mjs", ["SessionStart"], { session_id: "s1" }).status, 0);
  const exported = fs.readFileSync(env.CLAUDE_ENV_FILE, "utf8");
  assert.match(exported, /export GEMINI_COMPANION_SESSION_ID='s1'/);
  assert.match(exported, /export GEMINI_COMPANION_DATA='/);
  assert.doesNotMatch(exported, /CLAUDE_PLUGIN_DATA/);
});

test("stop gate is off by default, sends the diff when on, and blocks on findings", () => {
  const { companion, call, called, hook, repo, env } = setupRepo("block");
  fs.writeFileSync(path.join(repo, "app.js"), `${"const line = 1;\n".repeat(4000)}`);
  assert.equal(hook("stop-review-gate-hook.mjs", [], { cwd: repo }).stdout, "");
  assert.equal(called(), false);

  companion(["setup", "--enable-review-gate"]);
  const blocked = hook("stop-review-gate-hook.mjs", [], { cwd: repo, last_assistant_message: "Edited app.js" });
  assert.equal(blocked.status, 0, blocked.stderr);
  assert.equal(JSON.parse(blocked.stdout).decision, "block");
  assert.match(JSON.parse(blocked.stdout).reason, /Missing empty-state guard/);
  assert.match(call().prompt, /\+const line = 1;/);

  env.FAKE_AGY_BEHAVIOR = "allow";
  assert.equal(hook("stop-review-gate-hook.mjs", [], { cwd: repo }).stdout, "");
});
