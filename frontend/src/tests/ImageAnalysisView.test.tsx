import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { act, render, screen, fireEvent } from '@testing-library/react';
import { ImageAnalysisView } from '../components/ImageAnalysisView';
import { ApiClient } from '../api/client';
import { ImageDetectionResponse } from '../types';

describe('ImageAnalysisView Component', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it.each(['response', 'error'])('ignores a stale inference %s after replacing the image', async (outcome) => {
    const makeResult = (image: string): ImageDetectionResponse => ({
      latency_ms: 1,
      model_name: 'test',
      device: 'cpu',
      image_width: 10,
      image_height: 10,
      stats: { total_count: 0, class_counts: {} },
      annotated_image: `data:image/jpeg;base64,${image}`,
      detections: [],
    });
    let resolveFirst!: (result: ImageDetectionResponse) => void;
    let rejectFirst!: (error: Error) => void;
    let resolveSecond!: (result: ImageDetectionResponse) => void;
    const first = new Promise<ImageDetectionResponse>((resolve, reject) => {
      resolveFirst = resolve;
      rejectFirst = reject;
    });
    const second = new Promise<ImageDetectionResponse>((resolve) => { resolveSecond = resolve; });
    const detect = vi.spyOn(ApiClient, 'detectImage')
      .mockImplementationOnce(() => first)
      .mockImplementationOnce(() => second);

    const { container } = render(<ImageAnalysisView />);
    const select = async (name: string) => {
      const input = container.querySelector('input[type="file"]')!;
      fireEvent.change(input, { target: { files: [new File(['fixture'], name, { type: 'image/jpeg' })] } });
      await screen.findByText(name);
      fireEvent.click(screen.getByRole('button', { name: /Run Object Detection/i }));
    };

    await select('first.jpg');
    fireEvent.click(screen.getByRole('button', { name: 'Change Image' }));
    await select('second.jpg');
    expect(detect).toHaveBeenCalledTimes(2);

    await act(async () => {
      if (outcome === 'response') resolveFirst(makeResult('stale'));
      else rejectFirst(new Error('stale-error'));
    });
    expect((screen.getByRole('button', { name: /Running YOLO Inference/i }) as HTMLButtonElement).disabled).toBe(true);
    expect(screen.queryByText(/Detection Summary/i)).toBeNull();
    expect(screen.queryByText(/stale-error/i)).toBeNull();

    await act(async () => { resolveSecond(makeResult('current')); });
    expect(await screen.findByText(/Detection Summary/i)).toBeDefined();
    expect(screen.getByAltText('Object Detection View').getAttribute('src')).toBe('data:image/jpeg;base64,current');
  });

  it('renders upload dropzone initially', () => {
    render(<ImageAnalysisView />);
    expect(screen.getByText(/Upload Test Image/i)).toBeDefined();
    expect(screen.getByText(/Drag and drop your image here/i)).toBeDefined();
  });

  it('handles image selection, executes inference, and supports detection selection & split view', async () => {
    const mockDetectionResult: ImageDetectionResponse = {
      latency_ms: 32,
      model_name: 'yolov8n',
      device: 'cpu',
      image_width: 640,
      image_height: 480,
      stats: {
        total_count: 2,
        class_counts: { person: 1, cat: 1 },
      },
      annotated_image: 'data:image/jpeg;base64,mock-annotated-base64',
      detections: [
        { class_id: 0, class_name: 'person', confidence: 0.94, x1: 50, y1: 50, x2: 200, y2: 400 },
        { class_id: 1, class_name: 'cat', confidence: 0.88, x1: 250, y1: 200, x2: 350, y2: 320 },
      ],
    };

    vi.spyOn(ApiClient, 'detectImage').mockResolvedValue(mockDetectionResult);

    // Mock FileReader
    class MockFileReader {
      result: string = 'data:image/jpeg;base64,mock-original-base64';
      onload: (() => void) | null = null;
      readAsDataURL() {
        if (this.onload) this.onload();
      }
    }
    vi.stubGlobal('FileReader', MockFileReader);

    render(<ImageAnalysisView />);

    // Create a mock file
    const file = new File(['fake-image-bytes'], 'sample.jpg', { type: 'image/jpeg' });
    const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement;
    expect(fileInput).toBeDefined();

    fireEvent.change(fileInput, { target: { files: [file] } });

    // File name should be visible
    expect(await screen.findByText('sample.jpg')).toBeDefined();

    // Trigger Run Object Detection
    const runBtn = screen.getByText(/Run Object Detection/i);
    fireEvent.click(runBtn);

    // Verify detection results appear
    expect(await screen.findByText(/Detection Summary/i)).toBeDefined();
    expect(screen.getByText('person')).toBeDefined();
    expect(screen.getByText('cat')).toBeDefined();

    // Verify View Mode Buttons (Annotated, Original, Split)
    const splitBtn = screen.getByText('Split');
    expect(splitBtn).toBeDefined();

    // Switch to Split View
    fireEvent.click(splitBtn);
    const splitSlider = document.querySelector('input.cursor-ew-resize') as HTMLInputElement;
    expect(splitSlider).toBeDefined();
    expect(splitSlider.value).toBe('50');

    // Click table row to select detection
    const personRow = screen.getByText('person').closest('tr');
    expect(personRow).toBeDefined();
    fireEvent.click(personRow!);

    // Inspector card should now show detailed coordinates & confidence
    expect(await screen.findByText(/94.0% confidence/i)).toBeDefined();
    expect(screen.getByText(/Dimensions: 150px × 350px/i)).toBeDefined();
  });
});
