import { describe, expect, it } from "vitest";
import { MAX_COMPARISON_JOBS, useUiStore } from "@/stores/ui-store";

describe("useUiStore", () => {
  it("toggles sidebar collapse state", () => {
    expect(useUiStore.getState().sidebarCollapsed).toBe(false);
    useUiStore.getState().toggleSidebar();
    expect(useUiStore.getState().sidebarCollapsed).toBe(true);
    useUiStore.getState().setSidebarCollapsed(false);
    expect(useUiStore.getState().sidebarCollapsed).toBe(false);
  });

  it("caps job comparison tray at 4 unique job IDs", () => {
    const store = useUiStore.getState();
    store.addToComparison("job-1");
    store.addToComparison("job-1"); // duplicate ignored
    store.addToComparison("job-2");
    store.addToComparison("job-3");
    store.addToComparison("job-4");
    store.addToComparison("job-5"); // beyond MAX_COMPARISON_JOBS ignored

    expect(useUiStore.getState().comparisonJobIds).toEqual([
      "job-1",
      "job-2",
      "job-3",
      "job-4",
    ]);
    expect(useUiStore.getState().comparisonJobIds).toHaveLength(
      MAX_COMPARISON_JOBS
    );

    store.removeFromComparison("job-2");
    expect(useUiStore.getState().comparisonJobIds).toEqual([
      "job-1",
      "job-3",
      "job-4",
    ]);

    store.clearComparison();
    expect(useUiStore.getState().comparisonJobIds).toEqual([]);
  });
});
