import axios from 'axios';
import type {
  AnalysisRequest,
  AnalysisResponse,
  GoTerm,
  Organism,
  Preset,
  SnapshotCreateRequest,
  SnapshotDetail,
  SnapshotListItem,
} from '@/types/api';

const api = axios.create({
  baseURL: '/api/v1',
  headers: { 'Content-Type': 'application/json' },
});

// Organisms
export async function fetchOrganisms(): Promise<Organism[]> {
  const { data } = await api.get<Organism[]>('/organisms/');
  return data;
}

// Presets
export async function fetchPresets(): Promise<Preset[]> {
  const { data } = await api.get<Preset[]>('/presets/');
  return data;
}

export async function fetchPreset(slug: string): Promise<Preset> {
  const { data } = await api.get<Preset>(`/presets/${slug}`);
  return data;
}

// GO terms
export async function searchGoTerms(query: string, limit = 20): Promise<GoTerm[]> {
  const { data } = await api.get<GoTerm[]>('/go-terms/search', {
    params: { q: query, limit },
  });
  return data;
}

// Analysis
export async function runAnalysis(request: AnalysisRequest): Promise<AnalysisResponse> {
  const { data } = await api.post<AnalysisResponse>('/analysis/run', request);
  return data;
}

// Snapshots
export async function fetchSnapshots(): Promise<SnapshotListItem[]> {
  const { data } = await api.get<SnapshotListItem[]>('/snapshots/');
  return data;
}

export async function fetchSnapshot(id: number): Promise<SnapshotDetail> {
  const { data } = await api.get<SnapshotDetail>(`/snapshots/${id}`);
  return data;
}

export async function fetchSnapshotByHash(hash: string): Promise<SnapshotDetail> {
  const { data } = await api.get<SnapshotDetail>(`/snapshots/hash/${hash}`);
  return data;
}

export async function createSnapshot(request: SnapshotCreateRequest): Promise<SnapshotDetail> {
  const { data } = await api.post<SnapshotDetail>('/snapshots', request);
  return data;
}

export async function deleteSnapshot(id: number): Promise<void> {
  await api.delete(`/snapshots/${id}`);
}

export async function publishSnapshot(id: number): Promise<SnapshotDetail> {
  const { data } = await api.post<SnapshotDetail>(`/snapshots/${id}/publish`);
  return data;
}

// Export
export async function exportAnalysis(
  request: AnalysisRequest,
  format: 'csv' | 'tsv' = 'csv'
): Promise<void> {
  const { data } = await api.post<string>('/analysis/export', request, {
    params: { fmt: format },
    responseType: 'blob',
  });
  const blob = new Blob([data], {
    type: format === 'tsv' ? 'text/tab-separated-values' : 'text/csv',
  });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `ortholog_results.${format}`;
  a.click();
  URL.revokeObjectURL(url);
}

// GO Slim Analysis (MODE B)
export async function fetchGoSlimTerms(): Promise<{ terms: import('@/types/go-analysis').GoSlimTerm[]; total: number }> {
  const { data } = await api.get('/go-analysis/terms');
  return data;
}

export async function fetchGoSlimDates(): Promise<{ dates: string[] }> {
  const { data } = await api.get('/go-analysis/dates');
  return data;
}

export async function queryGoSlim(
  goTerm: string,
  date: string,
  minHitSpecies = 1
): Promise<import('@/types/go-analysis').GoSlimQueryResult> {
  const { data } = await api.get('/go-analysis/query', {
    params: { go_term: goTerm, date, min_hit_species: minHitSpecies },
  });
  return data;
}

export async function compareGoSlimDates(
  goTerm: string
): Promise<import('@/types/go-analysis').GoSlimComparison> {
  const { data } = await api.get('/go-analysis/compare', {
    params: { go_term: goTerm },
  });
  return data;
}

export async function fetchGoTermInfo(goTerm: string): Promise<import('@/types/go-analysis').GoTermInfo> {
  const { data } = await api.get('/go-analysis/term-info', {
    params: { go_term: goTerm },
  });
  return data;
}

export async function fetchVennData(
  goTerm: string,
  date: string,
  mode: 'hit' | 'total' = 'hit'
): Promise<import('@/types/go-analysis').VennOverlaps> {
  const { data } = await api.get('/go-analysis/venn', {
    params: { go_term: goTerm, date, mode },
  });
  return data;
}

// Health
export async function healthCheck(): Promise<{ status: string; version: string }> {
  const { data } = await api.get('/health', { baseURL: '/api' });
  return data;
}
