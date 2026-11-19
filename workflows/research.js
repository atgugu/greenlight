export const meta = {
  name: 'greenlight-research',
  description: 'Run greenlight research roles in parallel; each agent submits evidence that gl checks and records',
  whenToUse: 'Called by /greenlight:audit with args {slug, roles, root, home}. Do not call without those args.',
  phases: [{ title: 'Research', detail: 'one agent per role; each reads the role files, researches, and runs gl submit' }],
}

const a = (typeof args === 'string') ? JSON.parse(args) : (args || {})
if (!a.slug || !Array.isArray(a.roles) || !a.root || !a.home) {
  log('research.js needs args {slug, roles, root, home}; nothing was dispatched')
  return { started: false, reason: 'missing-args' }
}
const GLCMD = `python3 ${a.root}/gl.py --home ${a.home}`
const WORK = `${a.home}/ideas/${a.slug}/work`
const RESULT = {
  type: 'object',
  properties: {
    role: { type: 'string' },
    status: { type: 'string', description: 'ok or needs_fix, exactly as gl submit reported it' },
    violations: { type: 'number' },
    note: { type: 'string', description: 'one short line' },
  },
  required: ['role', 'status', 'violations'],
}

const prompt = (role) => `You are the "${role}" role of a greenlight evidence pipeline.

1. Read ${a.root}/roles/CONTRACT.md and ${a.root}/roles/${role}.md and follow them exactly.
2. Substitute: {GLCMD} = ${GLCMD}   {SLUG} = ${a.slug}   {ROLE} = ${role}   {WORK} = ${WORK}
   (create the directory ${WORK} first if it does not exist).
3. Your first command is: ${GLCMD} brief ${a.slug} ${role}
4. Finish by running ${GLCMD} submit ${a.slug} ${role} ${WORK}/${role}.json until it reports ok, at most three submissions in total.
Your final reply is data only: role, the status the last submit reported, its violation_count, and one short note.`

phase('Research')
const results = await parallel(a.roles.map((role) => () =>
  agent(prompt(role), { label: `research:${role}`, phase: 'Research', schema: RESULT, model: 'sonnet', effort: 'high' })))
const done = results.filter(Boolean)
const missing = a.roles.filter((r) => !done.some((d) => d.role === r))
if (missing.length) log(`no result from: ${missing.join(', ')}`)
return { results: done, missing }
