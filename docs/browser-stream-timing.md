# Browser streaming timing

The in-browser session telemetry keeps matched frame IDs and reports the average
time from capture start until WebSocket send, from send until the annotated JPEG
loads in the browser, and the total. `annotationTiming.samples` is the
denominator. Matchable samples are capped to 240 pending frames, and results
older than 15 seconds are excluded. Browser timings use `performance.now()`.
Neither images nor credentials are included. Session-level `avgFps` measures
recent matched JPEG load cadence, not physical display refresh; server FPS and
inference latency remain separate. Timing averages are for **decoded** JPEGs,
not for frames dropped before they load, so always report sent, processed, and
decoded counts alongside them.

A controlled benchmark should fix the synthetic clip, viewport, image size,
capture rate, model, duration and warm-up, then repeat under an unconstrained and
a constrained network. Report which link was shaped, its configured limits and
any failed runs. These metrics alone are not a mobile-device benchmark or an
indicator of a particular bottleneck.

## Repeatable loopback profiles

Run the app's combined frontend/backend on `127.0.0.1:7861` in an authorized
test environment. Keep the app's allowed browser and WebSocket origin at
`http://localhost:7860`. Open the app through the proxy at that URL for both
profiles, with an isolated browser profile and no personal camera frames.
Run one proxy profile at a time:

```sh
python3 scripts/shape_loopback_stream.py
python3 scripts/shape_loopback_stream.py --upload-kbps 256 --download-kbps 768 --one-way-ms 75
```

The second profile adds 75 ms per direction (about 150 ms round trip before
serialization) and independently paces upload and download bytes. These
are controlled transport conditions, not a cellular network simulation.
The proxy binds and forwards on IPv4 loopback only, does not capture content,
and should not be exposed through a tunnel. For a transport-only probe use
`scripts/verify_live_streaming_perf.py` with the configured test access token
in its environment; it does not measure browser decoding. For the browser
run, use synthetic fake-camera media and record the app telemetry separately.


## Automated browser comparison (synthetic fixture)

The workflow `Browser loopback transport benchmark` builds the real frontend
and drives it in headless Chromium at 390 × 844. The camera input is a synthetic
FFmpeg test pattern (640 × 480, 15 fps), not a physical camera. A loopback
WebSocket fixture echoes the same JPEG with its frame ID and synthetic
metadata, after a fixed 20 ms delay, with a one-slot latest-frame queue.
It does **not** run YOLO, encode server annotations, or recreate cellular radio
behavior. Do not cite its measurements as inference time, mobile device
performance or physical screen refresh.

For each profile it runs three fresh browser contexts, each measuring eight
seconds from the first send. It reports matched metadata and decoded JPEGs within
the fixed window, decoded FPS, median upload payload size, and p50/p95
send-to-metadata and send-to-decode latency. Frames that finish after the
window are not timed, so compare the counts together with the conditional
percentiles. The setup uses no access token or private frames.

To reproduce on an isolated development host with FFmpeg and Chromium installed:

```sh
(cd frontend && npm ci && npm run build)
python -m pip install 'aiohttp>=3.11,<4' 'playwright>=1.51,<2'
python scripts/benchmark_browser_transport.py --chromium "$(command -v chromium)"
```

Omit `--chromium` if you use Playwright's own installed headless browser.
The workflow is a fixture check and report, not a fixed performance gate.
