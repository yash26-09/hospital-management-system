# Seva Hospital — Digital Case Papers & Consent

Replaces the clinic's hand-filled paper case papers and consent forms with a
digital system: staff fill forms in the browser, attach consent photos/videos,
and pull up a patient's full history in one place.

---

## Why a monorepo

Frontend and backend share one contract that changes constantly during this
build — the form schema shape (`backend/app/services/form_engine.py` ↔
`frontend/src/types/form-schema.ts`). Two repos would mean every schema change
is a cross-repo PR dance. One repo, two independently deployable apps, one
`docker compose up`.

```
seva_hospital/
├── backend/                 FastAPI + async SQLAlchemy + Alembic
│   ├── app/
│   │   ├── core/            settings, JWT, password hashing
│   │   ├── db/              declarative base, async session
│   │   ├── models/          users, patients, form_schemas, form_instances, media_assets, audit_logs
│   │   ├── schemas/         Pydantic request/response models
│   │   ├── services/        form_engine, storage (R2), thumbnails, pdf, audit
│   │   ├── api/v1/routes/   auth, users, patients, form-schemas, form-instances, media, audit-logs
│   │   ├── templates/       one Jinja template that prints ANY form
│   │   ├── seeds/           form definitions (the OPD case paper lives here)
│   │   └── cli.py           seed / create-user / import-schema
│   ├── alembic/             migrations
│   └── tests/
├── frontend/
│   └── src/
│       ├── app/             App Router pages
│       ├── components/
│       │   ├── form-engine/ THE generic renderer + one file per field type
│       │   └── ui/          shadcn-style primitives
│       ├── lib/             api client, upload client, zod-from-schema
│       └── types/           form schema contract (mirrors the backend engine)
├── infra/Caddyfile          HTTP/2 + compression at the edge
└── docker-compose.yml
```

---

## Running it

Python is not required on the host — everything runs in Docker.

Configuration lives in two gitignored files: `backend/.env` (all API settings,
plus the production-only values at the bottom) and `frontend/.env.local`
(`NEXT_PUBLIC_API_URL`). Fill in the R2 keys in `backend/.env` for media
upload; everything else works without them.

```bash
docker compose up --build
```

The API container waits for Postgres, runs `alembic upgrade head`, seeds an admin
user and the starting form schemas (`opd_case_paper`, `ipd_case_paper`,
`photo_video_consent`), then serves with reload.

Host ports are 3010 / 8010 / 5434 rather than the usual 3000 / 8000 / 5432,
because other projects on this machine already hold those. Change them in
`docker-compose.yml` if you want the conventional ones. The browser only talks to
the web port: in dev, Next forwards `/api/*` to the API container.

| | |
|---|---|
| Web | http://localhost:3010 |
| API docs | http://localhost:8010/docs |
| Postgres | localhost:5434 |
| First login | `admin@sevahospital.in` / `changeme123` — **change this** |

Useful commands:

```bash
docker compose exec api alembic revision --autogenerate -m "add x"
docker compose exec api alembic upgrade head
docker compose exec api pytest
docker compose exec api python -m app.cli create-user dr@sevahospital.in pw123456 doctor "Dr Jayshree Nikam"
docker compose exec api python -m app.cli import-schema forms/discharge_summary.json
docker compose --profile edge up          # exercise the Caddy edge locally
```

---

## Deploying

`docker-compose.prod.yml` is the production stack: Postgres, the API, the built
Next.js app, Caddy (automatic HTTPS), and a nightly database backup. It runs on
any Linux server with Docker, e.g. an Oracle Cloud Always Free ARM VM - every
image used has an arm64 build.

**1. Server.** Install Docker, clone the repo, open ports 80 and 443, and point
your domain's DNS (an `A` record) at the server's IP.

**2. `backend/.env` on the server.** Same file as in dev, with these changed:

| Setting | Value |
|---|---|
| `DOMAIN` | your domain, e.g. `seva.example.in` - Caddy gets the certificate for it |
| `POSTGRES_PASSWORD` | a random value |
| `JWT_SECRET` | a random value, 32+ characters |
| `FIRST_ADMIN_PASSWORD` | a strong password, 12+ characters |
| `R2_*` | real keys, and a production bucket in `R2_BUCKET` |

