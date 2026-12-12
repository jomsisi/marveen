// MCPBATCHENV1212, tree-level pin: EVERY file that puts the MCP startup-batch
// tuning into a launch env is listed below, with set equality, so a new launcher
// cannot appear with a hand-copied list.
//
// Why this test exists. The values were introduced for the channels.sh boot
// (2026-06-26): the channel plugin registers as a stdio MCP server, Claude Code
// connects stdio servers in batches of MCP_SERVER_CONNECTION_BATCH_SIZE and
// blocks on each connection, and the main session runs the most MCP servers of
// any agent -- so the slow remote connectors can starve the plugin out of the
// startup batch. Measured 2026-12-12: scripts/stuck-modal-guard.sh, which
// respawns the MAIN pane, carried 1 of the 6 settings. A respawned session came
// back WITHOUT the protection, and nothing reported it: the pane is alive, the
// plugin is only slower to connect -- or does not.
//
// What this test proves, and what it does not. It proves the helper's value, and
// that each listed file takes the value from it (or is exempt with a reason).
// It does NOT execute a respawn: the built tmux command is not exercised here.

import { describe, it, expect } from 'vitest'
import { readFileSync, readdirSync, statSync } from 'node:fs'
import { execFileSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { dirname, join, relative, extname } from 'node:path'

const REPO = join(dirname(fileURLToPath(import.meta.url)), '..', '..')
const HELPER = 'scripts/mcp-batch-env.sh'

// The settings the helper is the single source of. Value-exact on purpose: a
// changed batch size or timeout is a decision, not a detail.
const SETTINGS: Record<string, string> = {
  CLAUDE_CODE_ENABLE_PROMPT_SUGGESTION: 'false',
  CLAUDE_CODE_DISABLE_FEEDBACK_SURVEY: '1',
  CLAUDE_CODE_DISABLE_AGENT_VIEW: '1',
  MCP_SERVER_CONNECTION_BATCH_SIZE: '10',
  MCP_CONNECTION_NONBLOCKING: '1',
  MCP_TIMEOUT: '60000',
}

// The three MCP settings a launcher must agree on with the helper even when it
// builds its own env (the TS paths below). Measured 2026-12-12: all four sites
// agreed, so this pin starts from a true state.
const MCP_KEYS = ['MCP_SERVER_CONNECTION_BATCH_SIZE', 'MCP_CONNECTION_NONBLOCKING', 'MCP_TIMEOUT'] as const

interface Pin {
  /** takes the value from scripts/mcp-batch-env.sh */
  helper?: boolean
  /** builds its own env; the MCP values must still equal the helper's */
  ownCopy?: boolean
  why?: string
}

const PINS: Record<string, Pin> = {
  // --- shell launch paths: the value comes from the helper ------------------
  'scripts/channels.sh': { helper: true },
  'scripts/stuck-modal-guard.sh': { helper: true },
  // --- TS launch paths: their own copy, values pinned to the helper ---------
  'src/web/agent-process.ts': {
    ownCopy: true,
    why: 'sub-agent spawn, TypeScript: reaching the shell helper from TS needs the scripts/fleet-venv-prefix.mjs pattern (a node bridge). Unifying shell and TS is the fork owner decision on card stuck-modal-guard-negyedik-respawn-ut; until then the values are pinned equal here.',
  },
  'src/web/channel-monitor.ts': {
    ownCopy: true,
    why: 'the channel-watchdog respawn, TypeScript: same bridge question as agent-process.ts.',
  },
}

const EXTS = new Set(['.sh', '.ts', '.mjs', '.js', '.cjs'])
const isTest = (rel: string) => rel.includes('__tests__/') || /\.test\.[a-z]+$/.test(rel)

function walk(dir: string, out: string[]): void {
  for (const name of readdirSync(dir)) {
    if (name === 'node_modules' || name === '.git' || name === 'dist') continue
    const full = join(dir, name)
    const st = statSync(full)
    if (st.isDirectory()) walk(full, out)
    else if (EXTS.has(extname(name))) out.push(full)
  }
}

function helperOutput(): string {
  return execFileSync('bash', ['-c', `. ${JSON.stringify(join(REPO, HELPER))}; mcp_batch_env`], {
    encoding: 'utf8',
  })
}

describe('MCPBATCHENV1212: the MCP startup tuning has one source', () => {
  // GITIGNORESH1212: .gitignore has `scripts/*.sh` with an explicit `!` allowlist
  // after it, so a NEW shell script under scripts/ is ignored by default -- the
  // rule's own comment names this trap, with two measured precedents
  // (dash-api.sh, agent-msg-close.sh were prescribed to every agent while absent
  // from the repo). Here the omission would have been worse than a missing file:
  // both launchers fall back and channels.sh would LOSE the tuning it has today,
  // while a local test run cannot see it (the file exists locally).
  //
  // What is measured is TRACKED-ness, not the ignore rule. Mutant M6 (measured
  // 2026-12-12) deleted the `!` line and this test stayed green -- correctly:
  // for an already tracked file .gitignore has no effect, and `git check-ignore`
  // does not even report tracked paths (rc=1 either way, with and without
  // --no-index). The ignore line matters at ADD time only; what has to hold from
  // here on is that the file the launchers depend on is IN the repo.
  it('the helper is tracked by git, not left as a local-only file', () => {
    const tracked = (rel: string): boolean => {
      try {
        execFileSync('git', ['ls-files', '--error-unmatch', rel], { cwd: REPO, stdio: 'ignore' })
        return true
      } catch {
        return false
      }
    }
    expect(tracked(HELPER), `${HELPER} is not in the repo -- both launchers would fall back`).toBe(true)
    // Negative control: the probe must be able to answer no.
    expect(tracked('scripts/a-nem-letezo-proba.sh'), 'the tracked-probe itself measures nothing').toBe(false)
  })

  it('the helper prints every setting, value-exact', () => {
    const out = helperOutput()
    for (const [key, value] of Object.entries(SETTINGS)) {
      expect(out, `${key} missing from ${HELPER}`).toContain(`${key}=${value}`)
    }
  })

  it('the helper prints assignments only -- no export, no trailing &&, no IS_SANDBOX', () => {
    // Each caller puts the value inside its OWN chain; an `export` or an `&&`
    // here would land in the middle of that chain.
    const out = helperOutput()
    expect(out).not.toMatch(/\bexport\b/)
    expect(out).not.toContain('&&')
    expect(out).not.toContain('IS_SANDBOX')
    expect(out).not.toContain('\n')
  })

  it('every file that carries the tuning is pinned (set equality)', () => {
    const files: string[] = []
    walk(REPO, files)
    const found = files
      .map((f) => relative(REPO, f).split('\\').join('/'))
      .filter((rel) => !isTest(rel) && rel !== HELPER)
      // Two forms count, and both must be declared: a file that spells the
      // tuning out, AND a file that takes it from the helper (after the move the
      // latter no longer contains the literal, so a literal-only filter would
      // stop seeing the launchers it is meant to pin).
      .filter((rel) => {
        const src = readFileSync(join(REPO, rel), 'utf8')
        return /MCP_SERVER_CONNECTION_BATCH_SIZE\s*=/.test(src) || src.includes(HELPER)
      })
      .sort()
    expect(found).toEqual(Object.keys(PINS).sort())
  })

  it('the pinned shell launchers source the helper and keep no copy of their own', () => {
    for (const [rel, pin] of Object.entries(PINS)) {
      if (!pin.helper) continue
      const src = readFileSync(join(REPO, rel), 'utf8')
      // Mutant M2 (measured 2026-12-12) survived a `toContain(HELPER)` here: the
      // comment above the source line names the helper too, so a file that had
      // the line DELETED still passed. The assertion has to be the line itself,
      // on a non-comment line.
      const code = src
        .split('\n')
        .filter((line) => !/^\s*#/.test(line))
        .join('\n')
      expect(code, `${rel} has no source line for ${HELPER} (a comment does not count)`)
        .toMatch(/^\s*\.\s+"\$INSTALL_DIR\/scripts\/mcp-batch-env\.sh"/m)
      expect(code, `${rel} never calls mcp_batch_env outside comments`).toMatch(/mcp_batch_env/)
      // The anti-copy check: the real value must not be spelled out here. Only
      // the fallback may name a setting, and it may not name the batch size.
      expect(src, `${rel} still spells out the batch size`).not.toMatch(/MCP_SERVER_CONNECTION_BATCH_SIZE\s*=\s*\d/)
    }
  })

  it('a launcher with its own copy still agrees with the helper, value for value', () => {
    const out = helperOutput()
    for (const [rel, pin] of Object.entries(PINS)) {
      if (!pin.ownCopy) continue
      expect(pin.why, `${rel} is an own copy without a reason`).toBeTruthy()
      const src = readFileSync(join(REPO, rel), 'utf8')
      for (const key of MCP_KEYS) {
        const m = src.match(new RegExp(`${key}\\s*=\\s*(\\d+)`))
        expect(m, `${rel} does not set ${key}`).toBeTruthy()
        const helperValue = out.match(new RegExp(`${key}=(\\S+)`))?.[1]
        expect(m?.[1], `${rel} drifted from ${HELPER} on ${key}`).toBe(helperValue)
      }
    }
  })
})
