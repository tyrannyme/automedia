import { spawn, spawnSync, type ChildProcess } from "node:child_process";
import { existsSync } from "node:fs";
import { mkdtemp, realpath, rm } from "node:fs/promises";
import http from "node:http";
import type { AddressInfo } from "node:net";
import os from "node:os";
import path from "node:path";
import { text } from "node:stream/consumers";
import { afterEach, describe, expect, it, vi } from "vitest";
import * as v from "valibot";
import { findFreePort } from "../engine/free-port.ts";
import { readHealth } from "./client.ts";
import { nativeCommand, parseReply, startAgent, type Params } from "./stdio-agent.ts";

/**
 * The built command, as an agent runs it. `pnpm build:cli` builds the one on
 * Node, and `blood build` in command/ the native one beside it. Both have to
 * pass until the native one replaces the other. One that isn't built is
 * skipped, unless AUTOMEDIA_TEST_COMMANDS says all of them have to be there.
 */
const cli = path.resolve("cli");
// Starting Node over and over takes a while on a busy machine.
vi.setConfig({ testTimeout: 60_000 });
const node = path.join(cli, "automedia.js");
const built = existsSync(path.join(cli, "automedia-engine.js"));
const commands = [
  { name: "node", file: process.execPath, first: [node], ready: built && existsSync(node) },
  { name: "native", file: nativeCommand, first: [], ready: built && existsSync(nativeCommand) },
];

const client = { capabilities: {}, clientInfo: { name: "test", version: "1" } };

/** What an engine from before this version says about itself. */
function old(rest: { library: string; busy: boolean }) {
  return { ok: true, name: "automedia", version: "0.0.1", pid: process.pid, ...rest };
}

async function engineTools(port: number) {
  const response = await fetch(`http://127.0.0.1:${port}/mcp`, {
    method: "POST",
    headers: { accept: "application/json, text/event-stream", "content-type": "application/json" },
    body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "tools/list" }),
  });
  const event = (await response.text()).split("\n").find((line) => line.startsWith("data: "));
  return parseReply(event?.slice("data: ".length) ?? "").result;
}

if (process.env.AUTOMEDIA_TEST_COMMANDS === "all") {
  it("has every command built", () => {
    expect(commands.filter((command) => !command.ready)).toEqual([]);
  });
}

