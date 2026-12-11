---
description: Tee tänane EIS .ee domeenioksjoni top 20 ülevaade
---

Tee tänane domeenioksjoni ülevaade, järgides CLAUDE.md töövoogu:

1. Käivita `python3 -m oksjon $ARGUMENTS` (kui võrk ei tööta, ütle Priidule, et laadiks
   auctions.json alla, ja kasuta `--input`).
2. Loe `out/<tänane kuupäev>/scored.json` ja vaata kandidaadid oma peaga üle
   (tähendus, ostja, kaubamärgid, isikunimed, valepositiivsed).
3. Kirjuta lõplik ülevaade CLAUDE.md formaadis, salvesta `out/<kuupäev>/brief-final.md`
   ja näita see mulle.
4. Kui Google Sheets on ühendatud, lisa top-read lehele Kandidaadid.
