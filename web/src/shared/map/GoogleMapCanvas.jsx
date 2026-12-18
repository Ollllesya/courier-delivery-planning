import { useEffect, useId, useMemo, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { useApiLoadingStatus } from '@vis.gl/react-google-maps';
import { MAX_FIT_ZOOM, singleView } from './fitView';
import { coordinatesSignature, lineSignature } from './mapSignature';
import { MapMarker } from './MapMarker';
import { claimSharedMap, releaseSharedMap } from './sharedMap';

const FIT_PADDING_PX = 48;
const DASH_REPEAT = '14px';

const resolveColor = (cssVariable) =>
  getComputedStyle(document.documentElement).getPropertyValue(cssVariable).trim();

function FitBounds({ map, coordinates }) {
  const signature = coordinatesSignature(coordinates);
  const latest = useRef(coordinates);
  latest.current = coordinates;
  useEffect(() => {
    if (!map || latest.current.length === 0) return undefined;
    const single = singleView(latest.current);
    if (single) {
      map.setCenter(single.center);
      map.setZoom(single.zoom);
      return undefined;
    }
    const bounds = new google.maps.LatLngBounds();
    latest.current.forEach((c) => bounds.extend(c));
    map.fitBounds(bounds, FIT_PADDING_PX);
    const listener = google.maps.event.addListenerOnce(map, 'idle', () => {
      if ((map.getZoom() ?? 0) > MAX_FIT_ZOOM) map.setZoom(MAX_FIT_ZOOM);
    });
    return () => listener.remove();
  }, [map, signature]);
  return null;
}

function HtmlMarker({ map, position, zIndex, children }) {
  const { lat, lng } = position;
  const container = useMemo(() => document.createElement('div'), []);
  const [isReady, setIsReady] = useState(false);

  useEffect(() => {
    if (!map) return undefined;
    container.style.position = 'absolute';
    const overlay = new google.maps.OverlayView();
    overlay.onAdd = () => {
      overlay.getPanes().overlayMouseTarget.appendChild(container);
      setIsReady(true);
    };
    overlay.draw = () => {
      const point = overlay.getProjection()?.fromLatLngToDivPixel(new google.maps.LatLng(lat, lng));
      if (!point) return;
      container.style.left = `${point.x}px`;
      container.style.top = `${point.y}px`;
      container.style.transform = 'translate(-50%, -50%)';
    };
    overlay.onRemove = () => container.remove();
    overlay.setMap(map);
    return () => overlay.setMap(null);
  }, [map, container, lat, lng]);

  useEffect(() => {
    container.style.zIndex = String(zIndex);
  }, [container, zIndex]);

  return isReady ? createPortal(children, container) : null;
}

function RouteLine({ map, line }) {
  const signature = lineSignature(line);
  const latest = useRef(line);
  latest.current = line;
  useEffect(() => {
    if (!map) return undefined;
    const current = latest.current;
    const color = resolveColor(current.color);
    const polyline = new google.maps.Polyline({
      path: current.coordinates,
      map,
      strokeColor: color,
      strokeWeight: 4,
      strokeOpacity: current.isDashed ? 0 : 1,
      icons: current.isDashed
        ? [
            {
              icon: { path: 'M 0,-1 0,1', strokeOpacity: 1, strokeColor: color, scale: 3 },
              offset: '0',
              repeat: DASH_REPEAT,
            },
          ]
        : undefined,
    });
    return () => polyline.setMap(null);
  }, [map, signature]);
  return null;
}

export default function GoogleMapCanvas({ markers, lines, onFail, onBusy }) {
  const ownerId = useId();
  const status = useApiLoadingStatus();
  const containerRef = useRef(null);
  const [map, setMap] = useState(null);
  const callbacks = useRef({ onFail, onBusy });
  callbacks.current = { onFail, onBusy };

  useEffect(() => {
    window.gm_authFailure = () => callbacks.current.onFail?.();
    return () => {
      delete window.gm_authFailure;
    };
  }, []);

  useEffect(() => {
    if (status === 'FAILED' || status === 'AUTH_FAILURE') callbacks.current.onFail?.();
  }, [status]);

  useEffect(() => {
    if (status !== 'LOADED' || !containerRef.current) return undefined;
    const shared = claimSharedMap(ownerId, containerRef.current);
    if (!shared) {
      callbacks.current.onBusy?.();
      return undefined;
    }
    setMap(shared);
    return () => {
      setMap(null);
      releaseSharedMap(ownerId);
    };
  }, [status, ownerId]);

  const coordinates = [...markers.map((m) => m.coordinate), ...lines.flatMap((l) => l.coordinates)];

  return (
    <div ref={containerRef} style={{ position: 'absolute', inset: 0 }}>
      {map ? (
        <>
          <FitBounds map={map} coordinates={coordinates} />
          {lines.map((line) => (
            <RouteLine key={line.id} map={map} line={line} />
          ))}
          {markers.map((marker) => (
            <HtmlMarker
              key={marker.id}
              map={map}
              position={marker.coordinate}
              zIndex={marker.isSelected ? 2 : 1}
            >
              <MapMarker marker={marker} onSelect={marker.onSelect} />
            </HtmlMarker>
          ))}
        </>
      ) : null}
    </div>
  );
}
