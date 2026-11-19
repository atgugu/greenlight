export const meta = {
  name: 'greenlight-scout',
  description: 'Hunt for opportunities in six kinds of real demand signal, in parallel; code drops candidates whose quotes it cannot find',
  whenToUse: 'Called by /greenlight:scout with args {root, home, theme?, hunters?}. Do not call without root and home.',
  phases: [{ title: 'Hunt', detail: 'one hunter per signal type; each submits candidates that gl verifies, de-duplicates and stores' }],
}

const a = (typeof args === 'string') ? JSON.parse(args) : (args || {})
if (!a.root || !a.home) {
  log('scout.js needs args {root, home}; nothing was dispatched')
  return { started: false, reason: 'missing-args' }
}
const TYPES = (Array.isArray(a.hunters) && a.hunters.length) ? a.hunters
  : ['complaints', 'regulation', 'tenders', 'price_rise', 'platform_change', 'manual_work']
const GLCMD = `python3 ${a.root}/gl.py --home ${a.home}`
const WORK = `${a.home}/scout/work`
const REPLY = {
  type: 'object',
  properties: { hunter: { type: 'string' }, kept: { type: 'number' }, dropped_no_verified_quote: { type: 'number' }, note: { type: 'string' } },
  required: ['hunter', 'kept'],
}

phase('Hunt')
const out = await parallel(TYPES.map((t) => () => agent(
  `You are a "${t}" hunter in a greenlight scouting run.
1. Read ${a.root}/roles/hunter.md and follow it. Substitute {GLCMD} = ${GLCMD}   {TYPE} = ${t}   {WORK} = ${WORK}
   (create ${WORK} first if it does not exist).
2. Theme or industry to focus on (may be empty = anywhere in the EU): ${a.theme ? JSON.stringify(a.theme) : '(none)'}
3. Finish with ${GLCMD} scout-submit ${t} ${WORK}/hunter-${t}.json , at most twice (fix and resubmit only if it errors).
Your final reply is data only: hunter, kept (the count scout-submit reports), dropped_no_verified_quote, one short note.`,
  { label: `hunt:${t}`, phase: 'Hunt', schema: REPLY, model: 'sonnet', effort: 'high' })))
const done = out.filter(Boolean)
const missing = TYPES.filter((t) => !done.some((d) => d.hunter === t))
if (missing.length) log(`no result from: ${missing.join(', ')}`)
return { hunters: done, missing }
