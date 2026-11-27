import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { ErrorBoundary } from "@/app/ErrorBoundary";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";

function ThrowingChild({ shouldThrow }: { shouldThrow: boolean }) {
  if (shouldThrow) {
    throw new Error("Simulated render crash");
  }
  return <div>Healthy child content</div>;
}

describe("UI state primitives and ErrorBoundary", () => {
  it("renders LoadingState with accessible status role", () => {
    render(<LoadingState label="Loading jobs..." rows={3} />);
    expect(screen.getByRole("status")).toHaveTextContent("Loading jobs...");
  });

  it("renders ErrorState with request ID and triggers onRetry", () => {
    const onRetry = vi.fn();
    render(
      <ErrorState
        title="API Failure"
        message="Unable to load data."
        requestId="req_123"
        onRetry={onRetry}
      />
    );

    expect(screen.getByRole("alert")).toHaveTextContent("API Failure");
    expect(screen.getByText("Request ID: req_123")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /retry/i }));
    expect(onRetry).toHaveBeenCalledTimes(1);
  });

  it("renders EmptyState with title, description, and action", () => {
    render(
      <EmptyState
        title="No jobs found"
        description="Run discovery or adjust filters."
        action={<button type="button">Clear Filters</button>}
      />
    );

    expect(screen.getByText("No jobs found")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Clear Filters" })).toBeInTheDocument();
  });

  it("catches rendering errors inside ErrorBoundary and resets on retry", () => {
    const consoleSpy = vi.spyOn(console, "error").mockImplementation(() => {});
    let shouldThrow = true;

    function Wrapper() {
      return (
        <ErrorBoundary>
          <ThrowingChild shouldThrow={shouldThrow} />
        </ErrorBoundary>
      );
    }

    render(<Wrapper />);
    expect(screen.getByRole("alert")).toHaveTextContent("Simulated render crash");

    shouldThrow = false;
    fireEvent.click(screen.getByRole("button", { name: /retry/i }));
    expect(screen.getByText("Healthy child content")).toBeInTheDocument();
    consoleSpy.mockRestore();
  });
});
