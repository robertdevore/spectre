# Operator and development guide

## Configuration

Start or initialize once to create `.state/live/config.json`. Demo uses `.state/demo/config.json`. Edit configuration while stopped and restart.

| Key | Default | Accepted |
| --- | --- | --- |
| `max_bytes` | 5242880 | 1024–5242880. The decoder also enforces 24 MP. |
| `thumbnail_size` | 128 | 96, 128, 160 or 224 |
| `thumbnail_quality` | 75 | 10–95, WebP encoder quality |
| `retain_original` | false | When true, enrollment can opt in per batch |
| `shortlist_threshold` | 0.39 | Nonnegative and below review threshold |
| `review_threshold` | 0.55 | Above shortlist threshold and at most 1 |
| `ambiguity_margin` | 0.08 | Greater than zero and at most 1 |

Configuration fingerprints accompany operations. Existing embeddings remain tied to the model contract. When upgrading the embedding model, use a separately verified migration and re-enrollment procedure.

## Workflows

- **Intake.** Drag and drop or select a JPEG, PNG or WebP. Analyze with no comparison, or choose an explicit authorized scope. If multiple faces are detected, select the matching labelled box from the list. An unusable image yields a recorded outcome instead of a forced match.
- **Enrollment.** Create a dossier with consent and expiry. Add individual references or batches of up to 30 images. A failed file is listed and later files continue. Consent is checked again before committing each reference. 
- **Cases.** Create an open case, add active subjects by ID, and click **Use in operations** to scope the comparison. Text, Markdown, JSON and CSV attachments up to 256 KiB need a retention authorization and expiration. View past work and associated receipts in its timeline.
- **Review.** Compare actual aligned face crops and read the raw model score. Confirm applies only to the top eligible candidate above the current review rule. Reject or mark inconclusive when the evidence warrants it. The decision is an operator label, separate from the model output.
- **Presentation.** Instant disables animation. Operational animates the intake and result display. Cinematic visibly replays recorded events and animates eligible portrait thumbnails as a group. Browser full screen is optional. Reduced-motion settings suppress the replay and CSS motion.

## Backup and restore

`./spectre backup` runs SQLite `VACUUM INTO` under the selected private state root and prints the resulting path. Preserve the storage key separately from snapshots in protected storage. To restore while preserving current state, initialize another private root with `--state-root`, stop that instance, and copy the snapshot to its mode directory as `spectre.sqlite`. Replace the new instance's `store.key` with the matching saved key in mode 0600. Retain the new instance's access code. Start on a different port and run the integrity check. Confirm that retained consent and expiration are still valid before using restored records.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Workstation fails to listen | Check `operator.log` under the selected state directory, then select an unused port with `--port`. Use the printed exact IPv4 address. |
| Model invalid or absent | Run `./spectre models`. Use `./spectre models-update` while stopped to fetch and reverify the pinned files. |
| Install fails to select a wheel | Check Intel macOS 14+, CPython 3.11 and the hashed lock. |
| No usable face | Review the exposure, minimum 48-pixel face size and blur warnings. Use a better consented image. |
| Registry scope too large | Link the intended subjects to a smaller authorized case and compare within that case. |
| Integrity verification fails | Preserve the state and matching key, stop using it, and inspect an authenticated backup. |

## Development and release

Use `kujo check server.kujo`, `node --check web/app.js` and `./spectre test`. Test state is temporary and never points to live data. Regenerate benchmark results with `./spectre bench`. To run browser verification, point `SPECTRE_PLAYWRIGHT` to an installed Playwright Core module and optionally set `SPECTRE_CHROME` and `SPECTRE_SCREENSHOTS`, then run `node tests/browser.cjs`. The harness uses its own seeded demo and asserts zero external browser requests.

Use the release checks and caveats in [the implementation report](release.md). Browser-based operation avoids a desktop runtime. The SVG mark ships as the favicon and assets/SPECTRE.icns supplies the macOS icon for local shortcuts or future packaging. HEIC was deferred because this pinned Pillow build has no native HEIC decoder and adding platform transcoding would require qualifying another image pipeline and temporary-data lifecycle.