Generate random values with `python3 -c "import secrets; print(secrets.token_urlsafe(48))"`.
Outside `ENV=local` the API **refuses to start** with the shipped JWT secret or
admin password, so a forgotten default fails loudly instead of going live.

**3. Start it.**

```bash
docker compose -f docker-compose.prod.yml --env-file backend/.env up -d --build
```

**4. Allow browser uploads to R2** (once per bucket). The browser uploads
straight to R2, which blocks it until the bucket's CORS policy allows your site:

```bash
docker compose -f docker-compose.prod.yml --env-file backend/.env \
  exec api python -m app.cli r2-cors https://seva.example.in
```

**5. Log in and change the admin password** in the app.

Notes:

- Only Caddy is reachable from outside. Postgres and the API publish no ports,
  and the web app calls the API on the same origin (`/api/v1`), so there is no CORS.
- `NEXT_PUBLIC_API_URL` is baked into the web bundle **at build time** (a Docker
  build arg, default `/api/v1`). Changing it means rebuilding the `web` image.
- Secrets never enter an image: both apps have a `.dockerignore` that excludes
  `.env*`. Containers read `backend/.env` at runtime.
- **Backups** land in `./backups` (gitignored - they are patient records) every
  24 h and are kept for `BACKUP_KEEP_DAYS` (default 14). They sit on the same
  server as the database, so they protect against mistakes and corruption, not
  against losing the server - **copy them off-site** (e.g. to a separate R2
  bucket). Restore:

  ```bash
  docker compose -f docker-compose.prod.yml exec -T db \
    pg_restore -U seva -d seva --clean --if-exists < backups/seva-YYYYMMDD-HHMMSS.dump
  ```

- Update to a new version: `git pull`, then the same `up -d --build`.
  Migrations run automatically when the API starts.

---

## The UI

The home page is **Patients** (`/patients`): unfinished forms across all patients,
then the patient list, which the top-bar search also opens. A "casepaper" is a
`form_instance` seen from the front desk: one filled sheet, one patient, one date.

**The Casepaper Ledger is hidden for now.** Its page and detail panel are kept,
unrouted, in `frontend/src/app/(app)/_casepapers/` (a leading `_` makes an App
Router folder private) and `components/casepapers/`. The `GET /casepapers` API
stays live - the unfinished-forms list uses it. To bring the ledger back: rename the folder
to `casepapers`, and restore its sidebar entry in `components/shell/nav-items.ts`
(plus, optionally, the home redirect and the top-bar search target). How it works:

- Every ledger row is built by **one joined query** (`GET /casepapers`) over
  form_instance + patient + author + schema. A ledger that fans out into a
  request per row is the classic way these screens get slow, and the query never
  ships the `data` JSONB.
- Filters (date range, case type, status, doctor, text) and pagination all run
  server-side; the text box is debounced.
- The **detail panel** loads the full record only when a row is opened, and the
  History tab only when that tab is opened.
- Casepapers carry a human number, `CP-2026-00125`, from a Postgres sequence -
  not a `COUNT(*)`, because two concurrent saves must not land on one number.
- Screens that do not exist yet (Appointments, Reports, Doctors, Staff,
  Settings) render greyed out in the sidebar rather than leading to a dead end.

## The form engine

This is the decision the whole system rests on. There is **no table, route, or
React component per form**. A form is a JSON definition stored in
`form_schemas.definition`; a filled form is one row in `form_instances` with a
`data JSONB` column.

Adding one of the doctor's paper forms is an INSERT:

```bash
docker compose exec api python -m app.cli import-schema my_new_form.json
```

Three files know about field types. Adding a *new field type* means touching all
three; adding a new *form* means touching none:

| | |
|---|---|
| `backend/app/services/form_engine.py` | schema contract + authoritative validation |
| `frontend/src/types/form-schema.ts` | the same contract in TypeScript |
| `frontend/src/components/form-engine/field-renderer.tsx` | type → input |

