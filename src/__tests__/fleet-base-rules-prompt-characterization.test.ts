// The creation prompt of a sub-agent's CLAUDE.md, pinned byte for byte (MIOAGENTINSTALL1114, PR-I3; plan 4.3, N12).
//
// The two install-dependent rule texts of that prompt (the unknown-sender golden rule and the eight fleet rules) are
// lifted into one renderer, renderFleetBaseRules, so that a package agent gets the same text in its shell. The lift
// must not change the prompt a hand-made agent is created from: this file was written and run green on the code
// BEFORE the lift, and pins the sha256 of the whole prompt for every input the two texts depend on (plan 4.3,
// addendum (5)): the language, the helper recipes or the curl ones, an own token or the shared one, a configured
// Drive folder or none. The temp root is replaced by a fixed word before hashing, so the hash is the same on every
// machine.
//
// When a later change edits the creation prompt on purpose, these hashes change with it: update them in the same
// change, after reading the new prompt.
import { describe, it, expect, vi, afterAll } from 'vitest'
import { createHash } from 'node:crypto'
import { mkdtempSync, writeFileSync, mkdirSync, rmSync, readdirSync, copyFileSync } from 'node:fs'
import { join } from 'node:path'
import { tmpdir } from 'node:os'

const tmpRoot = mkdtempSync(join(tmpdir(), 'marveen-fleet-base-rules-char-'))
// readEnvFile (src/env.ts) takes its folder from this at import time.
process.env.CLAUDECLAW_ENV_DIR = tmpRoot

const drive = { value: '' }
vi.mock('../config.js', async (importOriginal) => {
  const real = await importOriginal<typeof import('../config.js')>()
  return {
    ...real,
    STORE_DIR: '/nonexistent/claudeclaw-test-store',
    PROJECT_ROOT: tmpRoot,
    OWNER_NAME: 'TestOwner',
    MAIN_AGENT_ID: 'agent-a',
    HEARTBEAT_AGENT_ID: 'heartbeat',
    BOT_NAME: 'Botty',
    CHANNEL_PROVIDER: 'telegram',
    WEB_PORT: 3420,
    OWNER_DRIVE_FOLDER: '',
    DASHBOARD_PUBLIC_URL: '',
    AGENT_API_ORIGIN: '',
    APP_TZ: 'Europe/Budapest',
    mainAgentRecipientLedgerEnabled: () => false,
  }
})
vi.mock('../settings-store.js', async (importOriginal) => {
  const real = await importOriginal<typeof import('../settings-store.js')>()
  return {
    ...real,
    getEffectiveSettingValue: (key: string) => {
      if (key === 'AGENT_TOKENS') return '1'
      if (key === 'OWNER_DRIVE_FOLDER') return drive.value
      return real.getEffectiveSettingValue(key)
    },
  }
})
vi.mock('../web/agent-config.js', async (importOriginal) => {
  const real = await importOriginal<typeof import('../web/agent-config.js')>()
  return {
    ...real,
    agentDir: (name: string) => join(tmpRoot, 'agents', name),
    agentConfigRoot: () => join(tmpRoot, 'agents'),
    listAgentNames: () => ['own-helper', 'own-curl', 'shared-helper', 'shared-curl'],
    readAgentCapabilities: () => [],
  }
})
const captured = { prompt: '' }
vi.mock('../agent.js', () => ({
  runAgent: async (prompt: string) => { captured.prompt = prompt; return { text: '# Generated\n' } },
}))
vi.mock('../web/atomic-write.js', () => ({
  atomicWriteFileSync: (path: string, content: string) => writeFileSync(path, content, 'utf-8'),
}))

mkdirSync(join(tmpRoot, 'templates', 'profiles'), { recursive: true })
for (const f of readdirSync(join(__dirname, '..', '..', 'templates', 'profiles'))) {
  copyFileSync(join(__dirname, '..', '..', 'templates', 'profiles', f), join(tmpRoot, 'templates', 'profiles', f))
}
for (const n of ['own-helper', 'own-curl', 'shared-helper', 'shared-curl']) mkdirSync(join(tmpRoot, 'agents', n, '.claude'), { recursive: true })
for (const n of ['own-helper', 'own-curl']) writeFileSync(join(tmpRoot, 'agents', n, '.dashboard-token'), 'c'.repeat(64), { mode: 0o600 })
for (const n of ['own-curl', 'shared-curl']) {
  writeFileSync(join(tmpRoot, 'agents', n, '.claude', 'settings.json'), JSON.stringify({ permissions: { deny: ['Bash(bash:*)'] } }), 'utf-8')
}

const sc = await import('../web/agent-scaffold.js')

afterAll(() => rmSync(tmpRoot, { recursive: true, force: true }))

function setLang(lang: 'hu' | 'en'): void {
  writeFileSync(join(tmpRoot, '.env'), `AGENT_TEXT_LANG=${lang}\n`, 'utf-8')
}

async function promptFor(lang: 'hu' | 'en', name: string, driveFolder: string): Promise<string> {
  setLang(lang)
  drive.value = driveFolder
  captured.prompt = ''
  await sc.generateClaudeMd(name, 'Keeps the books.', 'claude-sonnet-4-6')
  return captured.prompt.split(tmpRoot).join('<ROOT>')
}

const sha = (s: string) => createHash('sha256').update(s, 'utf8').digest('hex')

