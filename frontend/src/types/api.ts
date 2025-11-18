/** Backend API types — mirrors Pydantic schemas */

export interface Organism {
  id: number;
  code: string;
  code_upper: string;
  name_short: string;
  name_full: string;
  taxonomy_id: number;
  is_original: boolean;
}

export interface Preset {
  id: number;
  name: string;
  slug: string;
  description: string;
  go_terms: string[];
  default_organisms: string[];
}

export interface GoTerm {
  go_id: string;
  name: string;
  aspect: string;
}

export interface GoTermDetail extends GoTerm {
  definition?: string;
  is_obsolete: boolean;
  synonyms: string[];
}

export interface AnalysisRequest {
  organism_codes: string[];
  go_terms?: string[];
  preset_slug?: string;
  stringency: number;
  hit_threshold: number;
}

export interface OrthologGroupResult {
  group_id: string;
  source: string;
  proteins: Record<string, string[]>;
  conservation_score: number;
  is_conserved_core: boolean;
  is_novel_prediction: boolean;
  predicted_species?: string[];
  pathway_annotations?: Record<string, string[]>;
}

export interface VennData {
  intersections: Record<string, number>;
  species_labels: Record<string, string>;
  total_groups: number;
}

export interface AnalysisResponse {
  query: AnalysisRequest;
  total_groups: number;
  conserved_core_count: number;
  novel_prediction_count: number;
  ortholog_groups: OrthologGroupResult[];
  venn_data: VennData;
  statistics: Record<string, unknown>;
}

// Snapshots
export interface SnapshotListItem {
  id: number;
  title: string;
  description?: string;
  created_at: string;
  is_published: boolean;
  export_hash?: string;
  organism_ids: string[];
}

export interface SnapshotDetail {
  id: number;
  title: string;
  description?: string;
  created_at: string;
  query_parameters: AnalysisRequest;
  api_versions: Record<string, string>;
  database_versions: Record<string, string>;
  result_data: {
    total_groups: number;
    conserved_core_count: number;
    novel_prediction_count: number;
    ortholog_groups: OrthologGroupResult[];
    statistics: Record<string, unknown>;
  };
  venn_data?: VennData;
  export_hash?: string;
  is_published: boolean;
}

export interface SnapshotCreateRequest {
  title: string;
  description?: string;
  query: AnalysisRequest;
}
