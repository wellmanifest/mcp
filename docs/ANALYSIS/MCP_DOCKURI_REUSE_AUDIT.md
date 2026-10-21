---
{
  "schema": "wellmanifest.docs/document/v2",
  "id": "mcp-dockuri-reuse-audit",
  "kind": "analysis",
  "version": 1,
  "title": "Audyt reużycia procesów URI dockuri/dockuri przez MCP",
  "status": "proposed",
  "owner": "wellmanifest/mcp",
  "scope": "repository",
  "updated": "2026-10-21",
  "source_revision": "5f3fb0a59c475b26a9b3f55ffe661bc29e8d7b41",
  "priority": "P1",
  "evidence": [
    "repo://wellmanifest/mcp/src/wellmanifest_mcp/schemas/contracts.json",
    "repo://dockuri/dockuri/schemas/registry.schema.json",
    "repo://dockuri/mcp/src/dockuri_mcp/registry.py"
  ]
}
---

# Audyt reużycia procesów URI z dockuri/dockuri

<!-- docs:section summary -->
## Wynik

Standard jest spójny jako kontrakt bezpieczeństwa (efekt, świeżość, dowód
wykonania), ale **nie umożliwia dziś łatwego reużycia** procesów dockuri/dockuri.
Brakuje mapowania do `wellmanifest.mcp/registry/v1`, a żywy katalog nie ma pól
wymaganych przez standard. Szybka ścieżka `dockuri_call_uri` działa
(14,7 ms, `willgit/worktree/inspect`), lecz omija kontrakt.
Naprawy: [plan](MCP_DOCKURI_REUSE_REMEDIATION.md).

<!-- docs:section details -->
## Ustalenia

- **S1 (blokujące):** nic nie generuje rejestru registry/v1 z Dockuri;
  gateway czyta tylko ręczny plik, przykład ma `available: false`.
- **S2:** słowniki niezgodne: `write|unknown` vs `mutating`, `status` vs
  `available`/`expiresAt`/`deploymentRevision`, `inputSchema: null`, brak `id`.
  Standard nie opisuje mapowania.
- **S3:** żywy katalog (51) nie ma efektów ani schematów; 14 procesów Rust ma
  opis „Rust C-ABI process”, 29 natywnych jest niedostępnych.
- **S4:** schemat Dockuri wymaga `proc://a/b/c/X.Y.Z`; żywe URI mają `/v1`,
  brak wersji lub schematy `willman://`, `twin://`.
- **S5 (bezpieczeństwo):** „sprawdź stan worktree” trafia do mutującego
  `system/worktree/promote/v1` z wynikiem `PASS`; właściwy jest
  `willgit/worktree/inspect`.
- **S6:** `execute_sentence` z `dry_run` zwraca `ok` przy zagnieżdżonym `error`.
- **S7:** `search_procedures` indeksuje 7 z 51 procesów; skan AST nie znaleziony.
- **S8:** `dockuri-mcp-gateway` nie jest zainstalowany; LLM widzi tylko
  `dockuri-mcp`, bez `registry_search`/`task_plan`/`task_execute`.

<!-- docs:section validation -->
## Metoda

Przeczytano standard, schematy, przykład, loader gatewaya i przewodnik URI
(rewizje: mcp `5f3fb0a`, dockuri/mcp `c907d9a`, dockuri `ddbc219`).
Na żywo wywołano narzędzia `dockuri-mcp`: katalog, prompt registry, search,
conformance, dry run i `call_uri`. To obserwacja jednego hosta, nie p50/p95.

<!-- docs:section risks -->
## Ryzyka

Do czasu usunięcia S1–S3 LLM może działać szybko tylko poza gwarancjami
standardu; S5–S6 czynią tę ścieżkę niebezpieczną dla mutacji.
