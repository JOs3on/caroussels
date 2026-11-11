#!/usr/bin/env node
/**
 * `npm run dev` — starts both services, forwards their output, and
 * shuts both down cleanly on Ctrl+C.
 *
 *   dashboard  → uvicorn main:app --app-dir backend --port 8788
 *   studio     → remotion studio --port 3001   (in renderer/)
 */
import { spawn } from "node:child_process";
import process from "node:process";

const isWin = process.platform === "win32";
const children = [];

function start(label, color, cmd, args, opts = {}) {
  const child = spawn(cmd, args, { stdio: "pipe", shell: isWin, ...opts });
  const prefix = `\x1b[${color}m[${label}]\x1b[0m`;
  const pipe = (stream, kind) => {
    stream?.on("data", (d) =>
      String(d)
        .split("\n")
        .filter(Boolean)
        .forEach((line) => console.log(`${prefix} ${line}`))
    );
  };
  pipe(child.stdout, "out");
  pipe(child.stderr, "err");
  child.on("exit", (code) => {
    console.log(`${prefix} exited (${code})`);
  });
  children.push(child);
  return child;
}

start("dashboard", "35", "python3", ["-m", "uvicorn", "main:app", "--app-dir", "backend", "--port", "8788", "--reload", "--no-access-log"]);
start("studio", "36", "npm", ["--prefix", "renderer", "run", "dev"], {
  env: { ...process.env, BROWSER: "none" },
});

console.log("\n\x1b[32m▶ dashboard\x1b[0m  http://localhost:8788");
console.log("\x1b[36m▶ studio   \x1b[0m  http://localhost:3001\n");

function shutdown() {
  for (const c of children) {
    try {
      c.kill("SIGTERM");
    } catch {
      /* ignore */
    }
  }
  setTimeout(() => process.exit(0), 500).unref();
}

process.on("SIGINT", shutdown);
process.on("SIGTERM", shutdown);
