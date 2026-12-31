# Ticket 005: Document single-file scenario read/mutate profile in MCP

- **ID**: ticket-005
- **Owner**: antigravity (SESSION_EXECUTION_AUTHORIZATION from human request 2026-12-31)
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-12-31

## Goal and scope

Document the single-file Markdown scenario read/mutate profile (`markdown_plan`
read-only with `execution_authorized: false` vs grant-bound execution) in
`docs/FEATURE/MCP_URI_REUSE.md` to align `wellmanifest/mcp` with `cotutorial`
CLI/MCP parity.

## Acceptance criteria

- [x] AC-01: Authorized by owner request on 2026-12-31.
- [x] AC-02: `docs/FEATURE/MCP_URI_REUSE.md` specifies read-only planning vs grant-bound execution for single-file Markdown scenarios.
- [ ] AC-03: `./project/governance-check.sh` passes.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
