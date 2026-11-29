# Architecture

```mermaid
flowchart LR
  Browser[Local workstation] -->|HTTP loopback and operator code| API[Kujo server]
  API --> Jobs[Kujo job coordinator]
  API --> Registry[Kujo registry and case service]
  Registry --> SQLite[(SQLite encrypted fields)]
  Jobs -->|Bounded subprocess input| Native[OpenCV and Pillow CPU worker]
  Native -->|Measurements and embedding| Jobs
  Jobs -->|Eligibility and exact cosine ranking| Registry
  Native -->|Pinned ONNX| Models[YuNet and SFace]
  API --> Ledger[HMAC-linked receipts]
  Ledger --> SQLite
```

**Kujo** owns HTTP, operation state, scope and consent decisions, schema and persistence, review, case records, retention, comparisons, storage encryption and receipts. **Python** provides image decoding and ONNX inference through Pillow and OpenCV, OS metrics through psutil, scrypt for portable encrypted packages, and process lifecycle commands. **JavaScript** handles rendering and interaction, including canvas overlays sourced from the actual five YuNet landmarks. All assets, including synthetic demo data, can be served locally.

A job claims the single vision slot in a durable SQLite transaction. The API then runs a time-bounded child outside the transaction. Status polling and cancel can run concurrently. Cancelling commits a cancellation decision immediately and discards any eventual worker output. The child may finish up to its deadline. Startup recovers interrupted jobs into terminal state. Display modes use timestamps and data produced by the service. Cinematic replay has its own label, and reduced-motion suppresses it. Candidate computation completes independently of the animation and HTTP clients can fetch the operation separately by ID.

Inference normalizes EXIF orientation, downsamples to 960 px on the long edge, and detects face bounds and five points. Crop sharpness, exposure and face size gate SFace. A selected face is aligned to 112×112 before computing its unit-normalized 128-value embedding. Display thumbnails resize the aligned crop independently. Comparison evaluates all eligible references within the selected scope (maximum 2,000), keeps the highest reference per subject, and returns up to eight shortlisted subjects.

The defaults use raw cosine shortlist 0.39, review 0.55 and minimum gap 0.08. Below-shortlist results are recorded as no candidate. A short gap between the top two or an intermediate score yields inconclusive. Scores express similarity. They have no population-level probability calibration.

## Database

SQLite uses transactional migrations and schema version 4. The application opens per-request connections with foreign keys, bounded busy timeout, rollback journals and secure deletion enabled.

| Tables | Data |
| --- | --- |
| `subjects`, `refs`, `job_subjects` | Encrypted dossier profiles, embeddings, compact WebP, quality, digests and optional originals, plus enrollment links and eligibility fields |
| `cases`, `case_subjects`, `artifacts` | Encrypted case text and attachments with expiration, plus explicit subject membership |
| `jobs`, `candidates`, `events` | Scoped operation metadata, encrypted measured summary, reference IDs and encrypted scores and operator decisions |
| `receipts`, `settings` | Minimal HMAC-linked receipt payloads and integrity/retention check timestamps |

Subject revocation removes references and associated comparisons, and case unlinking removes case results for that subject. Expiration and deletion cascade to reference and candidate rows. Public-facing error text is bounded and filtered. No backend response includes an embedding except inside the authenticated, encrypted registry package ciphertext.

## Local API v1

Use JSON `POST /api/v1` with `Content-Type: application/json` and `X-Spectre-Access`. Request bodies are `{"action":"…","data":{…}}`. The local Host header must match the bound `127.0.0.1:PORT`. If present, Origin must match. Responses are JSON, access/session actions return 401 or 403, domain and validation errors return 422. A successfully recorded failed job returns 200 with status `failed` and an error. The unauthenticated `GET /health` returns a liveness indicator and a per-start random identity used to verify the launcher reached its own process.

| Actions | Data |
| --- | --- |
| `state`, `telemetry`, `diagnostics`, `verify`, `portraits`, `cases` | Empty object |
| `job` | Client-generated UUID `id`, base64 `image`, optional `face` (zero-based), `kind` (`analyze` or `enroll`), `scope` (`analysis`, `case` or `registry`), `authorized`, `subject` (enrollment), `case_id`, `retain_original` |
| `operation`, `cancel`, `receipts` | Operation `id`. Empty ID lists recent receipts |
| `review` | Operation `id`, candidate `ref`, `decision` (`confirmed`, `rejected`, `inconclusive`) |
| `history` | Optional `kind`, `status`, `case_id`, Unix `after` and `before`, `offset` |
| `registry`, `subject` | Registry filters `search`, `status`, `offset`, or a subject `id` |
| `subject_create`, `subject_update`, `subject_status` | Name, alias, notes. Create adds `consent`, `consent_record`, `scope`, `days`. Update accepts `id`. Status accepts `id` and `status` |
| `case`, `case_save`, `case_link` | `id`. Save supports `title`, `description`, `notes`, `status`. Link accepts `subject` and optional `remove` |
| `artifact_add`, `artifact_get`, `artifact_delete` | Attach `case_id`, `name`, `contents`, `days` and `authorized`. Get and delete accept `id` |
| `export_subject`, `export_case`, `import_subject` | Export accepts `id` and `phrase`. Import accepts `package`, `phrase` and `authorized` |
| `fixture`, `demo_reset` | Fixture accepts `name`. Reset takes an empty object. Both require demo mode |

A normal live job returns a sanitized preview, geometry and optionally an aligned crop. Reopening returns the persisted job summary and current eligible candidates. Events reflect completed steps. Steps performed together in the child are recorded upon its return. A face selection request requires resubmission of the original bytes with the selected index. This avoids a server-side pending-image cache.

![Local diagnostics and checksum verification](diagnostics.png)
