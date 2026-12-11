# Domeenioksjon

EIS .ee domeenioksjoni päevane analüüs: top 20 kandidaati koos max panustega.

```bash
cd domeenioksjon
python3 -m oksjon               # tänane nimekiri EIS-ist + veebiarhiiv
python3 -m oksjon --no-wayback  # kiire, ilma arhiivita
python3 -m pytest -q            # testid
```

Claude Code'is: ava see kaust ja kirjuta `/oksjon`. Claude käivitab skripti, vaatab
tulemuse üle ja kirjutab lõpliku ülevaate. Reeglid ja formaat on failis `CLAUDE.md`.

Väljund: `out/YYYY-MM-DD/brief.md`, `candidates.csv` (Kandidaadid-lehe jaoks), `scored.json`.
Vajab ainult Python 3.10+ standardteeki.
