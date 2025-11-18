/** MODE B: GO Slim analysis types */

export interface GoSlimTerm {
  go_term_id: string;
  go_term_name: string;
  dates: Record<string, number>; // {"2022-01": 182, "2024-02": 168}
}

export interface GoSlimGroup {
  kog_group_id: string;
  avg_hm: number;
  total_hm: number;
  hit_proteins: number;
  total_proteins: number;
  hit_species: number;
  total_species: number;
  per_species_total: Record<string, string>;
  per_species_hit: Record<string, string>;
  is_conserved_core: boolean;
  is_novel_prediction: boolean;
  predicted_species: string | null;
}

export interface GoSlimQueryResult {
  go_term_id: string;
  go_term_name: string;
  data_date: string;
  total_groups: number;
  conserved_core_count: number;
  novel_prediction_count: number;
  groups: GoSlimGroup[];
  statistics: Record<string, number>;
}

export interface GoSlimComparison {
  go_term_id: string;
  dates: string[];
  comparisons: Record<string, {
    total_groups: number;
    conserved_core_count: number;
    novel_prediction_count: number;
    statistics: Record<string, number>;
  }>;
}
