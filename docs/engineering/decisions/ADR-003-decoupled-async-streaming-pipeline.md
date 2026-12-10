# ADR-003: Decoupled Asynchronous Streaming Pipeline with Bounded Head-Drop Queue

## Status

Accepted

## Context

The v0.2.2 WebSocket handler awaited each frame's inference before receiving the
next message. While inference was in progress, incoming frames and control
messages could wait for the handler. The browser's capture timer could also
dispatch work while a previous capture was still pending or the socket already
had queued bytes. These paths motivated decoupling and bounded buffering.

## Decision

### Server pipeline

1. The reader receives WebSocket messages and handles configuration, reset, and
   ping separately from frame inference.
2. The input queue holds one pending frame. When it is full, the reader replaces
   that frame with the newest arrival and increments the drop and replacement
   counters. Inference already in progress can finish.
3. The worker measures server queue dwell from frame receipt to the start of
   processing, runs inference and tracking in a thread pool, and enqueues the
   result for writing.
4. The writer sends each result's JSON metadata and optional annotated JPEG in
   sequence.

### Tracker reset

The reader drains pending input and output, resets the tracker and trace state,
and advances the session's reset epoch. The worker and writer use the epoch to
discard stale work or results. Reset acknowledgement is a separate control
response.

### Client capture

The single-flight guard skips a timer tick while a previous capture is pending.
The socket check skips capture when more than 64 KiB is buffered. The canvas caps
the longest dimension at 640 pixels while preserving the aspect ratio. The
model input size is separately configurable through the WebSocket, with a
default of 416.

## Consequences

The input queue bounds pending frames at this point in the application. Frames
already being processed and bytes buffered by the browser or network can still
contribute to latency. Control handling can also wait on tracker state or the
WebSocket write lock. Frame replacement trades intermediate frames for
freshness when arrivals outpace processing.

The metrics overlay reports server queue dwell, dropped frames, and queue
replacements. Offline synthetic checks covered configuration, frame pairing,
reset acknowledgement, and session recovery. Sustained throughput, end-to-end
latency, resource use, and detection quality require separate measurements.
See the [performance baseline](../../performance/baseline_v0.3.0.md).
