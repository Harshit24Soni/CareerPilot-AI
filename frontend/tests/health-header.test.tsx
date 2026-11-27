import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { AppRoutes } from "@/app/Router";

function renderWithHealthMock() {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: {
        retry: false,
      },
    },
  });

  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter initialEntries={["/"]}>
        <AppRoutes />
      </MemoryRouter>
    </QueryClientProvider>
  );
}

describe("Header API health badge and degraded banner", () => {
  it("renders API Ready when /api/v1/health/ready returns 200 ready", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          status: "ready",
          checks: {
            database: { status: "ok", latency_ms: 2.5, detail: null },
            scheduler: { status: "ok", mode: "APSCHEDULER" },
            ai_provider: { status: "unavailable", provider: "DETERMINISTIC" },
          },
          timestamp: "2026-11-27T17:15:00Z",
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      )
    );

    renderWithHealthMock();

    await waitFor(() => {
      expect(screen.getByTestId("api-health-badge")).toHaveTextContent(
        "API Ready"
      );
    });
    expect(
      screen.queryByTestId("backend-degraded-banner")
    ).not.toBeInTheDocument();
  });

  it("renders API Degraded and banner when /api/v1/health/ready returns 503", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          status: "degraded",
          checks: {
            database: {
              status: "error",
              latency_ms: null,
              detail: "Database connection timed out.",
            },
            scheduler: { status: "ok", mode: "APSCHEDULER" },
            ai_provider: { status: "unavailable", provider: "DETERMINISTIC" },
          },
          timestamp: "2026-11-27T17:15:00Z",
        }),
        { status: 503, headers: { "Content-Type": "application/json" } }
      )
    );

    renderWithHealthMock();

    await waitFor(() => {
      expect(screen.getByTestId("api-health-badge")).toHaveTextContent(
        "API Degraded"
      );
    });
    expect(screen.getByTestId("backend-degraded-banner")).toHaveTextContent(
      "Database connection timed out."
    );
  });

  it("renders Backend Offline and banner when fetch fails", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValueOnce(
      new TypeError("Failed to fetch")
    );

    renderWithHealthMock();

    await waitFor(() => {
      expect(screen.getByTestId("api-health-badge")).toHaveTextContent(
        "Backend Offline"
      );
    });
    expect(screen.getByTestId("backend-degraded-banner")).toHaveTextContent(
      "Backend Unreachable"
    );
  });
});
