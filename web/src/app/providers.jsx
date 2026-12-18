import { useEffect } from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { APIProvider } from '@vis.gl/react-google-maps';
import { api } from '@/services/api';
import { googleMapsApiKey, hasGoogleMapsKey } from '@/services/maps/config';
import { ToastProvider } from '@/shared/ui/ToastProvider';

const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: 1, refetchOnWindowFocus: false } },
});

function MapsProvider({ children }) {
  return hasGoogleMapsKey ? (
    <APIProvider apiKey={googleMapsApiKey} language="uk" region="UA">
      {children}
    </APIProvider>
  ) : (
    children
  );
}

export function Providers({ children }) {
  useEffect(() => api.startLiveUpdates(), []);
  return (
    <QueryClientProvider client={queryClient}>
      <MapsProvider>
        <ToastProvider>{children}</ToastProvider>
      </MapsProvider>
    </QueryClientProvider>
  );
}