Supported field types: `text`, `textarea`, `number`, `integer`, `date`, `time`,
`datetime`, `select`, `radio`, `checkbox`, `checklist`, `yes_no_grid`, `table`,
`signature`, `media`, `consent_text`, `static_text`, `diagram`, `divider`.

The ones that exist because the paper forms demanded them:

- **`table`** — dynamically added rows (prescription tables, medication grids,
  investigation lists, round charts). The paper has a fixed number of printed
  lines; the digital version must not.
- **`consent_text` + `signature`** — a read-only block of legal text the patient
  is shown, then a signature. Several forms are exactly this shape.
- **`yes_no_grid`** — risk factors, systemic review, pre-op checklist.
- **`media`** — see below.

### Multi-page forms

A section carries a `page` number. One page renders as a plain form; more than
one turns the renderer into a wizard - one printed sheet per step, with
**Save & next** and **Fill remaining later** - and puts a page break in the PDF.
This mirrors the paper pad: the front sheet is filled today, the continuation
sheet when the patient comes back.

### Registration is the form header (`maps_to`)

The OPD sheet already prints the patient's name, address and mobile at the top,
so "New patient" opens the case paper itself rather than a separate registration
dialog. A field carrying `"maps_to": "phone"` writes the patient record as well
as the form. `maps_to` is checked against an allowlist of patient columns - a
schema is data, and data must not be able to name any column it likes.

- `POST /patients/intake` creates the patient **and** the draft case paper in one
  transaction, so a half-filled sheet never leaves an orphan patient row.
- Later saves `PATCH` the same draft, so "Save & next" cannot duplicate records.
- Correcting the name or mobile on the form corrects the patient record too;
  MRN is deliberately excluded, since renumbering a patient is not a form edit.

### Schema versioning

Editing a schema that already has filled instances **publishes version N+1**
instead of mutating version N, so a form signed last month still renders the way
it was signed. `form_instances` pins both `form_schema_id` and `form_version`.

---

## Consent → media unlock

The photo/video consent forms are the link between "sign this" and "upload
that", not a generic attachment button. A form schema carries
`unlocks_media: true`, and the rule is enforced on both sides:

- **Frontend** — the `media` field stays locked until the form has been saved
  *and* a signature name has been entered.
- **Backend** — `POST /media/upload-init` rejects a `form_instance_id` whose
  schema is not flagged `unlocks_media`.

---

## How files move

Bytes never pass through FastAPI.

```
upload:    browser → POST /media/upload-init → presigned PUT → browser PUTs to R2
                   → POST /media/{id}/complete → thumbnail queued in the background
view:      browser → GET /media/{id}/view → short-lived signed GET → browser loads from R2
download:  same, signed with Content-Disposition: attachment
```

- Files ≥ 50 MB (config: `MULTIPART_THRESHOLD_BYTES`) use multipart with
  per-part presigned URLs, uploaded sequentially — parallel parts make a single
  large video *slower* on a thin clinic uplink and far likelier to time out.
- Every image and video gets a thumbnail at upload time (Pillow / FFmpeg).
  Gallery screens load only thumbnails; the original is signed on demand.
- **Deviation from the brief:** thumbnails render in a plain `<img>`, not
  `next/image`. Presigned URLs carry a rotating signature, so the optimizer
  would miss its cache on every request and proxy each thumbnail through the
  Next server — exactly the bottleneck the brief rules out. The thumbnails are
  already resized server-side at upload, so there is nothing left to optimize.
  `next.config.ts` still allowlists the R2 host, so switching back is one line
  if you move to a stable CDN domain in front of the bucket.
- Videos play in a native `<video>` against R2, so range requests let playback
  seek without downloading the whole file.
- The one exception is generated PDFs (`GET /form-instances/{id}/pdf`), which
  are small and stream straight back.

---

## Auth & roles

Stateless JWT — access token (12 h) + refresh token (30 d), no session table.
Roles are `doctor`, `staff`, `admin`, with `admin` implicitly satisfying every
guard. The role column exists from day one even though only doctor/staff are
used now.

