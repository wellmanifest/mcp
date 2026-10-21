---
{
  "schema": "wellmanifest.docs/document/v2",
  "id": "mcp-dockuri-reuse-audit",
  "kind": "analysis",
  "version": 1,
  "title": "Audyt: reużycie procesów URI dockuri/dockuri przez standard MCP",
  "status": "proposed",
  "owner": "wellmanifest/mcp",
  "scope": "repository",
  "updated": "2026-10-21",
  "source_revision": "5f3fb0a59c475b26a9b3f55ffe661bc29e8d7b41",
  "priority": "P1",
  "evidence": [
    "repo://wellmanifest/mcp/docs/FEATURE/MCP_URI_REUSE.md",
    "repo://wellmanifest/mcp/src/wellmanifest_mcp/schemas/contracts.json",
    "repo://dockuri/dockuri/schemas/registry.schema.json",
    "repo://dockuri/dockuri/docs/URI-STANDARD-GUIDE.md",
    "repo://dockuri/mcp/src/dockuri_mcp/registry.py"
  ]
}
---

# Audyt reużycia procesów URI z dockuri/dockuri

<!-- docs:section summary -->
## Wynik

Standard `wellmanifest/mcp` jest opisany spójnie jako kontrakt bezpieczeństwa:
rozdziela wybór od wykonania, wymaga jawnego efektu, świeżości i dowodu wykonania.
**Nie umożliwia jednak dziś łatwego reużycia procesów z dockuri/dockuri.**
Brakuje mapowania z rejestru Dockuri do `wellmanifest.mcp/registry/v1`, a żywy
katalog Dockuri nie publikuje pól wymaganych przez standard. Szybka ścieżka
(`dockuri_call_uri`, 14,7 ms dla odczytu worktree) działa, ale omija kontrakt.

Rewizje: wellmanifest/mcp `5f3fb0a`, dockuri/mcp `c907d9a`,
dockuri/dockuri `ddbc219`, serwer `dockuri-mcp --stdio`, 2026-10-21.

<!-- docs:section details -->
## Ustalenia

**S1 — brak producenta rejestru (blokujące).** Gateway ładuje wyłącznie
ręcznie przygotowany plik `wellmanifest.mcp/registry/v1`. Ani dockuri/dockuri,
ani dockuri/mcp nie generuje go z `dockuri/v1alpha1` ani z katalogu
`proc://system/process/manage/v1`. Jedyny przykład ma `available: false`.

**S2 — niezgodne słowniki.** Dockuri używa `effects: pure|read|write|unknown`
i `status: declared|candidate|blocked`; standard `effect: read|pure|mutating`
i `available` + `deploymentRevision` + `expiresAt`. Nie opisano, że `write`
to `mutating`, a `unknown` musi być wykluczone (schemat go nie wyraża).
Dockuri dopuszcza `inputSchema: null`; standard wymaga obiektu. Standard
wymaga `id`, którego Dockuri nie ma.

**S3 — żywy katalog nie spełnia wymagań.** Katalog (51 procesów) zawiera tylko
`uri`, aliasy, źródło i opis. Brak efektu, schematów i rewizji wdrożenia.
14 procesów Rust ma opis zastępczy „Rust C-ABI process (pakiet)”, więc wybór
przez LLM opiera się na samym URI. 29 procesów `uriprocess/native` jest
niedostępnych (brak dystrybucji konektora).

**S4 — niespójna składnia URI.** `registry.schema.json` Dockuri wymaga
`proc://a/b/c/MAJOR.MINOR.PATCH`. Żywe URI to m.in. `.../v1`, bez wersji
(`proc://ast-scan/complexity/horizontal`) oraz schematy `willman://`, `twin://`.
Własny schemat Dockuri odrzuciłby większość żywego katalogu.

**S5 — dispatch zdań myli odczyt z mutacją (bezpieczeństwo).** Audyt
zgodności dla „sprawdź stan worktree” wybrał `proc://system/worktree/promote/v1`
(promocja na main i usuwanie checkoutów) i zgłosił `PASS`. Właściwy odczyt to
`proc://willgit/worktree/inspect`. `dockuri_prompt_registry` też stawia
promote na pierwszym miejscu. Bez pola efektu nie da się tego odfiltrować.

**S6 — maskowanie błędów.** `dockuri_execute_sentence` z `dry_run: true`
dla „przeskanuj złożoność AST” zwrócił `status: ok`, a w środku
`execution_result.status: error` („target_uri is required”), wybierając
`process/manage`. Narusza to wymóg zachowania zagnieżdżonych błędów i sugeruje,
że `dry_run` nie zapobiegł wywołaniu.

**S7 — wyszukiwanie niekompletne.** `dockuri_search_procedures` indeksuje
7 procesów i dla zapytania o skan AST zwraca pusty wynik, choć
`proc://ast-scan/complexity/horizontal` istnieje w katalogu 51 procesów.

**S8 — gateway nie jest wdrożony.** `dockuri-mcp-gateway` nie jest
zainstalowany, brak konfiguracji hosta i dziennika; klienci widzą tylko
`dockuri-mcp`. Narzędzia `registry_search`/`task_plan`/`task_execute`/`task_status`
są dziś niedostępne dla LLM.

## Rekomendacje

1. Dodać do standardu normatywne mapowanie Dockuri → registry/v1
   (`write→mutating`, `unknown`/`null` schema → wykluczenie z powodem,
   `id` = deterministyczny slug URI, `deploymentRevision` = digest Dockuri).
2. W dockuri/dockuri wystawić proces tylko do odczytu, np.
   `proc://system/process/registry-export/v1`, generujący wygasający snapshot
   z efektami i schematami; gateway konsumuje go bez ręcznej edycji.
3. Uzupełnić opisy i schematy procesów Rust oraz ujednolicić wersjonowanie URI
   albo zaktualizować wzorzec w `registry.schema.json`.
4. W Dockuri: filtrować dispatch zdań po efekcie, propagować zagnieżdżone błędy
   i egzekwować `dry_run`; nie raportować `PASS` dla wyboru mutującego przy
   intencji odczytu.
5. Zainstalować gateway z jedną zweryfikowaną operacją `read` (np.
   `willgit/worktree/inspect`) jako kanarek.

<!-- docs:section validation -->
## Metoda i dowody

Przeczytano `MCP_URI_REUSE.md`, `contracts.json`, przykład rejestru,
`dockuri/mcp/registry.py`, schematy rejestru i operacji Dockuri oraz
`URI-STANDARD-GUIDE.md`. Na żywo wywołano narzędzia `dockuri-mcp`:
`manage_process(list)`, `prompt_registry`, `search_procedures`,
`check_conformance` (projekt heyasa), `execute_sentence` (dry run)
i `call_uri(proc://willgit/worktree/inspect)`. Wyniki są obserwacją jednego
hosta i nie stanowią pomiaru p50/p95.

<!-- docs:section risks -->
## Ryzyka i granice

Dopóki S1–S3 nie zostaną usunięte, LLM może szybko wywoływać procesy tylko przez
`dockuri_call_uri`/`execute_sentence`, poza gwarancjami standardu (efekt,
świeżość, receipt). S5 i S6 czynią taką ścieżkę niebezpieczną dla operacji
mutujących. Raport nie zmienia żadnego serwisu ani rejestru; poprawki należą
do właścicieli dockuri/dockuri i dockuri/mcp przez ich tickety.
