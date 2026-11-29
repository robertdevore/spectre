# Phase 0 · Ecosystem and hardware audit

Host inspected on 2026-11-29: Intel Core i7-9750H, 16 GiB, x86_64 Darwin 25.6.0, Python 3.11.16, Kujo 1.10.0. No accelerator required. The surrounding workspace is a collection of independent projects, so SPECTRE is an independent Git repository.

| Local source | Revision | Decision |
| --- | --- | --- |
| Kujo | b2731c34 | Loopback HTTP, routing, bounded child process execution, consent and retention policies, SQLite, transactions, AES-GCM, HMAC, job orchestration |
| SSG | 8f1d56c | Consider for a future published manual. Dynamic workstation serves static assets directly. |
| SiteKit | 754c12f | Existing widgets assume a build pipeline. The application uses native browser controls and plain JS. |
| Dispatch | 18b5c73 | Evaluate for release and benchmark workflows. Request-specific image bytes must stay in memory and outside Dispatch artifacts. |
| Workcell | bc3f47a | Git execution isolation is separate from image decoder sandboxing. Use a bounded child process for initial inference. |
| RunLedger | ab0ec5d | Capture verification runs. Operational receipts are HMAC authenticated and committed with the action in SQLite. |
| Eval | 099aa25 | Executable acceptance suite against local synthetic fixtures. |
| Spec | cd548f6 | Machine-readable acceptance contract. |
| Lens | 20071d8 | Browser-side local checks and screenshots where supported. |
| Watchdog | 9f3005d | Designed for provider and agent telemetry. Native workstation metrics avoid an additional service and sensitive event replication. |
| Casefile | 92e1d9b | Plaintext debugging bundles suitable for sanitized failure summaries. Case records and evidence stay in SQLite. |
| PackWrite | b846753 | Agent execution packs are distinct from operator evidence and encrypted registry exchange. |
| ShipCheck | 7eedd9e | Release gate for build verification. |
| AI SDK / Providers | 4316452 | Provider chat/embedding abstractions target different model contracts. Native inference runs fully offline. |

Use Pillow for bounded decoding, EXIF orientation, and WebP. Use OpenCV DNN's CPU backend for ONNX YuNet and SFace. Standalone ONNX Runtime would still need image decoding, tensor preprocessing, NMS and alignment implementations. OpenCV bundles tested implementations of those operations. Begin with one bounded worker, explicit face selection, compact reference storage, and consent checks in the same transactions as comparison and review.
