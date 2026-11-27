import React, { useEffect, useState } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { ErrorBoundary } from "@/app/ErrorBoundary";
import { setUnauthorizedHandler } from "@/lib/api-client";
import { useUiStore } from "@/stores/ui-store";

export interface ProvidersProps {
  children: React.ReactNode;
  client?: QueryClient;
}

function createDefaultQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 15_000,
        retry: 1,
        refetchOnWindowFocus: false,
      },
    },
  });
}

export function Providers({ children, client }: ProvidersProps) {
  const [queryClient] = useState(() => client ?? createDefaultQueryClient());
  const setAuthRequired = useUiStore((s) => s.setAuthRequired);

  useEffect(() => {
    setUnauthorizedHandler(() => {
      setAuthRequired(true);
    });
    return () => {
      setUnauthorizedHandler(null);
    };
  }, [setAuthRequired]);

  return (
    <ErrorBoundary>
      <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
    </ErrorBoundary>
  );
}
