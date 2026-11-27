import { useQuery } from "@tanstack/react-query";
import { fetchHealthReady } from "@/lib/api-client";

/** Poll backend /api/v1/health/ready readiness every 30 seconds. */
export function useHealthReady() {
  return useQuery({
    queryKey: ["health", "ready"],
    queryFn: fetchHealthReady,
    refetchInterval: 30_000,
  });
}
