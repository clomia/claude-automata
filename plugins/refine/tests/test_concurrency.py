"""refine workflow의 동시성 계약 — 실제 script를 stub runtime 위에서 재생해 잰다.

영역 6개·계획 3개짜리 run을 돌린다: 한 stage의 독립 agent는 넷까지만 겹치고, 비판 하나가
죽어도 run은 끝까지 가며, Apply는 실행 순서대로 하나씩 돈다.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

WORKFLOWS = sorted((Path(__file__).parents[1] / "skills").glob("*/workflow.js"))
PLANS = ["1-a", "2-b", "3-c"]

REPLAY = r"""
const fs = require('fs')
const source = fs.readFileSync(process.argv[2], 'utf8').replace('export const meta', 'const meta')
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor

const REGIONS = [1, 2, 3, 4, 5, 6].map((n) => ({ name: `r${n}`, scope: `scope ${n}` }))
const PLANS = JSON.parse(process.argv[3])
const FAILING = 'critique:r2'

const respond = (label) => {
  if (/^(map|census):/.test(label)) return { regions: REGIONS }
  if (/^(identify|verify):.*#1$/.test(label))
    return { antipatterns: [{ title: 't' }], findings: [{ title: 't', kind: 'mismatch' }], total: 1 }
  if (/^(identify|verify):/.test(label)) return { antipatterns: [], findings: [], total: 1 }
  if (/^consensus:/.test(label)) return { count: 3, titles: ['t'], codeDefects: [] }
  if (label === 'plan') return { plans: PLANS.map((name) => ({ name })) }
  if (label === 'refine') return { executionOrder: PLANS }
  if (/^apply:/.test(label)) return { status: 'done', testsPassed: true }
  if (label === 'final-review') return { ok: true, codeFindings: [] }
  return 'ok'
}

let running = 0
let applying = 0
const seen = { peak: 0, peakDuringApply: 0, applyOrder: [], finished: [] }
const agent = async (prompt, opts = {}) => {
  const label = opts.label ?? ''
  const isApply = label.startsWith('apply:')
  running += 1
  if (isApply) {
    applying += 1
    seen.applyOrder.push(label.slice('apply:'.length))
  }
  seen.peak = Math.max(seen.peak, running)
  if (applying) seen.peakDuringApply = Math.max(seen.peakDuringApply, running)
  try {
    await new Promise((resolve) => setTimeout(resolve, 3))
    if (label === FAILING) throw new Error('agent died')
    seen.finished.push(label)
    return respond(label)
  } finally {
    running -= 1
    if (isApply) applying -= 1
  }
}
const settle = (thunk) => Promise.resolve().then(thunk).catch(() => null)
const parallel = (thunks) => Promise.all(thunks.map(settle))
const pipeline = (items, ...stages) =>
  Promise.all(
    items.map((item, index) =>
      settle(async () => {
        let value = item
        for (const stage of stages) value = await stage(value, item, index)
        return value
      }),
    ),
  )
const args = {
  focusArea: '',
  projectDir: '/project',
  agoraPath: '/agora',
  repomixCmd: 'repomix',
  principlesPath: '/skill/principles.md',
  conventionPath: '',
}
const budget = { total: null, spent: () => 0, remaining: () => Infinity }
const names = ['agent', 'parallel', 'pipeline', 'phase', 'log', 'args', 'budget', 'workflow']
const run = new AsyncFunction(...names, source)
run(agent, parallel, pipeline, () => {}, () => {}, args, budget, async () => null).then((result) => {
  process.stdout.write(JSON.stringify({ ...seen, result }))
})
"""


@pytest.fixture(scope="module", params=WORKFLOWS, ids=lambda path: path.parent.name)
def replay(request, tmp_path_factory):
    node = shutil.which("node")
    assert node, "node is required to replay the workflow scripts"
    harness = tmp_path_factory.mktemp("replay") / "replay.cjs"
    harness.write_text(REPLAY, encoding="utf-8")
    done = subprocess.run(
        [node, str(harness), str(request.param), json.dumps(PLANS)],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def test_independent_agents_overlap_four_at_a_time(replay):
    assert replay["peak"] == 4


def test_a_dead_agent_stops_neither_its_stage_nor_the_run(replay):
    critiques = {label for label in replay["finished"] if label.startswith("critique:")}
    assert critiques == {f"critique:r{n}" for n in (1, 3, 4, 5, 6)}
    assert replay["result"]["status"] == "done"


def test_plans_apply_one_at_a_time_in_order(replay):
    assert replay["peakDuringApply"] == 1
    assert replay["applyOrder"] == PLANS
