import type { EngineInterface, PromptSubmitInput, Register, TurnStepResult } from 'claude-code'

// What only the engine knows, read where the engine knows it.  Two marks in an
// armed loop, both for the hooks to judge by: an agent's context came within
// the margin of the size at which the engine will compact it (decision 28),
// and the latest turn is one a person's words opened or joined (decision 30).
// This surface is early access and may change between releases: whatever it
// stops giving leaves no mark, and the hooks carry on alone.  A plugin has one
// hooks module — a second entry in hooks.json keeps the whole plugin from
// loading.
const MARGIN = 60_000
const PERSON = ['composer', 'bridge']

let mainModel: string | undefined
let data: string | undefined

// The path its marks begin with, while the session's loop is armed.
const armed = async ($: EngineInterface) => {
  data ??= (await $.process.hookEnv()).CLAUDE_PLUGIN_DATA
  const session = `${data}/${await $.session.id()}`
  return (await $.fs.exists(`${session}_active`)) ? session : undefined
}

const near = async (
  $: EngineInterface,
  agentId: string | undefined,
  usage: TurnStepResult['usage'],
) => {
  if (!usage) return
  if (agentId === undefined) mainModel = usage.model
  else if (usage.model !== mainModel) return
  const session = await armed($)
  if (!session) return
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

// A command of the loop's own is an act on the loop, not talk; a delivery into
// a running turn (turnId) leaves the turn whose it was.
const spoken = async ($: EngineInterface, e: PromptSubmitInput) => {
  const session = await armed($)
  if (!session) return
  const mark = `${session}_spoken`
  if (PERSON.includes(e.origin.kind) && !e.command?.name.startsWith('ploop:')) {
    await $.fs.write(mark, '')
  } else if (!e.turnId && (await $.fs.exists(mark))) {
    await $.fs.remove(mark)
  }
}

export const register: Register = on => {
  on('turn.step', async function* ($, e, next) {
    const response = yield* next(e)
    try {
      await near($, e.agentId, response.usage)
    } catch {}
    return response
  })
  on('prompt.submit', async ($, e, next) => {
    try {
      await spoken($, e)
    } catch {}
    return next(e)
  })
}
