# M1 – Progres (setup)

Etapa M1 presupune inițializarea proiectului: spațiu de lucru, schelet de cod, configurarea bazei de date
și identificarea resurselor GIS.

## 1. Spațiu de lucru

| Resursă | Link | Utilizare |
|---|---|---|
| GitHub | https://github.com/Mihai180/WalkScore15 | cod sursă, pull requests, review reciproc |
| Trello | https://trello.com/b/ItF18Yu9/walkscore15 | Backlog / To Do / In Progress / Review / Done |
| Documentație | Docmost (link-uri în documentația proiectului) | documentație funcțională și tehnică |

Flux Git: fiecare task (T01–T20) se lucrează pe un branch propriu, integrat în `main` prin pull request.

## 2. Schelet de cod

```
WalkScore15/
├── frontend/            Angular 22 + TypeScript + ArcGIS Maps SDK for JavaScript (@arcgis/core 5)
│   └── src/app/
│       ├── core/        services (Api, Auth, Notification), interceptors (JWT, erori), guards (auth, admin), models
│       ├── layout/      navbar
│       ├── pages/       harta, cartiere, favorite, istoric, autentificare, înregistrare, admin, 404
│       └── shared/      loading-spinner, notifications (feedback F17)
├── backend/             Python Flask REST API
│   ├── app/
│   │   ├── api/         blueprint-uri: health, auth, categories, pois, neighborhoods, geocode,
│   │   │                accessibility, analyses, favorites, admin (+ decorator RBAC admin_required)
│   │   ├── services/    arcgis.py (Geocoding, Service Area, Walking Time)
│   │   ├── config.py    configurare din variabile de mediu (.env)
│   │   ├── db.py        conexiune PostgreSQL (Psycopg 3)
│   │   └── errors.py    tratarea centralizată a erorilor (JSON)
│   ├── scripts/check_gis.py   verificarea accesului la serviciile ArcGIS
│   └── tests/           pytest + Flask Test Client
├── database/            schema.sql (tabele + PostGIS + indexuri GiST), seed.sql (categorii)
└── docker-compose.yml   PostGIS local pentru dezvoltare
```

Stare endpoint-uri: toate rutele din documentație sunt înregistrate. Funcționale încă din M1:
`GET /api/health`, `GET /api/categories`, `GET /api/pois` (GeoJSON, filtru `?category=`).
Restul returnează `501 Not Implemented` până la implementarea din M2; rutele protejate verifică deja
tokenul JWT (401) și rolul de administrator (403).

## 3. Baza de date

PostgreSQL + PostGIS, cu tabelele din diagrama bazei de date: `users`, `categories`, `points_of_interest`,
`neighborhoods`, `sample_points`, `analyses`, `favorites` (SRID 4326, indexuri GiST pe geometrii,
constrângeri de validare pe rol, ponderi, praguri și scoruri).

**Supabase (mediul comun):**
1. Proiect nou în Supabase → *Database → Extensions* → activați `postgis`.
2. *SQL Editor* → rulați `database/schema.sql`, apoi `database/seed.sql`.
3. *Connect → Session pooler* → copiați URI-ul în `backend/.env` ca `DATABASE_URL`.

**Local (Docker):** `docker compose up -d` → `postgresql://walkscore:walkscore@localhost:5433/walkscore15`
(schema și seed-ul se aplică automat).

Categorii inițiale (`seed.sql`): Educație (prag 2), Comerț (3), Recreere (1), Sănătate (2),
Transport public (3), fiecare cu pondere 20 → total 100.

## 4. Resurse GIS identificate

| Resursă | Endpoint | Folosită pentru |
|---|---|---|
| ArcGIS Basemap | `arcgis/streets` (Basemap Styles) – fallback `osm` fără cheie | harta de bază (F01) |
| ArcGIS Geocoding | `geocode-api.arcgis.com/.../GeocodeServer/findAddressCandidates` | adresă → coordonate (F04) |
| ArcGIS Service Area | `route-api.arcgis.com/.../ServiceArea_World/solveServiceArea` | izocrona de 15 minute (F06) |
| ArcGIS Travel Modes | `route-api.arcgis.com/.../GetTravelModes/execute` | modul „Walking Time” |
| OpenStreetMap (Overpass API) | `overpass-api.de/api/interpreter` | puncte de interes (F18, licență ODbL) |
| Limite cartiere | OSM (`boundary=administrative`, sectoare / `place=neighbourhood`) | `neighborhoods` (F23–F25) |

Etichete OSM propuse pentru categorii (aria `București`, `admin_level=4`):

| Categorie | Etichete OSM |
|---|---|
| Educație | `amenity=school\|kindergarten\|college\|university` |
| Comerț | `shop=supermarket\|convenience\|greengrocer\|bakery\|butcher`, `amenity=marketplace` |
| Recreere | `leisure=park\|garden\|playground` |
| Sănătate | `amenity=hospital\|clinic\|doctors\|pharmacy` |
| Transport public | `highway=bus_stop`, `railway=tram_stop`, `station=subway` |

### Cheia ArcGIS (notă din cerința M1)

Publicarea unui Feature Service e restricționată pentru conturile publice ArcGIS Online. Soluția aleasă:
**nu publicăm Feature Service** – punctele de interes stau în PostGIS și ajung în hartă ca GeoJSON din
backend (`GeoJSONLayer`). Cheia ArcGIS e folosită doar pentru servicii de locație (Basemap, Geocoding,
Service Area), disponibile în contul gratuit ArcGIS Location Platform:

1. https://developers.arcgis.com → *API keys* → *New API key*.
2. Privilegii: *Basemaps*, *Geocoding (not stored)*, *Routing → Service area*.
3. Cheia pentru backend → `backend/.env` (`ARCGIS_API_KEY`); niciodată în Git.
4. Pentru frontend (doar dacă vrem basemap ArcGIS): cheie separată, doar *Basemaps*, restricționată pe
   referreri (`http://localhost:4200`), în `environment.development.ts`.
5. Verificare: `cd backend && python -m scripts.check_gis`.

## 5. Verificări efectuate (07.12.2026)

- `pytest` backend: 8/8 teste trec.
- `ng build` + `ng test` frontend: build reușit, 2/2 teste trec.
- PostGIS 3.4 local (Docker): cele 7 tabele create, 5 categorii + 5 POI de test.
- API pornit: `/api/health` → database ok, PostGIS 3.4.3; `/api/categories`, `/api/pois?category=3,5`
  returnează date corecte; CORS permis pentru `http://localhost:4200`.
- Rămas: crearea cheii ArcGIS și a proiectului Supabase (necesită conturile echipei), apoi `check_gis`.
