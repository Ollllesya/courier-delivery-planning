import { render, screen } from '@testing-library/react';
import { useEffect } from 'react';
import { beforeEach, describe, expect, it, vi } from 'vitest';

const state = vi.hoisted(() => ({ hasKey: false, fail: false }));

vi.mock('@/services/maps/config', () => ({
  get hasGoogleMapsKey() {
    return state.hasKey;
  },
  googleMapsApiKey: 'тест',
}));
vi.mock('./GoogleMapCanvas', () => ({
  default: function FakeGoogle({ onFail }) {
    useEffect(() => {
      if (state.fail) onFail();
    }, [onFail]);
    return <div data-testid="google-map" />;
  },
}));

const { MapCanvas } = await import('./MapCanvas');
const markers = [
  {
    id: 'depot',
    coordinate: { lat: 50.45, lng: 30.52 },
    kind: 'depot',
    color: '--color-yellow',
    title: 'Склад',
  },
];

beforeEach(() => {
  state.hasKey = false;
  state.fail = false;
});

describe('MapCanvas', () => {
  it('без ключа показує схематичну карту з підписом і не звертається до Google', () => {
    render(<MapCanvas markers={markers} />);
    expect(screen.getByRole('group', { name: 'Карта' })).toBeInTheDocument();
    expect(screen.getByText(/Схематична карта/)).toBeInTheDocument();
    expect(screen.queryByTestId('google-map')).not.toBeInTheDocument();
  });

  it('із ключем показує карту Google', async () => {
    state.hasKey = true;
    render(<MapCanvas markers={markers} />);
    expect(await screen.findByTestId('google-map')).toBeInTheDocument();
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  });

  it('якщо Google не завантажився, пояснює причину й показує спрощену схему', async () => {
    state.hasKey = true;
    state.fail = true;
    render(<MapCanvas markers={markers} />);
    expect(await screen.findByRole('alert')).toHaveTextContent(
      /Перевірте ключ API та його обмеження/,
    );
    expect(screen.getByRole('group', { name: 'Карта' })).toBeInTheDocument();
    expect(screen.queryByText(/ключ Google Maps не налаштовано/)).not.toBeInTheDocument();
  });
});
