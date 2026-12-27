import fs from "node:fs";
import process from "node:process";

const args = process.argv.slice(2);
const behavior = process.env.FAKE_AGY_BEHAVIOR ?? "ok";
const emit = (event) => process.stdout.write(`${JSON.stringify(event)}\n`);

if (args[0] === "--version") {
  console.log("9.9.9");
} else if (args[0] === "models") {
  if (behavior === "signed-out") {
    console.error("Error: Please sign in to view available models.");
    process.exitCode = 1;
  } else {
    console.log("gemini-fake\tGemini Fake");
  }
} else {
  const prompt = JSON.parse(fs.readFileSync(0, "utf8")).message.content;
  fs.writeFileSync(process.env.FAKE_AGY_LOG, JSON.stringify({ args, prompt, pid: process.pid, cwd: process.cwd() }));
  const resumed = args.includes("--conversation") ? args[args.indexOf("--conversation") + 1] : null;
  const id = resumed ?? "conv-1";
  if (behavior === "signed-out") {
    console.error("authentication required");
    process.exitCode = 1;
  } else {
    emit({ event: "init", conversation_id: id, init: { permission_mode: "request-review" } });
    const result = { conversation_id: id, status: "SUCCESS", response: "Đã xong.\n" };
    if (behavior === "hang") {
      setInterval(() => {}, 1000);
    } else {
      emit({
        event: "step_update",
        step_update: { state: "DONE", step_type: "tool", tool_name: "edit_file", tool_info: { parameters: { Path: "app.js" } } }
      });
      if (behavior === "denied") {
        Object.assign(result, { response: "", denied_actions: [{ action: "command", display_name: "Bash" }] });
      }
      if (behavior === "block") {
        result.response = "BLOCK: Missing empty-state guard";
      }
      if (behavior === "allow") {
        result.response = "ALLOW: fine";
      }
      if (args.includes("--json-schema")) {
        result.response = "Prose first. {}";
        result.structured_output = {
          verdict: "needs-attention",
          summary: "One issue.",
          findings: [
            {
              severity: "high",
              title: "Wrong operator",
              body: "Subtracts instead of adding.",
              file: "app.js",
              line_start: 1,
              line_end: 1,
              confidence: 0.9,
              recommendation: "Use +."
            }
          ],
          next_steps: []
        };
      }
      emit({ event: "result", result });
    }
  }
}
