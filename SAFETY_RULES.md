# ZELAZNE REGULA BEZPIECZENSTWA KODU (OMNIA-SAFE-WRITE)
1. ZAKAZ JEDNOLINIOWEGO NADPISYWANIA: Nigdy nie uzywamy `open(f, "w").write(... open(f).read() ...)`. Zawsze najpierw wczytujemy pelna tresc do zmiennej `txt`, weryfikujemy skladnie przez `ast.parse(txt)` / `py_compile`, a dopiero potem zapisujemy atomowo przez plik tymczasowy (`os.replace(tmp, f)`).
2. OBOWIAZKOWY SNAPSHOT GIT: Przed kazda wieksza zmiana wykonujemy `git add -A && git commit -m "Snapshot"`, co pozwala przywrocic stan w 0.1s (`git checkout -- .`).
3. KOPIE 3-2-1: Kazdy eksport kodu aktualizuje jednoczesnie `EKOSYSTEM_DLA_AI.txt` w `Download` oraz archiwum w `OMNIA_VAULT_BACKUP`.
