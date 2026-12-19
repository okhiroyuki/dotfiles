// V2 plugin: registers qmd_vsearch / qmd_search custom tools (tobi/qmd CLI).

import { Plugin } from "@opencode/plugin"
import { spawnText } from "./lib/spawn.ts"

type QmdArgs = {
  query: string
  top_k?: number
  collection?: string
}

async function runQmd(args: string[]) {
  let res = await spawnText(["qmd", ...args], {})
  const out = res.stderr ? `${res.stdout}\n# stderr\n${res.stderr}` : res.stdout
  return res.code === 0 ? out : `${out}\n# exit code: ${res.code}`
}

function qmdProperties() {
  return {
    query: {
      type: "string",
      description: "Search query. Natural language (Japanese OK) for vsearch; keywords for search",
    },
    top_k: { type: "integer", minimum: 1, description: "Number of results (default 5)" },
    collection: {
      type: "string",
      description: "Collection name to restrict the search (e.g. wiki)",
    },
  }
}

export default Plugin.define({
  id: "qmd",
  async setup(ctx) {
    await ctx.tool.transform((editor) => {
      editor.add({
        name: "qmd_vsearch",
        description:
          "Semantic vector search via the qmd CLI (Qwen3-Embedding-0.6B, local GGUF). Runs embedding-only mode (`query 'vec: …' --no-rerank`): no query-expansion or reranking model is loaded, ~0.7s per call. Best for Japanese natural-language queries. Results carry paths like qmd://wiki/<relpath>; map them to the llm-wiki root's <relpath> (the root is configured in ~/.config/llm-wiki/config.toml) and read the page with `llm-wiki read`. `llm-wiki search` already uses this mode by default (falling back to semble); call this tool directly only when you need raw qmd output.",
        input: {
          type: "object",
          properties: qmdProperties(),
          required: ["query"],
          additionalProperties: false,
        },
        async execute(input) {
          const args = input as QmdArgs
          const argv = ["query", `vec: ${args.query}`, "--no-rerank", "--json"]
          if (args.top_k != null) argv.push("-n", String(args.top_k))
          if (args.collection) argv.push("-c", args.collection)
          return { content: await runQmd(argv) }
        },
      })

      editor.add({
        name: "qmd_search",
        description:
          "Keyword (BM25/FTS) search via the qmd CLI. No embedding model is loaded. Works well for short Japanese keywords and English terms, but weak for particles-included sentences. Results carry paths like qmd://wiki/<relpath>.",
        input: {
          type: "object",
          properties: qmdProperties(),
          required: ["query"],
          additionalProperties: false,
        },
        async execute(input) {
          const args = input as QmdArgs
          const argv = ["search", args.query, "--json"]
          if (args.top_k != null) argv.push("-n", String(args.top_k))
          if (args.collection) argv.push("-c", args.collection)
          return { content: await runQmd(argv) }
        },
      })
    })
  },
})
