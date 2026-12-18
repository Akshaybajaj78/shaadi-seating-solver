# Shaadi Studio — Wedding seating planner

A redesigned local wedding planning application built on the original Shaadi Seating Solver (Winter Hacks 2026 · team code4DNXFE). The original solver, seed data, domain models and MIT license are retained.

## Start here

Python 3.10+; no npm, external packages or build step required. From the extracted project root:

```bash
python3 run.py
```

Open **http://127.0.0.1:8000/** (not a direct HTML file or Live Server). Stop other processes using port 8000 before running, or use `python3 run.py --port 8001` and open the matching URL. The alternative command is `cd backend && python3 -m seating.api`.

1. The public landing page offers Log in and Get started.
2. Create an account with your own name, email and password (8–128 characters). No seeded credentials or preset account exist.
3. New workspaces have zero guests and zero tables. Add guests in Guest list, or import a one-column CSV of names. Edit or delete guests using row actions.
4. Add tables in Seating planner or from the Venue floor plan element palette. Configure capacity, shape, warmth, draught and accessible slots.
5. Click Optimize seating when sufficient seats are available. Pin guests manually by dropping them onto a table or using their assignment dialog. Changes to guest/table details invalidate the old plan, so optimize again.
6. Arrange furniture in the floor plan: choose a table or decor type, enable Arrange furniture and drag items. Click Done arranging to inspect tables; edit/delete via the table dialog. Default stage, dance floor and plants are decorative starting elements, not guest or table records.
7. Sign out to return to the landing page. Sign back in to restore your saved guests, tables and seating plan.

Demo data is optional: Settings → Load sample wedding. This replaces your workspace after confirmation. Reset clears it. The landing page's furnished preview is illustrative only.

## Storage and authentication

The local Python server stores accounts, hashed passwords (PBKDF2-HMAC-SHA256 with per-account salts), sessions and each user's guest/table/solver data in `backend/shaadi.sqlite3`. It uses an HttpOnly, SameSite session cookie and rejects unauthenticated event requests. Do not commit the SQLite file; it is ignored by Git. Set `SHAADI_DB` to choose an alternate database file. Wedding display settings, furniture positions and decor are stored in browser localStorage namespaced by account ID, so they survive refresh in the same browser but do not sync between devices.

The local server is intentionally bound to 127.0.0.1. It is a development server, not a hardened internet-facing auth service. There is no email verification, password recovery, rate limiting, production HTTPS configuration, multi-event support, or custom relationship-rule editor. The original AWS Lambda/SAM/Amplify files remain in the repository for reference; they implement the old demo API and are **not compatible with the new authentication and CRUD endpoints without migration**. Do not deploy this frontend against that old API. See DEPLOY.md for the original architecture, not an updated production deployment guide.

## Tests

```bash
cd backend
python3 -m unittest discover -v
cd ..
node --check frontend/app.js
```

Verified: nine original solver tests, JavaScript syntax, HTTP static assets, authenticated CRUD for guests and tables, account isolation, session logout/login, invalid password rejection, solver assignment and pins, SQLite persistence across server restarts, optional demo/reset. Browser navigation was blocked by the execution environment, so visual layout and click/drag interactions still need testing locally.

## Project structure

- `run.py`: simple root launcher.
- `frontend/`: landing, registration, login and eight-page workspace (HTML/CSS/JS).
- `backend/seating/api.py`: local authenticated JSON API.
- `backend/seating/solver.py`, `models.py`, `seed.py`: original optimization engine and optional demo.
- `backend/tests/`: original solver tests.
- `infra/`, `amplify.yml`, `backend/seating/lambda_handler.py`: original AWS infrastructure, retained for future migration.

## Shaadi Studio V3 — multi-event wedding workspace

Start from this directory with `python3 run.py` and open <http://127.0.0.1:8000/>. No npm install or third-party Python package is needed for local operation. Python 3.10+ and a modern browser are required. Use `python3 run.py --port 8001` if the default port is busy.

### New modules

