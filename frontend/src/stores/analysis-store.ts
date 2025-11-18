import { create } from 'zustand';
import type { AnalysisResponse } from '@/types/api';

interface AnalysisState {
  // Query form state
  selectedOrganisms: string[];
  selectedGoTerms: string[];
  presetSlug: string | null;
  stringency: number;
  hitThreshold: number;

  // Results
  result: AnalysisResponse | null;
  isLoading: boolean;
  error: string | null;

  // Actions
  setSelectedOrganisms: (codes: string[]) => void;
  toggleOrganism: (code: string) => void;
  setSelectedGoTerms: (terms: string[]) => void;
  addGoTerm: (term: string) => void;
  removeGoTerm: (term: string) => void;
  setPresetSlug: (slug: string | null) => void;
  setStringency: (level: number) => void;
  setHitThreshold: (threshold: number) => void;
  setResult: (result: AnalysisResponse | null) => void;
  setLoading: (loading: boolean) => void;
  setError: (error: string | null) => void;
  reset: () => void;
}

const initialState = {
  selectedOrganisms: ['sc', 'sp', 'hs'] as string[],
  selectedGoTerms: [] as string[],
  presetSlug: null as string | null,
  stringency: 2,
  hitThreshold: 2,
  result: null as AnalysisResponse | null,
  isLoading: false,
  error: null as string | null,
};

export const useAnalysisStore = create<AnalysisState>((set) => ({
  ...initialState,

  setSelectedOrganisms: (codes) => set({ selectedOrganisms: codes }),
  toggleOrganism: (code) =>
    set((state) => ({
      selectedOrganisms: state.selectedOrganisms.includes(code)
        ? state.selectedOrganisms.filter((c) => c !== code)
        : [...state.selectedOrganisms, code],
    })),
  setSelectedGoTerms: (terms) => set({ selectedGoTerms: terms }),
  addGoTerm: (term) =>
    set((state) => ({
      selectedGoTerms: state.selectedGoTerms.includes(term)
        ? state.selectedGoTerms
        : [...state.selectedGoTerms, term],
    })),
  removeGoTerm: (term) =>
    set((state) => ({
      selectedGoTerms: state.selectedGoTerms.filter((t) => t !== term),
    })),
  setPresetSlug: (slug) => set({ presetSlug: slug }),
  setStringency: (level) => set({ stringency: level }),
  setHitThreshold: (threshold) => set({ hitThreshold: threshold }),
  setResult: (result) => set({ result }),
  setLoading: (loading) => set({ isLoading: loading }),
  setError: (error) => set({ error }),
  reset: () => set(initialState),
}));
