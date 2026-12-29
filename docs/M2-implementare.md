# M2 – Progres (implementare)

## T14 – Colectarea și importarea datelor GeoJSON, endpoint-uri pentru categorii și puncte de interes

Funcționalități: F18 (colectarea, prelucrarea și importarea datelor geografice), F19 (categoriile prin
REST API), F20 (furnizarea și filtrarea punctelor de interes prin REST API).

### Importul datelor OpenStreetMap (F18)

Script: `backend/scripts/import_osm.py`

```bash
cd backend && .venv\Scripts\activate
python -m scripts.import_osm             # Overpass -> data/pois_osm.geojson -> PostGIS
python -m scripts.import_osm --dry-run   # doar descarcă și salvează GeoJSON-ul
python -m scripts.import_osm --from-file data/pois_osm.geojson   # reimport fără Overpass
```

1. **Colectare** – o singură interogare Overpass API pe aria administrativă `București` (`admin_level=4`),
   cu etichetele OSM ale celor 5 categorii (tabelul din `docs/M1-setup.md`; la transport public:
   `station=subway`, `railway=tram_stop`, `highway=bus_stop`). Serverele publice Overpass sunt des
   ocupate, așa că scriptul încearcă mai multe servere, cu backoff exponențial.
2. **Prelucrare**
   - nodurile își păstrează coordonatele; pentru clădiri și parcuri (way/relation) se ia centrul (`out center`);
   - numele: `name:ro`, apoi `name`, altfel un nume implicit pe tip („Farmacie”, „Stație de autobuz”, ...);
   - adresa: `addr:street` + `addr:housenumber`, dacă există;
   - se exclud obiectivele cu `access=private|no` și grădinile (`leisure=garden`) fără nume, care în
     București sunt în mare parte spații verzi private sau ornamentale;
   - duplicate: obiectivele cu același nume și categorie aflate la mai puțin de 60 m distanță (ex. stația
     de pe ambele sensuri, clădire cartografiată și ca nod) sunt păstrate o singură dată.
3. **GeoJSON** – rezultatul se salvează în `backend/data/pois_osm.geojson` (FeatureCollection de puncte,
   proprietăți `osm_id`, `category_id`, `name`, `address`). Folderul `data/` nu intră în Git.
4. **Import** – într-o singură tranzacție: se șterg punctele cu `source` `osm` și `seed` (punctele de test
   din `seed.sql`), apoi se inserează noile puncte prin `COPY` cu `source = 'osm'`. Punctele adăugate de
   administrator (altă sursă) nu sunt atinse. Cu `--keep-seed` se păstrează punctele de test.

Rezultat (13.12.2026, Supabase): 9000 de elemente OSM → **7396 puncte de interes**

| Categorie | Puncte |
|---|---|
| Educație | 747 |
| Comerț | 2386 |
| Recreere | 1309 |
| Sănătate | 1240 |
| Transport public | 1714 |

Date © contribuitorii OpenStreetMap, licență ODbL.

### Endpoint-uri (F19, F20)

`GET /api/categories` – categoriile cu ponderea, pragul și numărul de puncte de interes:

```json
[{"id": 1, "name": "Educație", "weight": 20.0, "target_count": 2, "poi_count": 747}, ...]
```

`GET /api/pois` – GeoJSON FeatureCollection; filtre opționale, combinabile:

| Parametru | Exemplu | Efect |
|---|---|---|
| `category` | `?category=4,5` | doar categoriile date |
| `bbox` | `?bbox=26.09,44.43,26.11,44.44` | doar punctele din dreptunghi (`min_lon,min_lat,max_lon,max_lat`, index GiST) |
| `limit` | `?limit=500` | numărul maxim de rezultate (1–20000) |

Valorile invalide întorc `400` cu mesaj în formatul general de eroare (`{"error": {...}}`).

Timpi măsurați pe Supabase: zona centrală (bbox + 2 categorii) – 62 de puncte în ~0,3 s;
toate punctele – 7396 (~2,8 MB) în ~0,7 s.

