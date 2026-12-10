import { act, cleanup, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ApiClient } from '../api/client';
import { App } from '../App';

vi.mock('../components/LiveCameraView', () => ({ LiveCameraView: () => null }));

describe('App API status', () => {
  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
  });

  it('keeps the API live when the model catalog fails', async () => {
    vi.spyOn(ApiClient, 'getHealth').mockResolvedValue({ status: 'ok', version: '0.2.2' });
    const models = vi.spyOn(ApiClient, 'getModels').mockRejectedValue(new Error('Catalog unavailable'));

    await act(async () => {
      render(<App />);
    });

    expect(models).toHaveBeenCalledOnce();
    expect(screen.getByText('API Live')).toBeDefined();
  });

  it('keeps the API offline when the liveness probe fails', async () => {
    vi.spyOn(ApiClient, 'getHealth').mockRejectedValue(new Error('Unreachable'));
    const models = vi.spyOn(ApiClient, 'getModels');

    await act(async () => {
      render(<App />);
    });

    expect(models).not.toHaveBeenCalled();
    expect(screen.getByText('API Offline')).toBeDefined();
  });
});
