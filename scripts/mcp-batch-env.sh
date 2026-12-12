#!/bin/bash
# MCPBATCHENV1212: the MCP startup-batch + UI tuning for a MAIN-session launch,
# in ONE place, so no launcher carries a hand-copied list of its own.
#
# WHY A HELPER AT ALL. The values were introduced for the channels.sh boot
# (2026-06-26, see the comment there): the --channels plugin registers as a
# stdio MCP server, Claude Code connects stdio servers in batches of
# MCP_SERVER_CONNECTION_BATCH_SIZE (default 3) and blocks on each connection,
# and the main session runs the MOST MCP servers of any agent -- so the slow
# remote connectors can starve the channel plugin out of the startup batch.
# A respawn that skips the tuning brings the main session back WITHOUT that
# protection, and nothing reports it: the pane is alive, the plugin is just
# slower to connect, or does not.
#
# The respawn paths (scripts/stuck-modal-guard.sh, scripts/channel-watchdog.sh)
# therefore build their launch env from HERE, not from a copy. The same shape as
# scripts/fleet-venv-prefix.sh: source it, then
#   ENV="$(mcp_batch_env [log_file])"
# Prints the VARIABLE ASSIGNMENTS only -- no `export`, no trailing `&&`, no
# IS_SANDBOX clause. Each caller keeps its own `export` and its own IS_SANDBOX
# guard, because the callers differ in what else they put in the same chain.
#
# src/__tests__/main-mcp-batch-env-parity.test.ts pins WHICH files build a main
# launch env, and that each of them takes the value from this helper.
mcp_batch_env() {
  local log="${1:-}"
  if [ -n "$log" ]; then
    { echo "$(date '+%Y-%m-%d %H:%M:%S') mcp batch env applied" >> "$log"; } 2>/dev/null || true
  fi
  printf '%s' 'CLAUDE_CODE_ENABLE_PROMPT_SUGGESTION=false CLAUDE_CODE_DISABLE_FEEDBACK_SURVEY=1 CLAUDE_CODE_DISABLE_AGENT_VIEW=1 MCP_SERVER_CONNECTION_BATCH_SIZE=10 MCP_CONNECTION_NONBLOCKING=1 MCP_TIMEOUT=60000'
  return 0
}
