import { describe, expect, it } from 'vitest';
import { AnnotationTiming } from '../utils/annotationTiming';

describe('annotated JPEG timings', () => {
  it('pairs only matching frame ids and uses browser monotonic times', () => {
    const timing = new AnnotationTiming();
    timing.markSent(1, 0, 15);
    timing.markSent(2, 20, 24);
    expect(timing.markDecoded(3, 85)).toBe(false);
    expect(timing.markDecoded(2, 30)).toBe(true);
    expect(timing.markDecoded(2, 31)).toBe(false);
    expect(timing.markDecoded(1, 120)).toBe(true);
    expect(timing.summary()).toEqual({
      samples: 2, meanCaptureEncodeMs: 9.5, meanSendToDecodeMs: 55.5,
      meanCaptureToDecodeMs: 65,
    });
  });

  it('rejects stale and over-capacity frames and resets every new session', () => {
    const timing = new AnnotationTiming();
    for (let i = 0; i <= 240; i++) timing.markSent(i, i, i + 1);
    expect(timing.markDecoded(0, 1000)).toBe(false);
    expect(timing.markDecoded(240, 16000)).toBe(false);
    expect(timing.markDecoded(239, 1000)).toBe(true);
    timing.clearPending();
    expect(timing.markDecoded(238, 1000)).toBe(false);
    expect(timing.summary().samples).toBe(1);
    timing.reset();
    expect(timing.summary()).toEqual({
      samples: 0, meanCaptureEncodeMs: null, meanSendToDecodeMs: null,
      meanCaptureToDecodeMs: null,
    });
  });
});
