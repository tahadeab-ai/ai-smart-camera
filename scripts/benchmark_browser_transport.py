"""Compare the real browser UI with a synthetic camera and a loopback server fixture."""

import argparse
import asyncio
import contextlib
import json
import math
import subprocess
import tempfile
from pathlib import Path

from aiohttp import ClientSession, ClientTimeout, WSMsgType, web
from playwright.async_api import async_playwright
from shape_loopback_stream import run

INSTRUMENT = """
(() => {
  const records = new Map(), urls = new Map();
  const WebSocketImpl = window.WebSocket;
  const create = URL.createObjectURL.bind(URL);
  const revoke = URL.revokeObjectURL.bind(URL);
  let receivedId = null;
  URL.createObjectURL = (blob) => {
    const url = create(blob);
    if (receivedId !== null && blob.type === 'image/jpeg') {
      urls.set(url, receivedId);
      receivedId = null;
    }
    return url;
  };
  URL.revokeObjectURL = (url) => { urls.delete(url); revoke(url); };
  window.WebSocket = class extends WebSocketImpl {
    constructor(...args) {
      super(...args);
      this.addEventListener('message', ({data}) => {
        receivedId = null;
        if (typeof data === 'string') {
          const {type, frame_id, skipped, latency_ms, queue_latency_ms} = JSON.parse(data);
          if (type === 'detection' && records.has(frame_id)) {
            const record = records.get(frame_id);
            record.meta = performance.now();
            if (skipped === false && Number.isFinite(latency_ms) && latency_ms > 0 &&
                Number.isFinite(queue_latency_ms) && queue_latency_ms >= 0) {
              record.serverProcessingMs = latency_ms;
              record.serverQueueMs = queue_latency_ms;
            }
          }
        } else if (data instanceof ArrayBuffer && data.byteLength > 4) {
          receivedId = new DataView(data).getUint32(0);
          const record = records.get(receivedId);
          if (record && record.binary === undefined) record.binary = performance.now();
        }
      });
    }
    send(data) {
      if (ArrayBuffer.isView(data) && data.byteLength > 4) {
        const id = new DataView(data.buffer, data.byteOffset, data.byteLength).getUint32(0);
        records.set(id, {sent: performance.now(), bytes: data.byteLength - 4});
      }
      return super.send(data);
    }
  };
  // The document's capture path sees image loads; this event never reaches Window.
  document.addEventListener('load', ({target}) => {
    if (!(target instanceof HTMLImageElement) ||
        target.alt !== 'AI Smart Camera Real-Time Feed') return;
    const r = records.get(urls.get(target.currentSrc));
    if (r && r.decoded === undefined) r.decoded = performance.now();
  }, true);
  window.browserBenchmarkRecords = () => [...records.values()];
})()
"""


async def stream(request):
    ws = web.WebSocketResponse(compress=False)
    await ws.prepare(request)
    pending = asyncio.Queue(maxsize=1)
    dropped = 0

    async def respond():
        while True:
            payload = await pending.get()
            await asyncio.sleep(0.020)
            frame_id = int.from_bytes(payload[:4], "big")
            await ws.send_json({
                "type": "detection", "frame_id": frame_id, "latency_ms": 20,
                "fps": 50, "dropped_frames": dropped, "detections": [],
                "stats": {"tracked_count": 0, "total_count": 0, "class_counts": {}},
            })
            await ws.send_bytes(payload)

    worker = asyncio.create_task(respond())
    try:
        async for message in ws:
            if message.type == WSMsgType.TEXT:
                if json.loads(message.data).get("type") == "config":
                    await ws.send_json({"type": "config_ack", "status": "ok"})
            elif message.type == WSMsgType.BINARY and len(message.data) > 4:
                if pending.full():
                    pending.get_nowait()
                    dropped += 1
                pending.put_nowait(message.data)
    finally:
        worker.cancel()
        with contextlib.suppress(asyncio.CancelledError, ConnectionError):
            await worker
    return ws


async def start_fixture(dist, port):
    app = web.Application()

    async def home(_request):
        return web.FileResponse(dist / "index.html")

    async def health(_request):
        return web.json_response({"status": "ok", "version": "synthetic-fixture"})

    async def models(_request):
        return web.json_response({"active_model": "synthetic-fixture", "available_models": []})

    async def ticket(_request):
        return web.json_response({"ticket": "synthetic-fixture"})

    app.router.add_get("/", home)
    app.router.add_static("/assets", dist / "assets")
    app.router.add_get("/api/v1/health/live", health)
    app.router.add_get("/api/v1/models", models)
    app.router.add_post("/api/v1/auth/ws-ticket", ticket)
    app.router.add_get("/api/v1/stream", stream)
    runner = web.AppRunner(app, access_log=None)
    await runner.setup()
    await web.TCPSite(runner, "127.0.0.1", port).start()
    return runner


def percentile(values, p):
    return round(sorted(values)[math.ceil(len(values) * p) - 1], 2) if values else None


def summarize(records, seconds):
    start = records[0]["sent"]
    end = start + seconds * 1000
    sent = [r for r in records if start <= r["sent"] < end]
    decoded = [r["decoded"] for r in sent if r.get("decoded", end) < end]
    meta_ms = [r["meta"] - r["sent"] for r in sent if r.get("meta", end) < end]
    processed = [r for r in sent if r.get("meta", end) < end and "serverProcessingMs" in r]
    decode_ms = [r["decoded"] - r["sent"] for r in sent if r.get("decoded", end) < end]
    return {
        "sent": len(sent), "metadata_in_window": len(meta_ms),
        "binary_in_window": sum(r.get("binary", end) < end for r in sent),
        "decoded_in_window": len(decoded), "decoded_fps": round(len(decoded) / seconds, 2),
        "upload_jpeg_bytes_p50": percentile([r["bytes"] for r in sent], 0.5),
        "send_to_metadata_ms_p50": percentile(meta_ms, 0.5),
        "send_to_metadata_ms_p95": percentile(meta_ms, 0.95),
        "send_to_decode_ms_p50": percentile(decode_ms, 0.5),
        "send_to_decode_ms_p95": percentile(decode_ms, 0.95),
        "non_skipped_results_in_window": len(processed),
        "server_processing_ms_p95": percentile([r["serverProcessingMs"] for r in processed], 0.95),
        "server_queue_ms_p95": percentile([r["serverQueueMs"] for r in processed], 0.95),
    }


