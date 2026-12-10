# Streaming Performance Baseline (v0.3.0)

## Verification status

This integration candidate was checked offline with generated JPEGs, in-process
HTTP and WebSocket clients, and stubbed vision dependencies. The tests exercised
the inference input-size configuration, frame metadata and JPEG pairing, tracker
reset acknowledgement, health probes, and stream slot recovery.

These checks establish functional behavior. Browser FPS, capture-to-display
latency, queue behavior under sustained load, and detection accuracy still need
separate measurements.

## Historical benchmark records

The [November 2026 CPU benchmark report](../../benchmarks/benchmark_report.md)
documents an earlier model-inference benchmark with YOLOv8n, warm-up and iteration
counts, and Google Colab CPU environment details. Its recorded results are in
[the original-resolution JSON](../../benchmarks/results/colab_cpu.json) and
[the 640×640 JSON](../../benchmarks/results/colab_cpu_640x640.json). These
measurements cover model inference on sample images and predate this candidate.

The [streaming profiling script](../../scripts/profile_streaming_baseline.py)
defines a separate synthetic-JPEG component benchmark. Its two-session case
alternates calls to the shared server pipeline in a single loop. That setup can
measure component timings and sequential processing throughput. Concurrent
browser streams, network transit, and display timing require a different
measurement setup. A raw result artifact for the earlier v0.3.0 profiling figures
is absent from this candidate, so those figures are omitted here.

## Streaming changes and measurement scope

- The reader, inference worker, and writer run separately. The server's input
  queue holds one pending frame and replaces it when a newer frame arrives.
- The browser caps the capture canvas's longest dimension at 640 pixels, skips
  capture while a prior capture is in flight, and skips ticks when the socket
  buffer is above 64 KiB.
- The WebSocket configuration can set the model input size. The default is 416.
- Server queue dwell is measured from receipt to the start of frame processing.
  The UI displays that metric and frame-drop counters. Browser capture, network
  transit, and display time fall outside the queue dwell measurement.

For a live performance baseline, record the code revision, model and input size,
hardware, capture settings, session count, and network conditions. Measure
displayed FPS, capture-to-display latency percentiles, queue dwell, and frame
drops over a stated interval. Accuracy comparisons need a labeled dataset and a
defined evaluation metric at each input size.