### Teste

`backend/tests/test_pois.py`: validarea filtrelor `/api/pois` și prelucrarea datelor OSM (clasificare
pe categorii, excluderi, nume implicite, adrese, eliminarea duplicatelor). `pytest`: 22/22.

## T15 – Afișarea punctelor de interes pe hartă și ferestrele pop-up

Funcționalități: F21 (simboluri specifice categoriilor), F22 (detalii prin ferestre pop-up).

- **F21** – `UniqueValueRenderer` pe `category_id`: fiecare categorie are culoare și formă proprii (educație –
  triunghi albastru, comerț – pătrat portocaliu, recreere – cerc verde, sănătate – cruce roșie, transport
  public – romb mov), deci simbolurile se deosebesc și fără culoare. Aceleași simboluri apar în legendă și în
  lista de filtre (definite o singură dată, în `pages/map/poi-display.ts`). Dimensiunea crește cu zoom-ul.
  Legenda se poate ascunde; pe ecrane mici pornește închisă.
- **F22** – clic pe un punct de interes → pop-up cu numele, categoria, adresa („Adresă indisponibilă” dacă
  lipsește din OSM) și sursa datelor. Valorile sunt inserate ca text, nu ca HTML.

Teste: `frontend/src/app/pages/map/poi-display.spec.ts` (simboluri distincte, date lipsă, protecție la HTML).

## T18 – Locații favorite

Funcționalități: F27 (REST API), F28 (gestionarea din interfață). Toate endpoint-urile cer token JWT.

| Endpoint | Rezultat |
|---|---|
| `GET /api/favorites` | locațiile proprii, cele mai recente primele |
| `POST /api/favorites` `{name, lon, lat, address?}` | `201` cu locația salvată; `400` date invalide sau locație din afara Bucureștiului; `409` locație deja salvată (la mai puțin de 10 m) |
| `DELETE /api/favorites/{id}` | `204`; `404` dacă nu există sau aparține altui utilizator |

- **Harta** – după selectarea unei locații, utilizatorul autentificat o salvează cu un nume. Vizitatorul este
  trimis la autentificare și revine pe hartă cu aceeași locație selectată.
- **Pagina `/favorite`** – listă, „Vezi pe hartă” (`/harta?lat=..&lon=..&adresa=..`), ștergere cu confirmare.

Teste: `backend/tests/test_favorites.py`, `favorites.spec.ts`, `map-utils.spec.ts`.

## T17 – Harta tematică și compararea cartierelor

Funcționalități: F25 (harta tematică și legenda), F26 (consultarea și compararea scorurilor). Pagina `/cartiere`.

- **Harta** – `ClassBreaksRenderer` cu cele 5 intervale din documentație (0–19 roșu, 20–39 portocaliu, 40–59 galben,
  60–79 verde deschis, 80–100 verde închis); cartierele fără rezultate valide sunt gri. Încadrarea se face după
  scorul rotunjit. Numele și scorul sunt scrise pe hartă, deci informația nu depinde doar de culoare.
- **Indicatori** – scorul mediu (media cartierelor cu scor), cel mai ridicat și cel mai redus.
- **Clasament** – clic pe un cartier → harta se centrează pe el; la scor egal, locul este împărțit.
- **Comparare** – 2–3 cartiere: scor, nivel, loc și diferența față de medie.

**Date de test:** `frontend/public/data/neighborhoods.test.geojson` (18 cartiere, scoruri fictive, limite
aproximative generate în jurul centrelor). Fișierul are formatul propus pentru `GET /api/neighborhoods`, iar câmpul
`test_data` afișează avertismentul din pagină. La T16 se schimbă doar adresa din `Api.neighborhoods()`.

```json
{"type": "Feature", "id": 1, "geometry": {"type": "MultiPolygon", ...},
 "properties": {"id": 1, "name": "Centrul Vechi", "score": 96, "sample_count": 5}}
```

Teste: `neighborhood-stats.spec.ts` (intervale, clasament, valori lipsă).
