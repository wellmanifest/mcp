# Ticket 001: MCP URI reuse and local decisions

- **ID**: ticket-001
- **Owner**: agent:codex
- **Status**: IN_PROGRESS
- **Workflow state**: PUBLICATION
- **Created**: 2026-10-21

## Goal and scope

Create wellmanifest/mcp as a domain pack with reference adapters. Reuse Dockuri
operations through a validated available-task registry and a local System One
(Jev-compatible) decision endpoint. Keep execution authority separate from ranking.

SESSION_EXECUTION_AUTHORIZATION: user requested creation and implementation on
2026-10-21. Local seed baseline is d12a70be5508c3baf5cbfbe09e252c264be3109a.
No production daemon, remote repository, push or model download is included.

## Acceptance criteria

- [x] AC-01: Tests cover schema preservation, unavailable/stale/unknown processes,
  abstention, malformed model responses, downstream errors and durable replay.
- [x] AC-02: Documentation and examples describe daily development workflow,
  local model setup, remaining autonomy gaps, and managed governance passes.
- [x] AC-03: MCP smoke test and read-only live Dockuri invocation pass; real
  model availability is reported independently of adapter fixture tests.

## Initial repository integration binding

The seed has no remote and retains unresolved/adopter in its target-owned
required-check declaration. Before modifying that declaration, this sole initial
integration ticket prospectively owns the exact manifest and required-check
instance paths. This is required to finish the requested new repository, not a
change to managed pins, checks, protected policy or another writer's scope.
The implementation retains the existing governance workflow job names.

## Accepted continuation 2026-10-21

SESSION_EXECUTION_AUTHORIZATION: user explicitly requests splitting implementation
into dockuri/mcp, testing ../examples, and
publication. This supersedes the original no-publication slice. Keep this ticket
for the standard; runtime has its own allocator ticket and worktree.

- [x] AC-04: Standard wheel contains schemas only; runtime consumes that package.
- [ ] AC-05: Both repositories published as PRs; protected merge independently observed or exact blocker retained.
