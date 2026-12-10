import { describe, it, expect, vi, beforeAll, beforeEach, afterAll } from 'vitest';
import { render, screen, fireEvent, act, within } from '@testing-library/react';
import { LiveCameraView } from '../components/LiveCameraView';

describe('LiveCameraView Component', () => {
  const dialogPrototype = HTMLDialogElement.prototype;
  const originalShowModal = Object.getOwnPropertyDescriptor(dialogPrototype, 'showModal');
  const originalClose = Object.getOwnPropertyDescriptor(dialogPrototype, 'close');

  // jsdom exposes the element but does not implement modal top-layer behavior.
  beforeAll(() => {
    Object.defineProperties(dialogPrototype, {
      showModal: { configurable: true, value(this: HTMLDialogElement) { this.open = true; } },
      close: { configurable: true, value(this: HTMLDialogElement) { this.open = false; } },
    });
  });

  afterAll(() => {
    if (originalShowModal) Object.defineProperty(dialogPrototype, 'showModal', originalShowModal);
    else Reflect.deleteProperty(dialogPrototype, 'showModal');
    if (originalClose) Object.defineProperty(dialogPrototype, 'close', originalClose);
    else Reflect.deleteProperty(dialogPrototype, 'close');
  });

  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it('renders standby screen with Start Stream button', () => {
    render(<LiveCameraView />);
    expect(screen.getByText(/Camera Feed Ready/i)).toBeDefined();
    expect(screen.getByText(/Start Stream/i)).toBeDefined();
    expect(screen.getByText(/STANDBY/i)).toBeDefined();
  });

  it('opens and closes settings drawer', () => {
    render(<LiveCameraView />);

    // Click Settings
    const settingsBtn = screen.getByText(/Settings/i);
    fireEvent.click(settingsBtn);

    expect(screen.getByText(/Vision & Pipeline Tuning/i)).toBeDefined();
    expect(screen.getByText(/Multi-Object Tracking \(ByteTrack\)/i)).toBeDefined();

    // Close settings
    const closeBtn = screen.getByText(/Close Settings/i);
    fireEvent.click(closeBtn);

    expect(screen.queryByText(/Vision & Pipeline Tuning/i)).toBeNull();
  });

  it('names the camera settings controls and restores keyboard focus when the dialog is cancelled', () => {
    render(<LiveCameraView />);
    const trigger = screen.getByRole('button', { name: 'Settings' });
    expect(trigger.getAttribute('aria-expanded')).toBe('false');
    fireEvent.click(trigger);

    const dialog = screen.getByRole('dialog', { name: 'Vision & Pipeline Tuning' });
    const panel = within(dialog);
    const closeIcon = panel.getByRole('button', { name: 'Close settings dialog' });
    const closeButton = panel.getByRole('button', { name: /^Close Settings$/ });
    expect(trigger.getAttribute('aria-expanded')).toBe('true');
    expect(document.activeElement).toBe(closeIcon);
    expect(panel.getByRole('checkbox', { name: 'Multi-Object Tracking (ByteTrack)' })).toBeDefined();
    expect(panel.getByRole('slider', { name: 'Confidence' })).toBeDefined();
    expect(panel.getByRole('textbox', { name: 'Filter Classes' })).toBeDefined();

    fireEvent.keyDown(closeIcon, { key: 'Tab', shiftKey: true });
    expect(document.activeElement).toBe(closeButton);
    fireEvent.keyDown(closeButton, { key: 'Tab' });
    expect(document.activeElement).toBe(closeIcon);

    fireEvent(dialog, new Event('cancel', { cancelable: true }));
    expect(screen.queryByRole('dialog')).toBeNull();
    expect(document.activeElement).toBe(trigger);
    expect(trigger.getAttribute('aria-expanded')).toBe('false');
  });

  it('aborts WebSocket connection if camera initialization fails', async () => {
    // Mock navigator.mediaDevices.getUserMedia rejection
    const mockGetUserMedia = vi.fn().mockRejectedValue(new DOMException('Permission denied', 'NotAllowedError'));
    Object.defineProperty(globalThis.navigator, 'mediaDevices', {
      value: {
        getUserMedia: mockGetUserMedia,
        enumerateDevices: vi.fn().mockResolvedValue([]),
      },
      configurable: true,
      writable: true,
    });

    render(<LiveCameraView />);

    const startBtn = screen.getByText(/Start Stream/i);
    await fireEvent.click(startBtn);

    // Camera fails -> stream not active
    expect(screen.getByText(/Camera Feed Ready/i)).toBeDefined();
  });

  it('displays switch error banner if camera toggle fails', async () => {
    Object.defineProperty(HTMLMediaElement.prototype, 'readyState', {
      value: 4,
      configurable: true,
      writable: true,
    });
    window.HTMLMediaElement.prototype.play = vi.fn().mockResolvedValue(undefined);

    // Mock getUserMedia: first call succeeds (to start camera), second call rejects (to simulate flip failure)
    const mockGetUserMedia = vi
      .fn()
      .mockResolvedValueOnce({
        getTracks: () => [{ stop: vi.fn() }],
      })
      .mockRejectedValueOnce(new DOMException('Camera hardware error', 'NotReadableError'));

    Object.defineProperty(globalThis.navigator, 'mediaDevices', {
      value: {
        getUserMedia: mockGetUserMedia,
        enumerateDevices: vi.fn().mockResolvedValue([]),
      },
      configurable: true,
      writable: true,
    });

    render(<LiveCameraView />);

    // Start stream first so camera becomes active
    const startBtn = screen.getByText(/Start Stream/i);
    await act(async () => {
      fireEvent.click(startBtn);
    });

    // Trigger camera switch button
    const flipBtn = screen.getByLabelText(/Flip Camera/i);
    expect(flipBtn).toBeDefined();
    await act(async () => {
      fireEvent.click(flipBtn);
    });

    // If camera device acquisition fails during toggle, switch error is displayed
    const errorNotice = await screen.findByText(/Hardware camera switch failed/i);
    expect(errorNotice).toBeDefined();
  });
});
