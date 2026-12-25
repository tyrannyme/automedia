import { writeFileSync } from "node:fs";
import {
  InMemoryTransport,
  SUPPORTED_PROTOCOL_VERSIONS,
  type JSONRPCMessage,
  type JSONRPCRequest,
} from "@modelcontextprotocol/server";
import { createMcpServer } from "../engine/mcp.ts";
import { engineVersion } from "../engine/version.ts";
import { usage } from "./options.ts";

/**
 * Writes automedia.json, which the Blood command in command/ reads: what an
 * MCP client is told before it calls a tool. It comes from the engine's own
 * MCP server, so the tools are described in one place, src/engine/mcp.ts.
 */
async function main(file: string): Promise<void> {
  const [client, transport] = InMemoryTransport.createLinkedPair();
  const replies = new Map<string | number, JSONRPCMessage>();
  // oxlint-disable-next-line unicorn/prefer-add-event-listener -- a transport is not an EventTarget.
  client.onmessage = (message) => {
    if ("id" in message && message.id !== undefined) replies.set(message.id, message);
  };
  await client.start();
  await createMcpServer(() => {
    throw new Error("the manifest calls no tools");
  }).connect(transport);

  const ask = async (method: string, params: JSONRPCRequest["params"]) => {
    await client.send({ jsonrpc: "2.0", id: method, method, params });
    for (let turn = 0; turn < 1000; turn += 1) {
      const reply = replies.get(method);
      if (reply && "result" in reply) return reply.result;
      await new Promise((resolve) => setImmediate(resolve));
    }
    throw new Error(`no answer to ${method}`);
  };
  const { capabilities, serverInfo } = await ask("initialize", {
    protocolVersion: SUPPORTED_PROTOCOL_VERSIONS[0],
    capabilities: {},
    clientInfo: { name: "manifest", version: engineVersion },
  });
  const manifest = {
    version: engineVersion,
    usage,
    // Newest first. An unknown version is answered with the first.
    protocolVersions: SUPPORTED_PROTOCOL_VERSIONS,
    capabilities,
    serverInfo,
    tools: await ask("tools/list", {}),
  };
  writeFileSync(file, JSON.stringify(manifest));
}

void main(process.argv[2] ?? "cli/automedia.json");
