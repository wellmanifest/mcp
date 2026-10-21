---
{
  "schema": "wellmanifest.docs/document/v2",
  "id": "mcp-uri-reuse",
  "kind": "feature",
  "version": 1,
  "title": "MCP URI reuse with local decisions",
  "status": "proposed",
  "owner": "wellmanifest/mcp",
  "scope": "repository",
  "updated": "2026-10-21",
  "source_revision": "d12a70be5508c3baf5cbfbe09e252c264be3109a",
  "priority": "P1",
  "evidence": ["repo://wellmanifest/mcp/tests/test_contracts.py", "repo://wellmanifest/mcp/tests/test_mcp.py"]
}
---

# MCP URI reuse with local decisions

<!-- docs:section summary -->
## Cel i rezultat

Pakiet definiuje katalog dostępnych operacji i referencyjną fasadę MCP dla Dockuri.
Lokalny model wybiera istniejącą operację lub odmawia wyboru. Polityka hosta oraz
kontroler właściciela, a nie model, decydują o wykonaniu.

<!-- docs:section details -->
## Zakres i rozwiązanie

Katalog zachowuje URI, właściciela, efekt, schematy, rewizję wdrożenia i termin
ważności. Nie zawiera kodu wykonawczego ani zdalnych referencji schematów.
Wyszukiwanie nie dopełnia listy przypadkowymi operacjami.

`registry_search` zwraca kontrakt i digest. `task_plan` używa lokalnego System One
albo jawnie wybranego Ollama. Kandydaci są ograniczeni; istnieje opcja `none`.
System One wymaga poprawnego rozkładu, progu i marginesu. Nie używamy pola
`confidence`, którego znaczenie różni się między implementacjami. Progi wymagają
kalibracji. Cache ma limit 128 wpisów i 30 sekund, wiąże katalog, model i politykę.
Ollama pozostaje doradcza, bez deklarowanych prawdopodobieństw.

Wykonanie wymaga zgodnych parametrów, aktualnego digestu, identyfikatora żądania
i listy URI dozwolonych przez hosta. Referencja dopuszcza tylko `read`/`pure`.
Deleguje do istniejącego `dockuri_call_uri` przez trwałą sesję SDK MCP.
SQLite umożliwia odtworzenie wyniku; timeout pozostawia `uncertain` bez ponawiania.
Kwit nie jest zatwierdzeniem.

Dla codziennego developmentu docelowy łańcuch jest następujący:

1. Odczytaj otwarte issue, repozytorium, HEAD i kryteria odbioru.
2. Znajdź dostępny proces, zweryfikuj schemat, zakres i właściciela.
3. Wybierz operację lokalnym modelem; przy niepewności wróć do analizy.
4. Przekaż mutację do istniejącego kontrolera Willmana z budżetem i fencingiem.
5. Obserwuj trwałe ID zadania, testy i przygotowany PR.
6. Publikuj wyłącznie przez niezależny Validator i potwierdź rezultat.

Kroki 4–6 wymagają integracji istniejących kontrolerów adoptera.

<!-- docs:section validation -->
## Weryfikacja

Testy kontraktów, HTTP System One i stdio MCP wykorzystują oznaczone fixtures.
Polecenie uruchomienia z bazą Git znajduje się w README. Brama governance sprawdza
przypięty new-project 0.20.101.

Próba rzeczywistego MCP → Dockuri → Rust zwróciła ranking kandydatów zgodny
ze schematem (`_mcp_duration_ms: 58.712`). Wynik ma `status: returned`, ponieważ
Dockuri nie przekazał pola `executed`; nie jest to dowód zakończenia issue.

Istniejący lokalny Ollama `qwen2.5:1.5b` wybrał właściwy proces w dwóch małych
próbach EN/PL i odmówił dla zadania publikacji strony. Pierwsza odpowiedź trwała
35.87 s, kolejna 302.77 ms, odmowa 193.00 ms. `qwen3.5:0.8b` odmówił również
przy pasującym zadaniu (7.56 s). To dowód integracji, nie benchmark jakości ani
przewagi szybkości. Prawdziwy lokalny model System One/Jev nie był wdrażany;
jego adapter ma test komunikacji HTTP z fixture. Wagi nie były pobierane.
Brak konfiguracji modelu, timeout, nieznany kandydat, niedostępna operacja lub
przeterminowany katalog nie mogą zmienić się w deklarację wykonania.

<!-- docs:section risks -->
## Ryzyka i następny krok

Do pełnej autonomii nadal potrzebne są:

- Naprawy prawdziwości statusów i testów zgodności w Dockuri wskazane w audycie;
  ta fasada ich nie usuwa z innych klientów.
- Wystawienie kwalifikacji, uruchomienia i obserwacji kampanii Willmana jako
  typowanych URI, z idempotencją, zakresem i aktualnym fencingiem.
- Zaufany producent katalogu: dostępność oparta na próbie runtime, rewizji
  connectora i ważności obserwacji; sama deklaracja katalogu nie jest dowodem.
- Lokalny model System One i benchmark na zadaniach PL/EN: trafność, abstencja,
  odsetek błędnych decyzji, p50/p95 i koszt. Mała próba nie dowodzi przyspieszenia.
- Niezależny Validator dla docelowych repozytoriów oraz obserwacja merge.
- Równoległe wykonywanie rozłącznych operacji w istniejącym schedulerze; trwałe
  checkpointy, kontrola budżetu i wznowienie bez powtarzania skutków.

Najpierw należy wdrożyć odczyty i pomiary w trybie obserwacyjnym, potem jedną
ograniczoną kampanię `prepare`. Model nie może rozszerzać zakresu ani zgody.
Rollback polega na usunięciu konfiguracji adoptera; istniejące repozytoria Dockuri
oraz usługi modelowe nie są modyfikowane przez instalację tego pakietu.
