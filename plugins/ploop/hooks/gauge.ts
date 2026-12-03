import type { EngineInterface, Register, TurnStepResult } from 'claude-code'

// The engine's own figures, read where the engine makes them: after each
// request of an armed loop's agent, its context is held against the size at
// which the engine will compact it, and once it comes within the margin the
// mark the hooks brief on is left (decision 28).  This surface is early
// access and may change between releases: whatever it stops giving leaves no
// mark, and the hooks' own reading of the transcript carries on alone.
const MARGIN = 60_000

let mainModel: string | undefined
let data: string | undefined

const near = async (
  $: EngineInterface,
  agentId: string | undefined,
  usage: TurnStepResult['usage'],
) => {
  if (!usage) return
  if (agentId === undefined) mainModel = usage.model
  else if (usage.model !== mainModel) return
  data ??= (await $.process.hookEnv()).CLAUDE_PLUGIN_DATA
  const session = `${data}/${await $.session.id()}`
  if (!(await $.fs.exists(`${session}_active`))) return
  const tokens =
    usage.input_tokens +
    (usage.cache_creation_input_tokens ?? 0) +
    (usage.cache_read_input_tokens ?? 0) +
    usage.output_tokens
  const { context } = await $.session.usage({ breakdown: 'summary' })
  const threshold = context.breakdown?.autoCompactThreshold ?? 0
  if (!(threshold > MARGIN && tokens >= threshold - MARGIN)) return
  const agent = (agentId ?? '').replace(/[^A-Za-z0-9_-]/g, '_') || 'main'
  await $.fs.write(`${session}_compacting_${agent}`, '')
}

export const register: Register = on => {
  on('turn.step', async function* ($, e, next) {
    const response = yield* next(e)
    try {
      await near($, e.agentId, response.usage)
    } catch {}
    return response
  })
}
