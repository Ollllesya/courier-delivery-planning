# Marshrut — last-mile delivery planning

Information system for planning last-mile courier delivery: a web app for the dispatcher, an iOS app for couriers and a server with the route-planning module.

- `backend/` — server (Python 3.12, FastAPI, PostgreSQL)
- `web/` — dispatcher web app (React, Vite)
- `mobile/` — courier iOS app (Swift, SwiftUI)

## Requirements

Docker Desktop, uv, Node.js 18+, Xcode 26.

## Run

**Server**

```bash
cd backend
cp .env.example .env   # set POSTGRES_PASSWORD, JWT_SECRET (16+ characters) and the same password in DATABASE_URL and TEST_DATABASE_URL
uv sync
make db migrate seed   # database in Docker, tables, demo data
make osm-graph         # once: road graphs from OpenStreetMap (internet, a few minutes)
make run               # http://127.0.0.1:8000, API docs at /docs
```

**Web app**

```bash
cd web
cp .env.example .env.local   # optional: VITE_GOOGLE_MAPS_API_KEY for Google Maps
npm install
npm run dev                  # http://localhost:5173
```

**Mobile app**: open `mobile/diploma.xcodeproj` in Xcode and run it on an iPhone simulator (server at http://127.0.0.1:8000).

## Demo accounts

| Role | Login | Password |
|---|---|---|
| Dispatcher (web) | `dispatcher` | `dispatcher123` |
| Courier (iOS) | `+380672145510` | `courier123` |

## Tests

`make test` in `backend`, `npm run test` in `web`.
