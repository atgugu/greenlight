export const meta = {
  name: 'greenlight-judge',
  description: 'Red team first, then a blind support check of every verified claim (red-team claims included) by a second model',
  whenToUse: 'Called by /greenlight:audit with args {slug, root, home, claimCount, redteam}. Do not call without those args.',
  phases: [
    { title: 'Red team', detail: 'one agent tries to refute the idea with new evidence' },
    { title: 'Support check', detail: 'independent reviewers re-read each quote in context; they can only downgrade' },
  ],
}

const a = (typeof args === 'string') ? JSON.parse(args) : (args || {})
if (!a.slug || !a.root || !a.home) {
  log('judge.js needs args {slug, root, home}; nothing was dispatched')
  return { started: false, reason: 'missing-args' }
}
const GLCMD = `python3 ${a.root}/gl.py --home ${a.home}`
const WORK = `${a.home}/ideas/${a.slug}/work`
const CHUNK = 8
const REPLY = {
  type: 'object',
  properties: { status: { type: 'string' }, violations: { type: 'number' }, note: { type: 'string' } },
  required: ['status'],
}

let red = null
if (a.redteam) {
  phase('Red team')
  red = await agent(
    `You are the "redteam" role of a greenlight evidence pipeline.
1. Read ${a.root}/roles/CONTRACT.md and ${a.root}/roles/redteam.md and follow them exactly.
2. Substitute: {GLCMD} = ${GLCMD}   {SLUG} = ${a.slug}   {ROLE} = redteam   {WORK} = ${WORK}
3. First command: ${GLCMD} brief ${a.slug} redteam   (and read ${a.home}/ideas/${a.slug}/analysis/*.md)
4. Finish with ${GLCMD} submit ${a.slug} redteam ${WORK}/redteam.json until it reports ok, at most three submissions.
Final reply is data only: status, violation_count, one short note.`,
    { label: 'redteam', phase: 'Red team', schema: REPLY, effort: 'high' })
}

// Support check runs AFTER the red team so its claims are reviewed too. The count is an upper bound
// (all checkable claims plus headroom for the red team's own). Slices are stable shards of the full claim list,
// filtered to pending inside the shard, so reviewers recording verdicts cannot shift each other's work.
const upper = (a.claimCount || 0) + (a.redteam ? 16 : 0)
const chunks = []
for (let off = 0; off < upper; off += CHUNK) chunks.push(off)

phase('Support check')
// The reviewers run on a different, stronger model than the researchers (Sonnet), and see only claims.
const reviews = await parallel(chunks.map((off, i) => () => agent(
  `You are an independent reviewer in a greenlight evidence pipeline.
Read ${a.root}/roles/support-check.md and follow it. Substitute {GLCMD} = ${GLCMD}  {SLUG} = ${a.slug}  {WORK} = ${WORK}.
Your slice: instead of the plain \`claims --pending\` command, run \`${GLCMD} claims ${a.slug} --pending --shard ${i} --of ${chunks.length}\`.
If that prints an empty list [], there is nothing for you: reply "empty" and stop.
Otherwise write your verdicts to ${WORK}/support-${i}.json (not support.json) and record them with
${GLCMD} support ${a.slug} ${WORK}/support-${i}.json . Reply with one short line of counts.`,
  { label: `support:shard-${i}`, phase: 'Support check', schema: REPLY, model: 'opus', effort: 'medium' })))
const supportDone = reviews.filter(Boolean).length
if (supportDone < chunks.length) log(`support check: ${chunks.length - supportDone} slice(s) returned nothing`)

return { supportSlices: chunks.length, supportDone, redteam: red }
