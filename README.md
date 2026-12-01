# SPECTRE

<img src="web/mark.svg" width="60" alt="">

A local biometric workstation for face analysis and comparison against an explicitly authorized registry. SPECTRE runs YuNet and SFace on the CPU, stores compact encrypted references, and records operator decisions and operation receipts. It has a separate synthetic demo.

![SPECTRE operations center with a synthetic case and measured landmarks](docs/operations.png)

## Installation

Download and extract the source archive for [SPECTRE v0.1.0](https://github.com/robertdevore/spectre/releases/tag/v0.1.0), or check out the `v0.1.0` tag. Run the commands below from the source directory.

Use Intel macOS 14 or later, Python 3.11, Kujo 1.10.x on `PATH`, and a current desktop browser. The hashed installation lock targets Intel macOS. Installation fetches the locked wheels and the pinned model artifacts once. Runtime use is offline.

```sh
./spectre install
./spectre init
./spectre start
./spectre access
./spectre open
```

Paste the access code into the workstation at the printed loopback address. Keep the operator code and storage key private.

## Usage

Create a subject in **Registry** with consent, scope and expiration, then open the dossier and enroll one or more reference images. In **Operations**, upload a probe. For comparison, select an authorized case or the authorized registry, then attest that you may compare the probe. Select a face explicitly if more than one is detected. Compare the aligned crops, review the raw cosine score, and record a decision.

**History** opens recorded metadata and candidate results while the underlying references remain eligible. **Diagnostics** verifies the database, receipt chain and installed model artifacts. Probe images and probe embeddings are transient by default. The application supports JPEG, PNG and WebP up to 5 MiB and 24 megapixels.

### Synthetic demonstration

```sh
./spectre seed --mode demo
./spectre start --mode demo
./spectre access --mode demo
./spectre open --mode demo
```

Choose a scenario in Operations. Demo has separate state, access, storage encryption and port. Run `./spectre stop --mode demo` and `./spectre reset --mode demo` to reset from the terminal. The browser also offers reset from the demo instance.

### Commands

| Command | Use |
| --- | --- |
| `./spectre status`, `./spectre stop` | Inspect or stop the selected instance |
| `./spectre diagnostics`, `./spectre integrity` | Inspect measured health and verify the current database |
| `./spectre models`, `./spectre models-update` | Verify local files or install the committed, checksum-pinned versions |
| `./spectre backup`, `./spectre prune` | Create a private SQLite snapshot or run retention |
| `./spectre test`, `./spectre bench` | Run tests or the synthetic Intel benchmark |

Add `--mode demo`, `--state-root /absolute/private/path` or `--port 8742` as needed. Default ports are 8740 (live) and 8741 (demo).

- [Operator and development guide](docs/operations.md)
- [Architecture and API](docs/architecture.md)
- [Privacy and retention](docs/privacy.md)
- [Dependencies and models](docs/dependencies.md)
- [Ecosystem audit](docs/discovery.md)
- [Implementation and release report](docs/release.md)

Watch the [Case 014 walkthrough in 1080p](video/case-film/registry-cut/delivery/SPECTRE-Case-014-Registry-Single-Portrait-1080p.mp4). The [walkthrough project](video/case-film/registry-cut/README.md) includes the narration transcript and editable HyperFrames source.