describe.each(commands)("the $name command", ({ file, first, ready }) => {
  const agents: ChildProcess[] = [];
  const ports: number[] = [];
  const folders: string[] = [];
  const servers: http.Server[] = [];

  afterEach(async () => {
    for (const agent of agents.splice(0)) agent.kill();
    for (const server of servers.splice(0)) server.close();
    for (const port of ports.splice(0)) run("stop", "--port", String(port));
    for (const folder of folders.splice(0)) await rm(folder, { recursive: true, force: true });
  }, 30_000);

  function run(...args: string[]) {
    const { status, stdout, stderr } = spawnSync(file, [...first, ...args], { encoding: "utf8" });
    return { status, stdout, stderr };
  }

  async function listen(handler: http.RequestListener): Promise<number> {
    const server = http.createServer(handler);
    servers.push(server);
    await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
    // SAFETY: a TCP listener reports AddressInfo; the string form is for pipes.
    return (server.address() as AddressInfo).port;
  }

  async function place() {
    const folder = await realpath(await mkdtemp(path.join(os.tmpdir(), "automedia-command-é ")));
    const port = await findFreePort();
    folders.push(folder);
    ports.push(port);
    return { folder, port, library: path.join(folder, "library") };
  }

  function connect(port: number, library: string, cwd = process.cwd()) {
    const { process: agent, ...rest } = startAgent(
      file,
      [...first, "mcp", "--port", String(port), "--library", library],
      cwd,
    );
    agents.push(agent);
    const call = async (name: string, input: Params = {}) => {
      const { result } = await rest.ask("tools/call", { name, arguments: input });
      return { failed: result?.["isError"] === true, data: result?.["structuredContent"] };
    };
    return { agent, call, ...rest };
  }

  it.runIf(ready)("prints its version and help, and refuses what it doesn't know", () => {
    expect(run("--version")).toMatchObject({ status: 0, stdout: expect.stringMatching(/^\d+\./) });
    expect(run("--help").stdout).toContain("Usage: automedia <command>");
    expect(run()).toEqual(run("-h"));
    expect(run("frob")).toMatchObject({ status: 2, stdout: "" });
    expect(run("status", "--port")).toMatchObject({
      status: 1,
      stderr: "automedia: Option '--port <value>' argument missing\n",
    });
    expect(run("daemon", "--export-slots", "1.5")).toMatchObject({
      status: 1,
      stderr: "automedia: --export-slots must be a whole number of at least 1\n",
    });
  });

  it.runIf(ready)("introduces itself and lists the tools without an engine", async () => {
    const { port, library } = await place();
    const { agent, ask } = connect(port, library);
    const hello = async (protocolVersion: string) =>
      (await ask("initialize", { ...client, protocolVersion })).result;

    expect(await hello("2025-06-18")).toMatchObject({
      protocolVersion: "2025-06-18",
      serverInfo: { name: "automedia", version: run("--version").stdout.trim() },
    });
    expect(await hello("1999-01-01")).toMatchObject({ protocolVersion: "2025-11-25" });
    expect((await ask("tools/list")).result).toHaveProperty("tools.length", 35);
    expect((await ask("ping")).result).toEqual({});
    expect((await ask("nope")).error).toEqual({ code: -32601, message: "Method not found" });
    expect(await readHealth(port)).toBeUndefined();
    const none = { status: 0, stdout: `no engine on port ${port}\n`, stderr: "" };
    expect(run("status", "--port", String(port))).toEqual(none);
    expect(run("stop", "--port", String(port))).toEqual(none);

    const closed = new Promise((resolve) => agent.once("exit", resolve));
    agent.stdin.end();
    expect(await closed).toBe(0);
  });

  it.runIf(ready)(
    "starts one engine for calls that come at once",
    async () => {
      const { port, library, folder } = await place();
      const { ask, call } = connect(port, library, folder);

      const made = await Promise.all(
        ["a", "b", "ç\u2028"].map((name) => call("create_composition", { name })),
      );
      expect(made.map(({ data }) => data)).toMatchObject([
        { name: "a" },
        { name: "b" },
        { name: "ç\u2028" },
      ]);
      const health = await readHealth(port);
      expect(health).toMatchObject({ library, busy: false });
      expect(JSON.parse(run("status", "--port", String(port)).stdout)).toEqual(health);

      // What it said about the tools is what the engine says.
      expect((await ask("tools/list")).result).toEqual(await engineTools(port));
      expect(await call("get_composition", { compositionId: "missing" })).toEqual({
        failed: true,
        data: { code: "not_found", message: "composition missing does not exist" },
      });
      expect((await ask("tools/call", { name: "nope" })).error).toEqual({
        code: -32602,
        message: "Tool nope not found",
      });
      // A relative path starts where the agent is.
      const { compositionId } = v.parse(v.object({ compositionId: v.string() }), made[0]?.data);
      const saved = await call("save_project", { compositionId, path: "saved/a.automedia" });
      const archive = path.join(folder, "saved", "a.automedia");
      expect(saved.data).toEqual({ path: archive });
      const copy = await call("import_project", { path: "saved/a.automedia" });
      const copyId = v.parse(
        v.object({ composition: v.object({ compositionId: v.string() }) }),
        copy.data,
      ).composition.compositionId;
      expect(copyId).not.toBe(compositionId);
      const replaced = await call("import_project", { path: archive, compositionId: copyId });
      expect(replaced.data).toMatchObject({
        composition: { compositionId: copyId },
        backupPath: expect.any(String),
      });
      const imported = run(
        "import",
        archive,
        "--id",
        copyId,
        "--port",
        String(port),
        "--library",
        library,
      );
      expect(imported.status, imported.stderr).toBe(0);
      expect(JSON.parse(imported.stdout)).toMatchObject({
        composition: { id: copyId },
        backupPath: expect.any(String),
      });

      expect(run("stop", "--port", String(port))).toEqual({
        status: 0,
        stdout: `stopped engine ${health?.version} (pid ${health?.pid})\n`,
        stderr: "",
      });
      // The next call finds it gone and starts another.
      expect((await call("get_composition", { compositionId })).data).toMatchObject({ name: "a" });
      expect((await readHealth(port))?.pid).not.toBe(health?.pid);
    },
    60_000,
  );

  it.runIf(ready)(
    "refuses an engine with another library",
    async () => {
      const { port, library, folder } = await place();
      await connect(port, library).call("list_compositions");

      const other = path.join(folder, "other");
      expect(await connect(port, other).call("list_compositions")).toEqual({
        failed: true,
        data: {
          code: "library_mismatch",
          message: `the engine on port ${port} serves ${library}, not ${other}; pass another --port to run a second engine`,
        },
      });
    },
    60_000,
  );

  it.runIf(ready)("refuses a port that something else has", async () => {
    const { library } = await place();
    const port = await listen((_request, response) => response.end("hello"));
    const message = `port ${port} is in use by something other than Automedia`;

    expect(await connect(port, library).call("list_compositions")).toEqual({
      failed: true,
      data: { code: "port_in_use", message },
    });
    // Not run(), which would hold up the server this asks.
    const status = spawn(file, [...first, "status", "--port", String(port)]);
    const code = new Promise((resolve) => status.once("exit", resolve));
    expect(await text(status.stderr)).toBe(`automedia: ${message}\n`);
    expect(await code).toBe(1);
  });

  it.runIf(ready)(
    "leaves an old engine alone while it is busy, and drops cancelled calls",
    async () => {
      const { library } = await place();
      let calls = 0;
      const port = await listen((request, response) => {
        if (request.url === "/health") {
          response.end(JSON.stringify(old({ library, busy: true })));
          return;
        }
        calls += 1;
        setTimeout(() => response.writeHead(500).end("{}"), 200);
      });
      const { agent, ask, notify } = connect(port, library);
      let warnings = "";
      agent.stderr.on("data", (chunk: Buffer) => (warnings += chunk.toString()));
      let answered = false;
      void ask("tools/call", { name: "list_compositions", arguments: {} }).then(
        () => (answered = true),
      );
      await expect.poll(() => calls, { timeout: 30_000 }).toBe(1);
      notify({ method: "notifications/cancelled", params: { requestId: 1 } });
      await new Promise((resolve) => setTimeout(resolve, 600));

      expect((await ask("ping")).result).toEqual({});
      expect(answered).toBe(false);
      expect(warnings).toContain(
        "engine 0.0.1 is out of date but busy, so this client is using it",
      );
    },
  );

  it.runIf(ready)(
    "replaces an old engine that is idle",
    async () => {
      const { port, library } = await place();
      const script = `const health = { ...${JSON.stringify(old({ library, busy: false }))}, pid: process.pid };
      require("node:http").createServer((_, r) => r.end(JSON.stringify(health))).listen(${port}, "127.0.0.1");`;
      const idle = spawn(process.execPath, ["-e", script]);
      const gone = new Promise((resolve) => idle.once("exit", resolve));
      await expect.poll(() => readHealth(port), { timeout: 30_000 }).toBeDefined();

      expect((await connect(port, library).call("list_compositions")).failed).toBe(false);
      await gone;
      expect((await readHealth(port))?.version).toBe(run("--version").stdout.trim());
    },
    60_000,
  );
});
