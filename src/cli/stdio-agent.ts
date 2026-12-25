import { spawn, type ChildProcessWithoutNullStreams } from "node:child_process";
import path from "node:path";
import type { JSONRPCNotification, JSONRPCRequest } from "@modelcontextprotocol/server";
import * as v from "valibot";

/** For tests: `automedia mcp` with an agent's end of the conversation. */

const suffix = process.platform === "win32" ? ".exe" : "";
/** Where `blood build` in command/ puts the native command, beside the engine. */
export const nativeCommand = path.resolve(
  `cli/automedia-${process.platform}-${process.arch}${suffix}`,
);

const replySchema = v.object({
  id: v.union([v.number(), v.string()]),
  result: v.optional(v.looseObject({})),
  error: v.optional(v.object({ code: v.number(), message: v.string() })),
});
export type Reply = v.InferOutput<typeof replySchema>;
export type Params = JSONRPCRequest["params"];

export function parseReply(line: string): Reply {
  return v.parse(replySchema, JSON.parse(line));
}

export type StdioAgent = {
  process: ChildProcessWithoutNullStreams;
  /** The next request gets id 1, the one after it 2, and so on. */
  ask: (method: string, params?: Params) => Promise<Reply>;
  notify: (message: Omit<JSONRPCNotification, "jsonrpc">) => void;
};

export function startAgent(file: string, args: string[], cwd = process.cwd()): StdioAgent {
  const agent = spawn(file, args, { cwd });
  const waiting = new Map<Reply["id"], (reply: Reply) => void>();
  let unread = "";
  // Not readline, which also ends a line at U+2028.
  agent.stdout.setEncoding("utf8").on("data", (chunk: string) => {
    const lines = (unread + chunk).split("\n");
    unread = lines.pop() ?? "";
    for (const line of lines) {
      const reply = parseReply(line);
      waiting.get(reply.id)?.(reply);
    }
  });
  let last = 0;
  return {
    process: agent,
    ask: (method, params = {}) => {
      const id = ++last;
      return new Promise((resolve) => {
        waiting.set(id, resolve);
        agent.stdin.write(`${JSON.stringify({ jsonrpc: "2.0", id, method, params })}\n`);
      });
    },
    notify: (message) => {
      agent.stdin.write(`${JSON.stringify({ jsonrpc: "2.0", ...message })}\n`);
    },
  };
}
