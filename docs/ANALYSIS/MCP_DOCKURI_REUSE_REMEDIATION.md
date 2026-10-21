---
{
  "schema": "wellmanifest.docs/document/v2",
  "id": "mcp-dockuri-reuse-remediation",
  "kind": "analysis",
  "version": 1,
  "title": "Plan naprawy reużycia procesów Dockuri przez MCP",
  "status": "proposed",
  "owner": "wellmanifest/mcp",
  "scope": "repository",
  "updated": "2026-10-21",
  "source_revision": "5f3fb0a59c475b26a9b3f55ffe661bc29e8d7b41",
  "priority": "P1",
  "evidence": [
    "repo://wellmanifest/mcp/docs/ANALYSIS/MCP_DOCKURI_REUSE_AUDIT.md",
    "repo://wellmanifest/mcp/docs/FEATURE/MCP_URI_REUSE.md"
  ]
}
---

# Plan naprawy reużycia procesów Dockuri

<!-- docs:section summary -->
## Cel

Umożliwić LLM szybkie wybieranie i wywoływanie istniejących procesów
dockuri/dockuri w granicach standardu, bez ręcznego budowania rejestru.
Odpowiada na ustalenia S1–S8 z [audytu](MCP_DOCKURI_REUSE_AUDIT.md).

<!-- docs:section details -->
## Kroki według właściciela

1. **wellmanifest/mcp (standard):** dodać normatywne mapowanie
   `dockuri/v1alpha1` → `registry/v1`: `write`→`mutating`; `unknown` lub
   schemat `null` → `available: false` z powodem; `id` jako deterministyczny
   slug URI; `deploymentRevision` z digestu Dockuri; `expiresAt` nadaje
   producent. (S1, S2)
2. **dockuri/dockuri:** proces tylko do odczytu, np.
   `proc://system/process/registry-export/v1`, zwracający wygasający snapshot
   registry/v1 z efektami i schematami. (S1, S3)
3. **dockuri/dockuri:** uzupełnić opisy i schematy procesów Rust; ujednolicić
   wersjonowanie URI albo poprawić wzorzec w `registry.schema.json`. (S3, S4)
4. **wellmanifest/dockuri** (serwer `dockuri-mcp`) i **dockuri/dockuri**
   (katalog, prompt registry): dispatch zdań filtruje po efekcie, propaguje
   zagnieżdżone błędy, egzekwuje `dry_run`, indeksuje pełny katalog;
   conformance nie daje `PASS` przy mutacji dla intencji odczytu. (S5–S7)
5. **dockuri/mcp:** zainstalować gateway z jednym kanarkiem `read`
   (`proc://willgit/worktree/inspect`) i zmierzyć p50/p95. (S8)

<!-- docs:section validation -->
## Kryteria akceptacji

Wygenerowany snapshot przechodzi walidację `Catalog` w dockuri/mcp; zapytanie
„sprawdź stan worktree” nie oferuje operacji mutującej; dry run nie wykonuje
procesu; `task_execute` kanarka daje receipt `completed` z dowodem.

<!-- docs:section risks -->
## Ryzyka

Kroki 2–5 należą do innych repozytoriów i wymagają ich ticketów. Ten plan
niczego nie wdraża ani nie nadaje uprawnień wykonawczych.