async def local_backend_model(port):
    # Numeric loopback and no redirects: never probe a deployed or credentialed service.
    root = f"http://127.0.0.1:{port}/api/v1"
    async with ClientSession(timeout=ClientTimeout(total=5)) as session:
        async with session.get(root + "/health/ready", allow_redirects=False) as response:
            if response.status != 200 or (await response.json()).get("status") != "ready":
                raise RuntimeError("Local inference backend is not ready")
        async with session.get(root + "/models", allow_redirects=False) as response:
            if response.status != 200:
                raise RuntimeError("Cannot verify the active local detector")
            model = (await response.json()).get("active_model")
            if model not in {"yolov8n", "yolo11n"}:
                raise RuntimeError("No supported active local detector reported")
            return model


async def measure(args, video):
    model = await local_backend_model(args.target_port) if args.real_backend else None
    fixture = None if model else await start_fixture(args.dist.resolve(), args.target_port)
    try:
        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(
                executable_path=args.chromium,
                args=[
                    "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream",
                    f"--use-file-for-fake-video-capture={video}",
                ],
            )
            try:
                results = []
                for upload, download, latency in [(0, 0, 0), (256, 768, 75)]:
                    proxy = asyncio.create_task(
                        run(args.listen_port, args.target_port, upload, download, latency),
                    )
                    try:
                        for _ in range(80):
                            if proxy.done():
                                await proxy
                            try:
                                reader, writer = await asyncio.open_connection(
                                    "127.0.0.1", args.listen_port,
                                )
                            except ConnectionRefusedError:
                                await asyncio.sleep(0.05)
                            else:
                                writer.close()
                                await writer.wait_closed()
                                break
                        else:
                            raise RuntimeError("Loopback shaper did not start")
                        for _ in range(args.repetitions):
                            page = await browser.new_page(
                                viewport={"width": 390, "height": 844},
                                is_mobile=True, has_touch=True,
                            )
                            try:
                                await page.add_init_script(INSTRUMENT)
                                await page.goto(
                                    f"http://127.0.0.1:{args.listen_port}/",
                                    wait_until="load", timeout=60000,
                                )
                                await page.get_by_role("button", name="Start Stream").click()
                                await page.wait_for_function(
                                    "() => window.browserBenchmarkRecords().length > 0", timeout=15000,
                                )
                                await page.wait_for_function(
                                    """ms => {
                                      const records = window.browserBenchmarkRecords();
                                      return performance.now() >= records[0].sent + ms;
                                    }""",
                                    arg=args.seconds * 1000, timeout=args.seconds * 1000 + 5000,
                                )
                                records = await page.evaluate("window.browserBenchmarkRecords()")
                                summary = summarize(records, args.seconds)
                                if not summary["decoded_in_window"]:
                                    raise RuntimeError(
                                        f"No correlated annotated JPEG decoded "
                                        f"(up={upload}, down={download}, one_way_ms={latency}): {summary}"
                                    )
                                if model and not summary["non_skipped_results_in_window"]:
                                    raise RuntimeError(f"No real-backend processing telemetry was observed: {summary}")
                                results.append({
                                    "upload_kbps": upload, "download_kbps": download,
                                    "one_way_ms": latency, **summary,
                                })
                            finally:
                                await page.close()
                    finally:
                        proxy.cancel()
                        with contextlib.suppress(asyncio.CancelledError):
                            await proxy
                print(json.dumps({
                    "chromium": browser.version, "window_seconds": args.seconds,
                    "viewport": [390, 844], "fixture_delay_ms": None if model else 20,
                    "backend": model or "synthetic-echo", "runs": results,
                }, indent=2))
            finally:
                await browser.close()
    finally:
        if fixture is not None:
            await fixture.cleanup()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dist", type=Path, default=Path("frontend/dist"))
    parser.add_argument("--chromium", help="Optional path to a Chromium executable")
    parser.add_argument(
        "--real-backend", action="store_true",
        help="Use the existing offline, uncredentialed FastAPI instance on the loopback target port",
    )
    parser.add_argument("--seconds", type=int, default=8, choices=range(4, 31), metavar="4..30")
    parser.add_argument("--repetitions", type=int, default=3, choices=range(1, 6), metavar="1..5")
    parser.add_argument("--listen-port", type=int, default=7860)
    parser.add_argument("--target-port", type=int, default=7861)
    args = parser.parse_args()
    if not args.real_backend and not (args.dist / "index.html").is_file():
        parser.error("Build the frontend first (npm ci && npm run build)")
    if args.listen_port == args.target_port or not all(
        1 <= port <= 65535 for port in (args.listen_port, args.target_port)
    ):
        parser.error("Use distinct loopback ports between 1 and 65535")
    with tempfile.TemporaryDirectory(prefix="synthetic-camera-") as directory:
        video = Path(directory) / "test-camera.y4m"
        subprocess.run([
            "ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i",
            "testsrc2=size=640x480:rate=15", "-t", "4", "-pix_fmt", "yuv420p", str(video),
        ], check=True, timeout=30)
        asyncio.run(measure(args, video))


if __name__ == "__main__":
    main()
