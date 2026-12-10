# AI Smart Camera v0.3.0 Streaming Benchmark Notes

## Historical records

The [recorded benchmark data](streaming_bottleneck_data_v0.3.0.json) contains
CPU component measurements and short local and tunneled WebSocket runs.
The tables below summarize those records. This integration review did not
reproduce the runs or establish current browser or mobile performance.

| Component sample, 640×480 upload | Recorded inference P50 | Recorded inference P95 |
| --- | ---: | ---: |
| YOLOv8n, model input 640 | 174.36 ms | 271.36 ms |
| YOLOv8n, model input 416 | 77.92 ms | 88.19 ms |
| YOLOv8n, model input 320 | 53.04 ms | 54.09 ms |

| Recorded run, 640×480 upload and model input 416 | Window | Frames processed by server | Server throughput |
| --- | ---: | ---: | ---: |
| Local WebSocket | 10.61 s | 80 | 7.54 FPS |
| Tunneled WebSocket | 13.74 s | 8 | 0.58 FPS |

These figures describe specific samples. Server throughput counts processed
frames and does not measure displayed FPS. The tunneled window has too few
completed frames for a reliable tail-latency comparison. The record does not
isolate network causes or measure detection accuracy.

## Current verification

Offline synthetic tests cover the streaming protocol with generated JPEGs and
mocked inference. Benchmarking the current UI would require reproducible
capture-to-display timestamps, a documented network and device setup, and
repeated runs. Comparing detection quality would require labeled inputs and
metrics at each model input size.
