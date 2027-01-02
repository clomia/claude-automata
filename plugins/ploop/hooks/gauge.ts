import type { EngineInterface, Register, TurnStepResult } from 'claude-code'

// What only the engine knows, read where the engine knows it.  Marks in an
// armed loop, for the hooks to judge by: an agent's context came within the
// margin of the size at which the engine will compact it (decision 28), how
// full the main agent's is once that is worth a quiet point (decision 31), and
// that the main agent sent a request since its last stop (decision 30).  And
// the acts only the engine offers: the compaction the main agent called for, as
// its turn ends (decision 31), and the turn a wake was denied (decision 19).
// This surface is early access and may change between releases: whatever it
// stops giving leaves no mark, and the hooks carry on alone.  A plugin has one
// hooks module — a second entry in hooks.json keeps the whole plugin from
// loading.
const MARGIN = 60_000
const FULL = 0.7
const HELD = 'What reached you since your last turn is still unanswered. Take it up.'

let mainModel: string | undefined
let data: string | undefined
let compacting = false
let requests = 0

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
  if (agentId === undefined) {
    const full = `${session}_full`
    const share = threshold > 0 ? tokens / threshold : 0
    if (share >= FULL) await $.fs.write(full, `${Math.round(100 * share)}`)
    else if (await $.fs.exists(full)) await $.fs.remove(full)
  }
  if (!(threshold > MARGIN && tokens >= threshold - MARGIN)) return
  const agent = (agentId ?? '').replace(/[^A-Za-z0-9_-]/g, '_') || 'main'
  await $.fs.write(`${session}_compacting_${agent}`, '')
}

const underWay = async ($: EngineInterface, agentId: string | undefined, index: number) => {
  if (agentId !== undefined) return
  requests += 1
  const session = await armed($)
  if (!session) return
  await $.fs.write(`${session}_turn`, '')
  const call = `${session}_compact`
  if (index === 0 && (await $.fs.exists(call))) await $.fs.remove(call)
}

// No stop takes away the mark of a turn the API failed.  The engine opens the
// next turn only after this; StopFailure's hook may end later than that turn's
// first request, and would take its mark (decision 30).
const failed = async ($: EngineInterface) => {
  const session = await armed($)
  if (session) await $.fs.remove(`${session}_turn`)
}

// While Claude Code believes that a usage limit stands it writes a wake into the
// conversation and opens no turn, so no end of a turn would leave a timer.  A
// plugin's prompt is not held, and is refused inside this event.
const insist = async ($: EngineInterface, before: number) => {
  const session = await armed($)
  const woken = `${session}_woken`
  if (!session || !(await $.fs.exists(woken))) return
  await $.fs.remove(woken)
  $.clock.after(3000, () => {
    if (requests === before) $.prompt.submit({ text: HELD }).catch(() => {})
  })
}

// One turn's end can be told twice, and the second must not compact again: the
// flag is read and set with nothing awaited in between.
const compact = async ($: EngineInterface) => {
  const session = await armed($)
  const call = `${session}_compact`
  if (!session || !(await $.fs.exists(call)) || (await $.fs.read(call)) !== 'due') return
  if (compacting) return
  compacting = true
  try {
    await $.session.compact()
  } finally {
    compacting = false
  }
}

export const register: Register = on => {
  on('turn.step', async function* ($, e, next) {
    try {
      await underWay($, e.agentId, e.index)
    } catch {}
    const response = yield* next(e)
    try {
      await near($, e.agentId, response.usage)
    } catch {}
    return response
  })
  on('prompt.submit', async ($, e, next) => {
    const before = requests
    const result = await next(e)
    await insist($, before).catch(() => {})
    return result
  })
  on('turn.complete', async ($, e, next) => {
    const result = await next(e)
    if (e.agentId !== undefined) return result
    if (e.reason === 'answer') compact($).catch(() => {})
    else if (e.reason !== 'aborted') await failed($).catch(() => {})
    return result
  })
}
