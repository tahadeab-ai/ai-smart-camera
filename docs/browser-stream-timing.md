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
