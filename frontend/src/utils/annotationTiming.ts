export type AnnotationTimingSummary = {
  samples: number;
  meanCaptureEncodeMs: number | null;
  meanSendToDecodeMs: number | null;
  meanCaptureToDecodeMs: number | null;
};

type Sent = { captureStartedAt: number; sentAt: number };

export class AnnotationTiming {
  private readonly pending = new Map<number, Sent>();
  private samples = 0;
  private captureMs = 0;
  private transitMs = 0;

  markSent(frameId: number, captureStartedAt: number, sentAt: number) {
    if (!Number.isFinite(captureStartedAt) || !Number.isFinite(sentAt) || sentAt < captureStartedAt) return;
    if (this.pending.size >= 240) {
      const oldest = this.pending.keys().next();
      if (!oldest.done) this.pending.delete(oldest.value);
    }
    this.pending.set(frameId, { captureStartedAt, sentAt });
  }

  markDecoded(frameId: number, decodedAt: number) {
    const frame = this.pending.get(frameId);
    this.pending.delete(frameId);
    if (!frame || !Number.isFinite(decodedAt)) return false;
    const transit = decodedAt - frame.sentAt;
    if (transit < 0 || transit > 15000) return false;
    this.samples++;
    this.captureMs += frame.sentAt - frame.captureStartedAt;
    this.transitMs += transit;
    return true;
  }

  clearPending() {
    this.pending.clear();
  }

  reset() {
    this.clearPending();
    this.samples = 0;
    this.captureMs = 0;
    this.transitMs = 0;
  }

  summary(): AnnotationTimingSummary {
    return {
      samples: this.samples,
      meanCaptureEncodeMs: this.samples ? this.captureMs / this.samples : null,
      meanSendToDecodeMs: this.samples ? this.transitMs / this.samples : null,
      meanCaptureToDecodeMs: this.samples ? (this.captureMs + this.transitMs) / this.samples : null,
    };
  }
}
