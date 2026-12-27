import { spawn, spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import process from "node:process";
import readline from "node:readline";

export const DEFAULT_CONTINUE_PROMPT =
  "Continue from the current conversation state. Pick the next highest-value step and follow through until the task is resolved.";
export const INSTALL_HINT = "Install the Antigravity CLI from https://antigravity.google/docs/cli/install, then rerun `/gemini:setup`.";
export const SIGN_IN_HINT = "Run `agy` in a terminal and sign in with your Google account, then rerun `/gemini:setup`.";

const AGY_PATH_ENV = "AGY_PATH";
const AUTH_CHECK_TIMEOUT_MS = 30000;
const EDIT_TOOLS = new Set(["edit_file", "write_file"]);
const VERIFICATION_COMMAND =
  /\b(test|tests|lint|build|typecheck|type-check|check|verify|validate|pytest|jest|vitest|tsc|eslint|ruff)\b/i;

const SANDBOX_PROFILES = {
  "read-only": {
    args: [],
    settings: {
      agentMode: "",
      allowNonWorkspaceAccess: false,
      toolPermission: "request-review",
      permissions: {
        allow: [],
        deny: ["write_file(*)", "command(*)", "mcp(*)", "read_url(*)", "execute_url(*)"]
      }
    },
    notice:
      "This run is read-only. You can read files in the workspace. File edits, shell commands, MCP tools and web access are denied, so do not attempt them."
  },
  "workspace-write": {
    args: ["--mode", "accept-edits", "--sandbox"],
    settings: {
      allowNonWorkspaceAccess: false,
      toolPermission: "proceed-in-sandbox"
    },
    notice:
      "You can edit files in the workspace and run shell commands inside the sandbox, which has no network access. Nobody can approve permission requests: asking to run outside the sandbox or to touch files outside the workspace ends the run and loses your answer. If a step needs that, skip it and say so in your final message."
  }
};

function resolveAgy(env = process.env) {
  if (env[AGY_PATH_ENV]) {
    const target = env[AGY_PATH_ENV];
    return target.endsWith(".mjs")
      ? { command: process.execPath, args: [target] }
      : { command: target, args: [] };
  }

  const fileName = process.platform === "win32" ? "agy.exe" : "agy";
  const pathValue = env.PATH ?? env.Path ?? "";
  const directories = [
    ...pathValue.split(path.delimiter).filter(Boolean),
    ...(env.LOCALAPPDATA ? [path.join(env.LOCALAPPDATA, "agy", "bin")] : []),
    path.join(os.homedir(), ".local", "bin")
  ];
  const found = directories.map((directory) => path.join(directory, fileName)).find((candidate) => fs.existsSync(candidate));
  return { command: found ?? fileName, args: [] };
}

function runAgySync(cwd, args) {
  const agy = resolveAgy();
  return spawnSync(agy.command, [...agy.args, ...args], {
    cwd,
    encoding: "utf8",
    stdio: ["ignore", "pipe", "pipe"],
    timeout: AUTH_CHECK_TIMEOUT_MS,
    windowsHide: true
  });
}

export function getGeminiAvailability(cwd) {
  const result = runAgySync(cwd, ["--version"]);
  if (result.error) {
    return { available: false, detail: result.error.code === "ENOENT" ? "not found" : result.error.message };
  }
  if (result.status !== 0) {
    return { available: false, detail: result.stderr.trim() || `exit ${result.status}` };
  }
  return { available: true, detail: `agy ${result.stdout.trim()}` };
}

export function getGeminiAuthStatus(cwd) {
  const result = runAgySync(cwd, ["models"]);
  if (!result.error && result.status === 0) {
    return { loggedIn: true, detail: "signed in" };
  }
  const detail = result.error?.message ?? (result.stderr.trim() || result.stdout.trim() || `exit ${result.status}`);
  return { loggedIn: false, detail };
}

function shorten(text, limit = 96) {
  const normalized = String(text ?? "").trim().replace(/\s+/g, " ");
  return normalized.length > limit ? `${normalized.slice(0, limit - 3)}...` : normalized;
}

function describeTool(step) {
  const parameters = step.tool_info?.parameters ?? {};
  const failed = step.tool_info?.error ? " (failed)" : "";
  if (step.tool_name === "run_command") {
    return {
      message: `Ran command: ${shorten(parameters.CommandLine)}${failed}`,
      phase: VERIFICATION_COMMAND.test(parameters.CommandLine ?? "") ? "verifying" : "running"
    };
  }
  if (EDIT_TOOLS.has(step.tool_name)) {
    return { message: `Edited file: ${parameters.Path ?? "unknown"}${failed}`, phase: "editing" };
  }
  return {
    message: `Used tool: ${step.tool_name}${parameters.Path ? ` ${parameters.Path}` : ""}${failed}`,
    phase: "investigating"
  };
}

function describeError(value) {
  return typeof value === "string" ? value : value?.message ?? JSON.stringify(value);
}

function buildFailureMessage({ result, stderr, exitCode, denied }) {
  if (denied.length > 0) {
    return `Gemini stopped because it asked for a permission this run does not grant: ${denied.join(", ")}. Edits made before that point are kept. Resume with a narrower request.`;
  }
  const detail = result?.error ? describeError(result.error) : stderr;
  if (/authentication required|sign in/i.test(detail)) {
    return `${detail}\n${SIGN_IN_HINT}`;
  }
  return detail || (result ? `Gemini ended with status ${result.status} and no final message.` : `agy exited with code ${exitCode} before returning a result.`);
}

export async function runGeminiTurn(cwd, options = {}) {
  const prompt = options.prompt?.trim() || options.defaultPrompt || "";
  if (!prompt) {
    throw new Error("A prompt is required for this Gemini run.");
  }

  const profile = SANDBOX_PROFILES[options.sandbox];
  const agy = resolveAgy();
  const args = [
    ...agy.args,
    "--no-server",
    "--input-format",
    "stream-json",
    "--output-format",
    "stream-json",
    "--disable-slash-commands",
    ...profile.args,
    "--settings",
    JSON.stringify(profile.settings),
    ...(options.model ? ["--model", options.model] : []),
    ...(options.effort ? ["--effort", options.effort] : []),
    ...(options.outputSchemaPath ? ["--json-schema", options.outputSchemaPath] : []),
    ...(options.resumeThreadId ? ["--conversation", options.resumeThreadId] : [])
  ];

  options.onProgress?.({
    message: options.resumeThreadId ? `Resuming conversation ${options.resumeThreadId}.` : "Starting Gemini.",
    phase: "starting"
  });

  const child = spawn(agy.command, args, { cwd, stdio: ["pipe", "pipe", "pipe"], windowsHide: true });
  const exit = new Promise((resolve, reject) => {
    child.on("error", reject);
    child.on("close", resolve);
  });
  child.stdin.on("error", () => {});
  child.stdin.end(
    `${JSON.stringify({ event: "user", message: { content: `<run_permissions>\n${profile.notice}\n</run_permissions>\n\n${prompt}` } })}\n`
  );

  let stderr = "";
  child.stderr.setEncoding("utf8").on("data", (chunk) => {
    stderr += chunk;
  });

  let threadId = options.resumeThreadId ?? null;
  let result = null;
  const touchedFiles = new Set();

  readline.createInterface({ input: child.stdout, crlfDelay: Infinity }).on("line", (line) => {
    let event;
    try {
      event = JSON.parse(line);
    } catch {
      return;
    }
    if (event.event === "init") {
      threadId = event.conversation_id ?? threadId;
      options.onProgress?.({ message: `Conversation ready (${threadId}).`, phase: "investigating", threadId });
    } else if (event.event === "step_update") {
      const step = event.step_update;
      if (step.state === "DONE" && step.tool_name) {
        options.onProgress?.(describeTool(step));
        if (EDIT_TOOLS.has(step.tool_name) && !step.tool_info?.error && step.tool_info?.parameters?.Path) {
          touchedFiles.add(step.tool_info.parameters.Path);
        }
      }
    } else if (event.event === "result") {
      result = event.result;
      threadId = result.conversation_id ?? threadId;
    }
  });

  const exitCode = await exit;
  const denied = [...new Set((result?.denied_actions ?? []).map((entry) => entry.action))];
  const finalMessage = result?.structured_output ? JSON.stringify(result.structured_output) : (result?.response ?? "").trim();
  const succeeded = exitCode === 0 && result?.status === "SUCCESS" && finalMessage !== "";
  const failureMessage = succeeded ? "" : buildFailureMessage({ result, stderr: stderr.trim(), exitCode, denied });
  options.onProgress?.({
    message: succeeded ? "Gemini finished." : `Failed: ${failureMessage}`,
    phase: succeeded ? "finalizing" : "failed"
  });

  return {
    status: succeeded ? 0 : 1,
    threadId,
    finalMessage,
    failureMessage,
    stderr: stderr.trim(),
    touchedFiles: [...touchedFiles]
  };
}

export function parseStructuredOutput(rawOutput, fallback = {}) {
  if (!rawOutput) {
    return {
      parsed: null,
      parseError: fallback.failureMessage || "Gemini did not return a final structured message.",
      rawOutput: "",
      ...fallback
    };
  }

  try {
    return { parsed: JSON.parse(rawOutput), parseError: null, rawOutput, ...fallback };
  } catch (error) {
    return { parsed: null, parseError: error.message, rawOutput, ...fallback };
  }
}