| Guard | Who |
|---|---|
| `require_clinical` | doctor, staff (+admin) — patients, forms, media, uploads |
| `require_doctor` | doctor (+admin) — publish schemas, soft-delete records |
| `require_admin` | admin — users, audit log, patient delete/restore |

---

## Built for the admin panel that doesn't exist yet

Three things that are cheap now and impossible to backfill later:

1. **Role column** on users from day one.
2. **Audit log** — every login, create, update, view, download, upload and PDF
   export, with actor, IP and timestamp. Already readable at
   `GET /api/v1/audit-logs`.
3. **Soft deletes** — `deleted_at` on patients, forms, media and schemas.
   Nothing is ever hard-deleted; R2 objects stay put so a soft-deleted file can
   be restored or audited.

---

## Performance decisions

- Every route is `async def` end to end over `asyncpg`. No sync SQLAlchemy calls
  in an async route.
- boto3's `generate_presigned_url` is a local signing computation with no
  network I/O, so it is safe to call directly from an async route. Every call
  that *does* hit the network (multipart create/complete, `head_object`) goes
  through `anyio.to_thread`.
- Long clinical forms use uncontrolled RHF inputs, so typing re-renders nothing.
  `visibleWhen` subscribes to one field via `useWatch`, not the whole form.
- List endpoints return narrow row shapes — the patient list never ships
  `data JSONB`, and the media list signs thumbnails only.
- Indexes: trigram GIN on `patients.full_name` for the search box, GIN on
  `form_instances.data` for future JSONB queries, composite
  `(patient_id, created_at)` for the timeline.
- Caddy terminates with HTTP/2 + zstd/gzip.

---

## Open questions for the doctor

1. **Consent wording to confirm.** Consent text is transcribed from photographs
   of the printed forms. Two spots need checking against a clean printed copy:
   the IPD folder's admission `संमती पत्र` (transcribed from an enlargement),
   and the words "पण ते टाळण्यासाठी" in clause 5 of the
   surgery consent (partly covered by handwriting). Each seed module's docstring
   lists the few obvious misprints that were corrected.
2. **Drawn signatures.** The MVP captures a typed name + relation + date. The
   paper forms take a pen signature or a thumb impression. Is typed sufficient
   for the clinic's records, or is a canvas-drawn signature needed before go-live?
3. **Marathi.** The schema supports `label_mr` / `title_mr` / `text_mr` on every
   field, and the PDF prints both. Should the UI itself be bilingual, or is
   English UI + bilingual print enough?
4. **MRN format.** Currently `SEVA-YYMM-0001`, restarting monthly. If the clinic
   already has a numbering scheme on the paper registers, we should match it
   before any real patient is entered.

---

## Deliberately not built yet

Per the brief — add only on evidence of need: Celery/Arq + Redis (background
work is `BackgroundTasks` for now), Playwright E2E, MinIO (use a real R2 dev
bucket), and the admin panel UI (the data it needs is already being recorded).

## Next step

All the clinic's paper forms in `Seva hospital Forms.pdf` are digitised - 17
seeded schemas in `backend/app/seeds/`:

| Category | Forms |
|---|---|
| `opd` | OPD Case Paper (registers the patient) |
| `ipd` | IPD Admission Case Paper, Admission & Discharge Record (annexures अ-ड), Daily Round Sheet, Advice & Treatment Sheet, Medication Sheet |
| `clinical` | First Consultation Report, Systemic Review, Investigation Sheet, Consultant's Notes |
| `consent` | Photo/Video Consent (unlocks media), B.T. Consent, Surgery & Anaesthesia Consent, Operation / Procedure Consent |
| `surgery` | Pre-operative Checklist, Operation Record, Operation Notes |

The five sheets from the October 2024 paediatric surgery camp (SVKM letterhead)
are general Seva forms here, by the clinic's decision, and print on Seva's
letterhead. Only the OPD/IPD case papers write the patient record (`maps_to`);
every other form takes the patient's details from the record.

`python -m app.cli seed` adds any seeded form a database is missing, so a
deploy picks new forms up automatically.