// Measured on develop c0951d76f, BEFORE renderFleetBaseRules was lifted out of the two prompts.
// FORK: these 16 hashes are the FORK's own creation-prompt text, regenerated at the v1.51.0
// merge. Upstream's values cannot hold here -- the fork's agent-scaffold.ts diverges well
// beyond any one block (absolute scriptsDir, the autonomy-file paths, the api-helper recipes),
// so even the variants whose ping block is byte-identical to upstream's hash differently.
// What the test still buys, and why it is kept: an UNINTENDED change to OUR text turns it red.
// MANUAL STEP: every future upstream merge that touches the generated fleet text needs these
// 16 hashes regenerated here, deliberately, after reading the rendered diff.
const EXPECTED: Record<string, string> = {
  'en:own-curl:drive=none': 'bd3895e61544e45385ce852d4af216782aebcf3908d043acc1862a000da7e571',
  'en:own-curl:drive=set': 'c21ed62873b538fec9f57f2cfa9cb6650d144642d74c3f733f78eed956efa4b7',
  'en:own-helper:drive=none': '1fe21fdadbe4865fa34a3225aa7939d1b759135e0d3008536f5458460dba0bb2',
  'en:own-helper:drive=set': 'fecf198016b7912477009fd3deed8880084adb2fc88dc1192d2748290816b0cc',
  'en:shared-curl:drive=none': '7c6bae7a8ea0315a115ffbc7e19fffc240724419cde7ee8de767cb2c98be9d74',
  'en:shared-curl:drive=set': 'ac90dd2701c1a090486a71874e1d0b904387de855d199386332df3f11c7bc04f',
  'en:shared-helper:drive=none': '0c80fdd6be5bfe2444c05279334f2405e5c77fb1f8380ec2e2747023d9ed9e37',
  'en:shared-helper:drive=set': '12e493cd52fa83705605045fc2d7b0980521471f7e3a866befe9328bc13a6578',
  'hu:own-curl:drive=none': '3f32ef917d25b68c57933f2fb4878fc1556ee3ccc070a7cb27f5ba69c75f7b44',
  'hu:own-curl:drive=set': 'b28fd9f30cd4767da66aeca7f2e03252f9dc9b993b6a3f9f30a8a2002a9c9dda',
  'hu:own-helper:drive=none': '10868a522607c814e33da05aa036c653476adfa5adb93877c7dd93fa7f4bbbaa',
  'hu:own-helper:drive=set': 'cd7205901cc779cb5fed8bad0133efaba8a61761cbb917b0f10a7dc60e825645',
  'hu:shared-curl:drive=none': '62dc57ae01b094665ce9efc068eb59d62c7546cf5a9e2ca5af45d9e4798cf7c8',
  'hu:shared-curl:drive=set': 'b208ac85fcc765d0b77108ad281aaa93470c1d1d924afb2060e696e436771fbe',
  'hu:shared-helper:drive=none': '959c94dd075b71e50b654f517f4150e19e1a2faa4df86f7e6340d4b0f17816f2',
  'hu:shared-helper:drive=set': '656096c70b977d8dda8071126dcb24002aaf0f6085ac08da8b4d213d1086caf4',
}

describe('the sub-agent creation prompt is byte-identical across the fleet base rules lift (N12)', () => {
  it('every variant of language, helper, own token and Drive folder hashes as before', async () => {
    const actual: Record<string, string> = {}
    for (const lang of ['hu', 'en'] as const) {
      for (const name of ['own-helper', 'own-curl', 'shared-helper', 'shared-curl']) {
        for (const d of ['', 'DRIVEFOLDER123']) {
          const p = await promptFor(lang, name, d)
          expect(p.length).toBeGreaterThan(1000)
          actual[`${lang}:${name}:drive=${d ? 'set' : 'none'}`] = sha(p)
        }
      }
    }
    expect(actual).toEqual(EXPECTED)
  })

  it('the prompt embeds fleetBaseRulesTemplate verbatim, in both languages (one source)', async () => {
    for (const lang of ['hu', 'en'] as const) {
      for (const name of ['own-helper', 'shared-curl']) {
        const p = await promptFor(lang, name, 'DRIVEFOLDER123')
        const tokenPath = name === 'own-helper' ? '<ROOT>/agents/own-helper/.dashboard-token' : '<ROOT>/store/.dashboard-token'
        setLang(lang)
        const t = sc.fleetBaseRulesTemplate({ agentName: name, lang, helper: name === 'own-helper', tokenPath, driveFolder: 'DRIVEFOLDER123' })
        expect(p).toContain(t.split(tmpRoot).join('<ROOT>') + '\n\nOutput ONLY the markdown content, no code fences.')
      }
    }
  })

  it('the variants differ where the inputs differ (the matrix is not degenerate)', async () => {
    const a = await promptFor('hu', 'own-helper', '')
    expect(await promptFor('hu', 'own-helper', 'DRIVEFOLDER123')).toContain('drive/folders/DRIVEFOLDER123')
    expect(a).not.toContain('drive/folders/')
    expect(await promptFor('hu', 'shared-curl', '')).toContain('curl -s -X POST')
    expect(a).toContain('marveen-api.sh message AGENT_NAME agent-a')
    expect(await promptFor('en', 'own-helper', '')).toContain('## Fleet rules (UNBREAKABLE')
    expect(await promptFor('hu', 'own-curl', '')).toContain('agents/own-curl/.dashboard-token')
    expect(await promptFor('hu', 'shared-curl', '')).not.toContain('agents/shared-curl/.dashboard-token')
  })
})
