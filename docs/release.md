# SPECTRE 0.1.0 implementation and release report

November 29, 2026 · Intel MacBookPro16,1

## Delivered

The local workstation supports JPEG, PNG and WebP intake, orientation normalization, CPU face detection, five measured landmarks, explicit selection for multi-face input, quality gating, aligned previews, and SFace embeddings. Comparison is limited to eligible references in the chosen consent registry or case. One native worker handles a vision job at a time.

The Kujo application implements encrypted enrollment and review, batch uploads, subject dossiers, duplicate detection, revocation, expiration, SQLite migrations, case text attachments, redacted case export, protected registry exchange, operational history, diagnostics, backups, cancellation and startup recovery. The browser implements actual landmark overlays, zoomed aligned comparisons, an event timeline, fullscreen and three presentation modes. The isolated demo includes eight deterministic scenarios. The original wordmark, SVG mark and macOS icon ship with the source.

## Measured on the target machine

Intel i7-9750H, 16 GiB RAM, macOS 26.6.2, Kujo 1.10.0, CPython 3.11.16 and OpenCV 4.13.0. The benchmark uses six authorized comparisons of one transformed 420×420 synthetic probe against a two-reference case, twelve local registry queries, four synthetic enrollments, and six synthetic display crops for the WebP study. Model checksum, file load and process startup were measured with the operating-system cache in its ordinary state. Hardware and the benchmark recipe are in the [raw results](benchmark-intel.json) and [reproduction script](../tests/benchmark.py).

| Measure | Observed |
| --- | ---: |
| Launcher to authenticated readiness | 887 ms |
| Idle Kujo server RSS | 12.7 MiB |
| Peak sampled server plus vision worker RSS | 213 MiB |
| Median of sampled per-job host CPU utilization | 35.62% |
| Median decode, resize and preview encode | 249.83 ms |
| Median detector checksum/load | 22.27 ms |
| Median face detection including landmarks | 58.09 ms |
| Median quality assessment | 2.48 ms |
| Median SFace checksum/load | 740.10 ms |
| Median alignment and embedding | 175.84 ms |
| Median eligible-reference comparison and candidate write | 5.45 ms |
| Median recorded job duration | 2,417 ms |
| Median local registry API round trip | 11.97 ms |
| Demo seed throughput | 26.42 reference enrollments/min |

The three active references used 20,008 encrypted payload bytes, or 6.67 KB per active reference, including the encrypted display thumbnail, feature, quality and digest. Their raw WebP thumbnails totaled 4,760 bytes. The independent size/quality sweep covered 96, 128, 160 and 224 px at WebP qualities 55, 75 and 90. At 128 px and quality 75 the measured median was 1,569 bytes and 36.05 dB PSNR against the same-size source. This is a codec measurement on six images. Inferencing always uses the aligned model input before display compression.

| Records, assuming one reference each | Projected encrypted reference payload |
| ---: | ---: |
| 1,000 | 6.67 MB |
| 10,000 | 66.69 MB |
| 100,000 | 666.93 MB |
| 1,000,000 | 6.67 GB |

These are decimal projections. They exclude SQLite records, pages and indexes, dossiers, cases, receipts, optional originals and backups. They do not establish throughput at any projected size.

At the fixture review threshold, 0 of 3 same-identity pair scores fell below threshold and 0 of 12 different-identity pair scores reached it. Three pairs fell within the shortlist-to-review inconclusive band. The same-identity pairs are variations of a single generated image. This test provides no population error rates or confidence estimates.

## Verification

- 18 automated Python tests passed across the native decoder and the real Kujo HTTP server. The demo test exercised eight result scenarios, including permission checks on ambiguous and revoked results. Tests covered selected face processing, EXIF, image rejection, encryption, local authorization, expiry, deletion, deduplication, protected transfer, backup, schema migration, review, receipt tampering, cancellation and restart.
- A separate idle-instance probe confirmed that the scheduled retention sweep deleted an expired subject without an API request.
- Interactive browser proof exercised unlock, local comparison and geometry, zoomed crops, manual review, history and receipts, selection among multiple faces, diagnostics, mobile layout and zero external browser requests. [Browser evidence](browser-verification.json)
- The repository includes an executable Kujo Eval suite and a Kujo Spec contract.

| Release check | Outcome |
| --- | --- |
| `make lint` | Kujo and JavaScript syntax passed |
| `./spectre models` | Both pinned ONNX digests verified |
| `kujo run ../eval/main.kujo run "$PWD/eval.json" --output-dir "$PWD/.eval" --summary-only` | Exit 0, 5/5 assertions passed |
| `../spec/scripts/spec validate contracts/workstation.spec.yml --strict --json` | Valid, zero warnings |
| `kujo run ../kennel/kennel.kujo -- validate` | Source package manifest valid |
| `lens check` desktop and mobile, including axe | Exit 0, zero accessibility violations in the locked shell |
| `shipcheck gate --dir "$PWD" --format json` | Exit 0, 14/16 checks passed. Two warnings cover the absence of CI and an automated formatter. |

The Lens performance trace measured first contentful paint at 580 ms on desktop and 608 ms on mobile. Those are single traces of the locked shell. The interactive Chromium run measured 904 ms first contentful paint and 3,677 ms from clicking Run scenario to the rendered candidate. The desktop screenshots are from the unlocked synthetic demo.

## Scope and known limitations

- This release is qualified on Intel macOS. Other architectures, signed native bundles, HEIC, the experimental model variant and cross-browser accessibility beyond Chromium need separate qualification.
- The exact comparison query rejects scopes over 2,000 references. Each job starts its own CPU worker and reloads models. Measuring persistent sessions and packed embeddings against the current privacy boundary is the primary performance follow-up.
- Synthetic scores cannot calibrate decisions about real people. Independent captures from a specifically approved, consenting cohort would allow estimation of threshold error and access to harder cases.
- The process worker is bounded and isolated by process lifetime. It shares filesystem identity with the local operator. The passphrase authenticates a package but operator verification of its issuer and consent remains necessary.
- Audit receipts authenticate the active chain. An external head checkpoint is necessary to detect full tail truncation or rollback. Local backups and browser memory remain subject to the retention constraints in [the privacy guide](privacy.md).
- Case attachments currently support retained text. Probe previews are transient and cannot be reopened from history. Protected case exports use redacted operational metadata, and protected registry export operates per subject.

## Kujo integration

Kujo provides the application service and all persisted business rules. RunLedger records release verification under `2026-11-29-codex-spectre-synthetic-release-verification-002`. The application uses transaction-bound HMAC receipts for operator operations. Eval, Spec, Lens and ShipCheck apply to local verification. Kennel describes the source package, while the bootstrap handles the hashed native dependencies. Dispatch, Workcell, Casefile, Watchdog, PackWrite, SSG, SiteKit and Providers were evaluated during discovery. The selected architecture avoids sending image bytes into agent-run artifacts or provider adapters. See the [audit and integration decisions](discovery.md) and [dependency inventory](dependencies.md).

For a local release, verify the source commit and model pins, run the Spec, Eval and browser checks, run ShipCheck, and preserve the reports and benchmark. Package source and the hashes separately from operator state. Keep operator databases, keys, backups and private receipts out of release bundles. Publication requires the project owner's approval.
