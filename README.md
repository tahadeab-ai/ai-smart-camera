# AI Smart Camera

AI Smart Camera is a browser-based object detection and counting project. A React dashboard captures camera frames or accepts an uploaded image; a FastAPI service runs YOLO inference and returns annotated imagery and detection metadata. The model runs on the server, not on the phone or in the browser.

[![CI](https://github.com/tahadeab-ai/ai-smart-camera/actions/workflows/ci.yml/badge.svg)](https://github.com/tahadeab-ai/ai-smart-camera/actions/workflows/ci.yml)
[![Docker runtime checks](https://github.com/tahadeab-ai/ai-smart-camera/actions/workflows/docker-build.yml/badge.svg)](https://github.com/tahadeab-ai/ai-smart-camera/actions/workflows/docker-build.yml)
[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/tahadeab-ai/ai-smart-camera/blob/main/notebooks/01_ai_smart_camera_colab.ipynb)
[![Project license: AGPL-3.0-only](https://img.shields.io/badge/Project%20license-AGPL--3.0--only-blue.svg)](LICENSE)

## What you can do

- **Live Camera:** Start a session from a browser, adjust capture size, model input size, frame skipping, and detection thresholds, and view annotated frames and counts. Use ByteTrack for persistent object IDs within a session. Where the browser supports it, switch between front and rear cameras.
- **Image Analysis:** Upload a JPEG, PNG, or WebP image, compare the input with the annotations, and export detection results as JSON.
- **System information:** Check service health, the active model, and runtime details. The model manifest lists YOLOv8n and YOLO11n weights with their upstream sources and expected SHA-256 hashes.

## Architecture

```mermaid
flowchart LR
    Browser["Browser: React, TypeScript, MediaDevices"]
    API["FastAPI: REST, single-use WebSocket tickets, SPA"]
    Stream["Stream worker: bounded input queue and session tracker"]
    Vision["YOLO inference and Supervision annotations"]
    Browser <-->|"HTTP: health, images, and ticket requests"| API
    Browser <-->|"WebSocket: JPEG frames and detection metadata"| Stream
    API --> Vision
    API --> Stream
    Stream --> Vision
```

The backend favors the latest frame instead of letting a queue of old frames grow. Upload and WebSocket frame limits, origin checks, and bounded rate limiting are documented in the [threat model](docs/security.md). The browser sends image data to the server hosting the app. Use synthetic or non-sensitive inputs on a shared runtime.

## Quickstart

### Google Colab

Open the [Colab notebook](https://colab.research.google.com/github/tahadeab-ai/ai-smart-camera/blob/main/notebooks/01_ai_smart_camera_colab.ipynb) and review the setup cells before running them. The notebook builds the web UI, starts FastAPI, and can create a temporary public HTTPS tunnel. Use a fresh access token if you enable the tunnel, do not share it, and stop the runtime when finished. See the [deployment guide](docs/deployment.md) for setup details.

### Docker in an isolated environment

Run these commands from the repository root on a development or cloud host you control. The loopback port binding avoids exposing the default unauthenticated configuration to the network.

```bash
docker build -t ai-smart-camera:dev .
docker run --rm -p 127.0.0.1:7860:7860 ai-smart-camera:dev
```

In a separate terminal, check the service and model readiness:

```bash
curl -fsS http://localhost:7860/api/v1/health/live
curl -fsS http://localhost:7860/api/v1/health/ready
```

Open [http://localhost:7860](http://localhost:7860) in a browser on the same host. Camera access requires browser permission and a secure context (HTTPS or localhost). Model files may be downloaded from the upstream manifest source on first start; see [models/README.md](models/README.md) for cache and weight details. A remote browser needs an authorized HTTPS connection to the app rather than its own localhost.

| Setting | Purpose |
| --- | --- |
| `MODEL_NAME` | Select a model from [models/manifest.yaml](models/manifest.yaml); the default is `yolov8n`. |
| `MODEL_CACHE_DIR` | Set the directory for model files. |
| `ACCESS_TOKEN`, `CORS_ORIGINS` | Require a token for protected endpoints and list allowed browser origins as a JSON array, for example `["https://camera.example.invalid"]`. Do not use the default unauthenticated configuration on a public host. |
| `MAX_UPLOAD_SIZE_MB`, `MAX_WS_FRAME_SIZE_MB` | Bound the size of image requests and individual stream frames. |

The live probe indicates that the server responds; the ready probe checks model availability. Open `/docs` for Swagger or `/redoc` for ReDoc.

## API overview

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/v1/health/live`, `/api/v1/health/ready` | Server liveness and model readiness |
| GET | `/api/v1/system/version`, `/api/v1/system/info` | Runtime version and system information |
| GET, POST | `/api/v1/models`, `/api/v1/models/switch` | List models or switch the active model, respectively |
| POST | `/api/v1/detect/image` | Detect objects in an uploaded image |
| POST | `/api/v1/auth/ws-ticket` | Obtain a short-lived, single-use stream ticket |
| WebSocket | `/api/v1/stream` | Exchange camera frames, annotated images, and stream metadata |

## Verification and limits

| Check | Evidence and scope |
| --- | --- |
| Automated build and tests | [Backend and frontend CI](https://github.com/tahadeab-ai/ai-smart-camera/actions/runs/48572725609) and [CPU Docker smoke test](https://github.com/tahadeab-ai/ai-smart-camera/actions/runs/48572725324) passed on merged commit `978d874`. The container smoke test checks service readiness and endpoint responses, not camera throughput. |
| Settings UI | [PR #6](https://github.com/tahadeab-ai/ai-smart-camera/pull/6) was checked in native headless Chromium with desktop and mobile-emulated viewports and the stream off. Keyboard opening, focus cycling, Escape, and both close controls were verified. This does not establish physical-device zoom, screen-reader support, or camera performance. |
| Performance | The [streaming baseline](docs/performance/baseline_v0.3.0.md) distinguishes offline fixture checks and historical model-only benchmarks from end-to-end browser FPS and latency, which are not established for the current integration. Performance varies with the hardware and network, model and input size, and capture settings. |

The current branch is an integration build and reports version `0.2.2`; it is not a new tagged release. See [GitHub Releases](https://github.com/tahadeab-ai/ai-smart-camera/releases) for published versions and the [changelog](CHANGELOG.md) for recorded changes.

## Development and contributions

See [CONTRIBUTING.md](CONTRIBUTING.md) for setup, tests, and change review. Read the [architecture guide](docs/architecture.md), [reproducibility guide](docs/reproducibility.md), and [model card](docs/model_card.md) for design decisions and constraints. Contribution credit is recorded in [the repository's Git history](https://github.com/tahadeab-ai/ai-smart-camera/graphs/contributors).

- [Colab server-side benchmark methodology and results](docs/benchmark_methodology.md)
- [Synthetic browser loopback transport benchmark](.github/workflows/browser-loopback-benchmark.yml)

Colab timings cover server-side inference and pipeline measurements. The loopback benchmark uses generated frames and controlled network profiles. Neither measures camera performance on a physical phone.
- [Model Card & Licensing](docs/model_card.md)

---

## Licensing

Project-owned code on this branch is licensed under the [GNU Affero General Public License v3.0 only](LICENSE). Prior MIT-licensed revisions retain their original terms; see the [historical MIT license](docs/licenses/legacy-mit.txt).

The Ultralytics runtime and stock weights retain their upstream terms. See [third-party notices](THIRD_PARTY_NOTICES.md) for attribution, model sources, and distribution notes.

---

**Author:** Taha Dhiab (`tahadeab60@gmail.com`) · [GitHub](https://github.com/tahadeab-ai) · [Hugging Face](https://huggingface.co/tahadhiab) · [LinkedIn](https://www.linkedin.com/in/taha-dhiab)
