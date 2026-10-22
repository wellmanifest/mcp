# Ticket 002: Audit MCP URI reuse standard against dockuri/dockuri live catalog

- **ID**: ticket-002
- **Owner**: unresolved:human
- **Status**: IN_PROGRESS
- **Workflow state**: EDIT
- **Created**: 2026-10-21

## Goal and scope

Zbadać, czy standard wellmanifest/mcp jest poprawnie opisany i czy pozwala łatwo reużywać procesy URI z dockuri/dockuri w zadaniach LLM. Wynik: docs/ANALYSIS/MCP_DOCKURI_REUSE_AUDIT.md i MCP_DOCKURI_REUSE_REMEDIATION.md. Naprawiono też istniejący GOV-DOCS-DRIFT (.governance/docs.json → obsługiwana rewizja 19efafb, ten sam digest polityki). Bez zmian w kodzie.

## Acceptance criteria

- [ ] AC-01: Scope is approved by a human owner.
- [x] AC-03: Normatywne mapowanie Dockuri → registry/v1 w docs/FEATURE/MCP_DOCKURI_MAPPING.md (krok 1 planu).
- [x] AC-02: Raport analizy z dowodami z żywego dockuri-mcp jest w docs/ANALYSIS.

## Tracking boundary

This directory contains the minimal reviewed intent. Optional participant prose
and raw command logs are not required delivery output.
