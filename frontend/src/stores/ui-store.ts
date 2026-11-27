import { create } from "zustand";

export const MAX_COMPARISON_JOBS = 4;
export const MIN_COMPARISON_JOBS = 2;

export interface UiState {
  sidebarCollapsed: boolean;
  comparisonJobIds: string[];
  isAuthRequired: boolean;
  toggleSidebar: () => void;
  setSidebarCollapsed: (collapsed: boolean) => void;
  addToComparison: (jobId: string) => void;
  removeFromComparison: (jobId: string) => void;
  clearComparison: () => void;
  setAuthRequired: (required: boolean) => void;
}

const initialState = {
  sidebarCollapsed: false,
  comparisonJobIds: [] as string[],
  isAuthRequired: false,
};

export const useUiStore = create<UiState>((set) => ({
  ...initialState,
  toggleSidebar: () =>
    set((state) => ({ sidebarCollapsed: !state.sidebarCollapsed })),
  setSidebarCollapsed: (collapsed) => set({ sidebarCollapsed: collapsed }),
  addToComparison: (jobId) =>
    set((state) => {
      if (
        state.comparisonJobIds.includes(jobId) ||
        state.comparisonJobIds.length >= MAX_COMPARISON_JOBS
      ) {
        return state;
      }
      return { comparisonJobIds: [...state.comparisonJobIds, jobId] };
    }),
  removeFromComparison: (jobId) =>
    set((state) => ({
      comparisonJobIds: state.comparisonJobIds.filter((id) => id !== jobId),
    })),
  clearComparison: () => set({ comparisonJobIds: [] }),
  setAuthRequired: (required) => set({ isAuthRequired: required }),
}));

export function resetUiStore(): void {
  useUiStore.setState(initialState);
}
