# Dependency and model inventory

| Dependency | Version or constraint | Why it is needed |
| --- | --- | --- |
| Kujo (MIT) | 1.10.x, verified on 1.10.0 | Local runtime, SQLite, crypto, HTTP and orchestration |
| CPython (PSF) | 3.11, verified on 3.11.16 | Native vision bindings, package KDF and process lifecycle helpers |
| OpenCV headless (Apache-2.0 with bundled third-party notices) | 4.13.0.92 | ONNX CPU inference, landmark alignment, image arithmetic |
| NumPy (BSD-3-Clause) | 2.4.3 | OpenCV array interface and native geometry and feature normalization |
| Pillow (HPND) | 12.2.0 | Strict format detection, bounded decoding, EXIF orientation and WebP generation |
| psutil (BSD-3-Clause) | 7.2.2 | Process identity and OS telemetry |
| Browser and macOS tools | Chrome verified, system shell/open | Presentation and process launch |
| Eval, Spec, Lens, RunLedger, ShipCheck, Playwright Core | Development only | Acceptance, evidence, release gate and interactive UI verification |

Wheel hashes target Intel macOS 14+ and CPython 3.11. Upstream wheels include native components and their notices. The installer runs only binary wheels and enforces hashes. For offline installation, use `pip download --only-binary=:all: --require-hashes -r requirements-intel-macos.lock` on the compatible platform, and install from your transfer directory with `--no-index --find-links DIR`. Transfer the exact verified ONNX files separately. [OpenCV wheel inventory](https://pypi.org/project/opencv-python-headless/4.13.0.92/)

| Artifact | License | Size | SHA-256 |
| --- | --- | ---: | --- |
| YuNet 2023mar ONNX | MIT | 232,589 B | `8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4` |
| SFace 2021dec ONNX FP32 | Apache-2.0 | 38,696,353 B | `0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79` |

Models pin OpenCV Zoo revision `48b10fa505aeb51fbd127fc60a5c660040e823b7`. The included model license files match their pinned model directories. OpenCV Zoo provides the provenance, usage notes and evaluation context. Startup can serve the workstation before model load. Worker loads happen on demand after validation and verify file content against the manifest. `models-update` installs only the pins shipped with the checkout. [YuNet source](https://github.com/opencv/opencv_zoo/blob/main/models/face_detection_yunet/README.md) · [SFace source](https://github.com/opencv/opencv_zoo/blob/main/models/face_recognition_sface/README.md)

Standalone ONNX Runtime supports CPU execution. A separate installation would duplicate the inference runtime while keeping the need for image decoding, detection postprocessing and the existing SFace alignment code. The qualified initial path uses OpenCV DNN for both models. Quantized SFace was considered and left for accuracy and latency testing on a larger authorized cohort. [ONNX Runtime execution providers](https://onnxruntime.ai/docs/execution-providers/)

The demo images were generated specifically for this project. They depict invented subjects, with derived variations for controlled tests. SPECTRE includes them for project testing and demonstration. See [fixture provenance](../fixtures/README.md).
