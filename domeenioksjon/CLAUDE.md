# Domeenioksjon: EIS .ee oksjoni päevane ülevaade

Priit ostab EIS-i (.ee) aegunud domeenide oksjonilt domeene edasimüügiks: kas puhtalt
edasi või koos veebilehe tegemisega. Selle projekti eesmärk on teha iga päev kell 8.00
(Europe/Tallinn) **top 20 nimekiri** koos soovitatud max panustega.

Vasta Priidule **eesti keeles**, otse ja lühidalt. Vastus kõigepealt, selgitus lühike.

## Töövoog (käsk `/oksjon`)

1. `python3 -m oksjon` – laeb nimekirja, hindab, kontrollib veebiarhiivi, kirjutab
   `out/YYYY-MM-DD/brief.md`, `candidates.csv`, `scored.json`.
   - Kui võrgust ei saa: lae https://auction.internet.ee/auctions.json brauseris alla ja
     `python3 -m oksjon --input fail.json`.
   - `--no-wayback` jätab arhiivikontrolli vahele (kiire proov).
2. **Vaata skripti tulemus üle oma peaga.** Skript hindab ainult nime pinnalt. Loe
   `scored.json` (ka `rest` ja `avoid`) ning paranda:
   - tähendus: kas nimi on päris sõna / selge äri, kas sellel on ostja (ettevõtja, kes
     maksaks 100–500 €), kas sobib lehe + domeeni paketiks;
   - kaubamärgid ja firmanimed, mida skript ei tunne (nt raadiojaamad, pangad, brändid);
   - isikunimed (ees+perekonnanimi), mida skript ei tunne;
   - valepositiivsed märksõnad (nt „tee” sõnas „teenus”);
   - liiguta paremaid `rest` hulgast top-i ja nõrku välja.
3. Kirjuta lõplik ülevaade formaadis allpool ja salvesta `out/YYYY-MM-DD/brief-final.md`.
4. Kui Google Sheets ühendus on olemas, lisa read lehele **Kandidaadid** (tabel
   „Domeeniportfell”, id `1zIbXwMgOMcvVJG7WKjCZQBB-0ShrlYxiENBEqhipgoc`), veerud A–I nagu
   `candidates.csv`-s. Ära kirjuta üle olemasolevaid ridu.

## Hindamise põhimõtted

- Ainus reegel: kasum võrreldes aja ja rahaga. Fikseeritud kriteeriume Priidul pole.
- Priidu ajalugu: ~55 domeeni 2019–2026, peaaegu kõik miinimumi lähedal (5–15 € ilma KM-ita).
  Teemad: veeb ja turundus, e-pood / üldised nimed, valdkonnasõnad (kliima, uksed, paneelid).
- Lisapunktid: tugev eestikeelne kommertsmärksõna, lühike sõna, sait oli hiljuti olemas
  (veebiarhiiv), sobib Priidu valdkondadesse (veeb/turundus, foto/üritused, catering,
  transport/logistika).
- Miinused: IDN (täpitähed), „24”, numbrid, sidekriips, pikk, raskesti hääldatav.
- **Väldi:** kaubamärgid ja firmanimed, kasiinod ja hasartmängud, numbriseeriad
  (n21–n57, 0002 jne), isikunimed.
- Kolmetähelised: spekulatiivne, max 37 €, märgi selgelt loteriiks.

## Panused

- Oksjon on pimeoksjon, võitja maksab oma pakkumise. Ära paku üle.
- Kasuta paarituid astmeid `7, 8, 9, 11, 12, 13, 14, 17, 22, 27, 32, 37` (config.json
  `bid_tiers`), et jääda napilt üle konkurentide ümmarguste summade (10, 15, 20, 35).
- Summad alati **ilma KM-ita**; kogusumma juures näita ka koos KM-iga (24 %).

## Ülevaate formaat

```
**Domeenioksjon DD.MM: top N** (X domeeni, kõik sulguvad **täna kell 23.59**)

Panused on ilma KM-ita. Kogusumma on **Y €**, koos KM-iga umbes Z €.

| # | Domeen | Max panus | Miks |
|---|---|---|---|
| 1 | näide.ee | 22 € | Tugev e-poe märksõna, sait oli 2021 |

**Väldi** ... (kaubamärgid, isikunimed, seeriad, lühidalt miks)

Veebiarhiivi kontrollisin N domeeni puhul.
```

„Miks” veerg: üks lühike lause loomulikus eesti keeles, mitte märksõnade loetelu.

## Andmeallikad ja piirangud

- Nimekiri: https://auction.internet.ee/auctions.json (avalik, ilma sisselogimiseta).
  Väljad: `domain_name`, `starts_at`, `ends_at`, `auction_type` (blind), `id`. Hindu pole.
  Uus nimekiri ilmub ~00.15, sulgub 23.59 Tallinna aja järgi.
- Veebiarhiiv: `web.archive.org/cdx` – piirab kiireid päringuid, skript ootab päringute
  vahel. Kui osa ebaõnnestub, ütle see ülevaates.
- Ostjakontroll (valikuline): Äriregistris aktiivne sama nimega firma, kellel pole oma
  domeeni. teatmik.ee ja ariregister.rik.ee blokeerivad automaatpäringud; kasuta
  avaandmeid (avaandmed.ariregister.rik.ee) või kontrolli käsitsi.

## Kood

- `oksjon/fetch.py` – nimekirja laadimine, koopia `data/` kausta
- `oksjon/score.py` – nime hindamine, väldi-reeglid, panuse soovitus
- `oksjon/wayback.py` – veebiarhiivi kontroll
- `oksjon/brief.py` – Markdown ja CSV
- `config.json` – kaubamärgid, väldi-sõnad, Priidu valdkonnad, panuseastmed
- Testid: `python3 -m pytest -q` (ainult standardteek, Python 3.10+)

Kui Priit ütleb, et mõni domeen oli hea/halb valik, või et võitis/kaotas mingi summaga,
uuenda `config.json` (kaubamärgid, valdkonnad, astmed) või `score.py` märksõnu.
