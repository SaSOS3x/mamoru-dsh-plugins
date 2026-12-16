import { createProvider, skillsDirectory } from "./provider.js";

/**
 * Cordis plugin of the `mcp` component: the local guide skill of the Mamoru MCP
 * mode. The skill bodies and domain tools themselves come from the `mamoru` MCP
 * server (mamoru-qwen-plugins/server/main.py), mounted by the same preset.
 */

const name = "mamoru-mcp-guide";

const inject = ["skills"];

function apply(ctx) {
	ctx.skills.registerProvider(() => createProvider("mamoru-mcp", skillsDirectory("mcp")));
}

export { apply, inject, name };
