# Browser stream: weak-network baseline

This benchmark reproduces slow annotation updates with the built React client in Chromium, a synthetic 640×480 camera source, and a local WebSocket fixture. It does not run YOLO, use a real phone, or measure screen compositor frames. The fixture adds a fixed 20 ms delay and returns synthetic metadata and the uploaded JPEG.

- Code: `60060dc1bc1ecf0e35a465712fc8323307a1bd3e`
- [GitHub Actions run and logs](https://github.com/tahadeab-ai/ai-smart-camera/actions/runs/49599658117) · [Raw report artifact](https://github.com/tahadeab-ai/ai-smart-camera/actions/runs/49599658117/artifacts/16909385471)
- Ubuntu 24.04 hosted runner, Chromium 158.0.8127.88, 390×844 mobile viewport.
- Three independent browser pages per profile, each measured for eight seconds from its first send. The weak profile limits payload throughput to 256 kbps up and 768 kbps down, with 75 ms one-way delay.
- Timing ranges below are the minimum and maximum of the three run-level P95 values, only for frame IDs returned before the window closed. Sent but unobserved frames are not assumed lost or assigned zero latency.

| Metric | Unshaped loopback | Weak loopback |
|---|---:|---:|
| Frames submitted per run | 97 | 97 |
| Metadata received within eight seconds per run | 97 | 13 |
| Matched images decoded within eight seconds per run | 97 | 12 |
| Image decode events per second | 12.12 | 1.50 |
| Send → metadata P95 | 22.1–22.3 ms | 6926.9–6928.1 ms |
| Send → image decode P95 | 25.1 ms | 6599.7–6600.5 ms |

The P95 values use different returned subsets; the lower weak-profile decode P95 does not mean an image beat its own metadata. The browser submitted about 1.89 Mbps of JPEG payload, estimated from 97 submits and a 19.46 kB median JPEG. The weak upload could serialize only about 1.64 such JPEGs per second, before overhead. The probe demonstrates demand well above link capacity even with no model inference. A socket send accepted by the browser is not proof that a frame has reached the server. Validate a bounded in-flight frame policy with the same workload before changing production defaults. Physical phone, tunnel, and real model comparisons remain separate.

## Reproduce

```sh
(cd frontend && npm ci && npm run build)
python -m pip install 'aiohttp==3.14.5' 'playwright==1.66.0'
python -m playwright install --only-shell chromium
python scripts/benchmark_browser_transport.py
```

Requires Python 3.12, Node.js 20 for the recorded run, and FFmpeg. The probe binds only to local loopback and uses no credentials or private footage.
