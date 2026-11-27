import "@testing-library/jest-dom/vitest";
import { cleanup } from "@testing-library/react";
import { afterEach, vi } from "vitest";
import { resetUiStore } from "@/stores/ui-store";

afterEach(() => {
  cleanup();
  resetUiStore();
  vi.restoreAllMocks();
});