- **Wedding events:** Create, switch, delete and edit separate events. Optionally copy the current guest list and relationship rules. Each event owns its own tables, seating plan, preferences, venue, expenses, vendors and timeline.
- **Guest directory:** Bride/groom side, guest category, contact details, diet, notes, confirmed/pending/declined RSVP, searchable metadata, multi-select deletion and complete CSV import/export. Pending and declined guests are excluded from optimization. CSV import warns about duplicate names; duplicate names are allowed because different people can share a name.
- **Relationships:** Set or replace a pair rule (apart is a hard constraint, together is a weighted preference). Remove rules. Existing rules are cleared when the referenced guest is deleted.
- **Compare plans:** Generate four solver-based alternatives (family, comfort, balanced, minimal changes). Compare family-pair cohesion, warm and sheltered seating, occupancy, and stability against the previous plan. N/A is used where a metric has no applicable baseline. Inspect assignments and apply a plan only if it has zero hard violations. A heuristic solver cannot guarantee finding a feasible solution even if one exists.
- **Venue editor:** 2D drag/drop, dimensions, rotation, scaling, duplication, grid and snap, undo/redo of layout changes, templates, approximate table-overlap count, and server-side layout saving. Select Arrange furniture to move or select elements, then Save layout. Table creation/deletion is separate from layout-only undo. Duplicate a table creates a real additional seating table. The physical scale and collision estimates are illustrative, not building-code or accessibility certification.
- **3D venue:** Dependency-free projected 3D scene with orbit, elevation and zoom. Shares furniture and positions with the 2D planner. Edit in 2D; this is a stylized 3D preview, not a photorealistic CAD application.
- **Budget:** INR budget, estimated/actual/paid costs, remaining amount and expense CRUD. Vendor quotes are separate and do not automatically become expenses.
- **Vendors:** Names, services, contacts, quotes, booking status and notes.
- **Timeline:** Date, time, owner, status, notes and chronologically ordered activities.
- **Assistant:** Local exact-name pair-rule helper or optional Groq LLM. Proposed relationship rules are validated by the backend and require explicit confirmation to apply; no arbitrary tool calls or automatic seating changes.

### Optional Groq LLM

Obtain a Groq API key and select a currently supported JSON-mode chat model in your Groq console. Set these variables in the same terminal before launching:

```bash
read -rsp 'Groq API key: ' GROQ_API_KEY; echo
export GROQ_API_KEY
export GROQ_MODEL='your-supported-model-id'
python3 run.py
```

Without both settings the local rule helper remains available. It recognizes explicit full names and a together/apart request. When configured, submitting a prompt sends the request and guest IDs, names and families to Groq; contact fields and account credentials are not sent. Only use the external provider if you have permission to share those guest details. Live Groq calls have not been verified because no API credentials were supplied. Never put API keys in source code or commit them.

### Upgrading V2 and persistence

Back up your V2 `backend/shaadi.sqlite3` before upgrading. Stop the V2 server, copy that database into the new `backend/` directory (or set `SHAADI_DB` to its absolute path), then run V3. Existing accounts and backend guest/table/plan data are migrated to a default event on first access. V2 browser-only venue layouts and wedding metadata are not automatically migrated; record them before upgrading and recreate or save them in V3. No demo guests are installed by default. The original sample wedding remains optional; loading it or resetting an event replaces that event's data, including the new modules.

Layouts are saved to the account's event on the server, so a second device accessing the **same** server and account sees the saved layout on refresh. Changes are explicitly saved, not live multiplayer synchronization. Revision checks reject stale layout writes. If a layout conflicts, refresh before retrying. Local default binds to loopback; a public cloud service is not provisioned in this ZIP. For trusted local-network testing only, `python3 run.py --host 0.0.0.0 --port 8000` exposes the service on the network; avoid sending real guest data over unencrypted HTTP. See V3_DEPLOY.md for deployment considerations.

### Verification

```bash
cd backend
python3 -m unittest discover -v
python3 tests/integration_studio.py
```

The original nine solver tests and standard-library HTTP integration suite passed. JavaScript syntax checks and fixture-based Chromium rendering of all 15 workspace pages, the guest form and both venue views passed. Direct live-browser navigation to localhost was blocked by the test environment, so full click-through interaction against the live server is not verified. The existing AWS Lambda/SAM files are preserved for reference; they do not implement the new local V3 account/event APIs.
