// V2 plugin: registers the `ntfy` custom tool (ntfy.sh push notification).
// Sends a push notification to the subscribed phone via ntfy.sh.
// The topic is a bearer credential: read from ~/.config/opencode/env/ntfy-topic
// (untracked local file) or the NTFY_TOPIC env var. Never hardcode it here.

import { Plugin } from "@opencode/plugin"
import { homedir } from "node:os"

const TOPIC_FILE = `${homedir()}/.config/opencode/env/ntfy-topic`
const NTFY_BASE = "https://ntfy.sh"

async function readTopic(): Promise<string | undefined> {
  if (process.env.NTFY_TOPIC) return process.env.NTFY_TOPIC.trim()
  try {
    const file = Bun.file(TOPIC_FILE)
    if (await file.exists()) {
      const topic = (await file.text()).trim()
      if (topic) return topic
    }
  } catch {}
  return undefined
}

export default Plugin.define({
  id: "ntfy",
  async setup(ctx) {
    await ctx.tool.transform((editor) => {
      editor.add({
        name: "ntfy",
        description:
          "Send a push notification to the user's phone via ntfy.sh. Use only when the user asks to notify their phone (e.g. 'スマホに通知して'). Keep the message short (one line).",
        input: {
          type: "object",
          properties: {
            message: {
              type: "string",
              description: "Notification body (single short line)",
            },
            title: {
              type: "string",
              description: "Optional notification title",
            },
            priority: {
              type: "string",
              description:
                "Optional priority: min, low, default, high, urgent. Use default unless asked",
            },
          },
          required: ["message"],
          additionalProperties: false,
        },
        async execute(input) {
          const args = input as { message: string; title?: string; priority?: string }
          const topic = await readTopic()
          if (!topic) {
            return {
              content: `トピックが未設定です。${TOPIC_FILE} に ntfy.sh のトピック名を書いてください。`,
            }
          }
          const headers: Record<string, string> = {}
          if (args.title) headers["Title"] = args.title
          if (args.priority) headers["Priority"] = args.priority
          const res = await fetch(`${NTFY_BASE}/${topic}`, {
            method: "POST",
            body: args.message,
            headers,
          })
          if (!res.ok) {
            return { content: `ntfy送信失敗: HTTP ${res.status}` }
          }
          return { content: "ntfy通知を送信しました" }
        },
      })
    })
  },
})
