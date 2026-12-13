# WalkScore15 – Harta orașului de 15 minute pentru București

Aplicație web GIS (three-tier) care analizează accesibilitatea pietonală a unei locații din București
la serviciile esențiale (educație, comerț, recreere, sănătate, transport public) și calculează un scor 0–100.

**Echipa KarateKids** – Păunescu Mihai-Ionuț (lider), Stoenescu Constantin-Andrei · 343C5

| Nivel | Tehnologii |
|---|---|
| Frontend | Angular, TypeScript, ArcGIS Maps SDK for JavaScript |
| Backend | Python, Flask, Flask-JWT-Extended, bcrypt, Psycopg |
| Date | PostgreSQL + PostGIS (Supabase) |
| Servicii GIS | ArcGIS Basemap, Geocoding, Service Area; OpenStreetMap |

## Pornire rapidă

Cerințe: Node.js 22+, Python 3.12+, Docker (opțional, pentru DB locală).

```bash
# 1. Baza de date locală (sau Supabase – vezi docs/M1-setup.md)
docker compose up -d

# 2. Backend  →  http://localhost:5000/api/health
cd backend
python -m venv .venv
.venv\Scripts\activate          # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env          # Linux/macOS: cp; completați valorile
python run.py

# 3. Frontend  →  http://localhost:4200
cd frontend
npm install
npm start
```

Teste: `cd backend && pytest` · `cd frontend && npx ng test --watch=false`

Puncte de interes din OpenStreetMap (după ce baza de date e configurată):
`cd backend && python -m scripts.import_osm`

Detalii despre setup, baza de date și resursele GIS: [docs/M1-setup.md](docs/M1-setup.md).
Implementare (M2): [docs/M2-implementare.md](docs/M2-implementare.md).
