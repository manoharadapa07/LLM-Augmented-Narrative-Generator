export interface UploadResponse {
  session_id: string;
  filename: string;
  metadata: {
    rows: number;
    columns: number;
    column_names: string[];
    dtypes: Record<string, string>;
    memory_usage_mb: number;
    null_counts: Record<string, number>;
  };
  preview: {
    columns: string[];
    data: Record<string, unknown>[];
    total_rows: number;
    preview_rows: number;
  };
}

export interface ProfileResponse {
  overview: {
    rows: number;
    columns: number;
    total_cells: number;
    missing_cells: number;
    missing_percentage: number;
    duplicate_rows: number;
    memory_usage_mb: number;
  };
  column_types: Record<string, string>;
  columns: Record<string, ColumnInfo>;
  correlations: {
    numeric_columns?: string[];
    correlation_matrix?: Record<string, Record<string, number>>;
    strong_correlations?: Array<{
      column1: string;
      column2: string;
      correlation: number;
      strength: string;
    }>;
    message?: string;
  };
  quality_score: {
    completeness: number;
    uniqueness: number;
    validity: number;
    overall: number;
  };
  recommendations: string[];
}

export interface ColumnInfo {
  name: string;
  type: string;
  dtype: string;
  null_count: number;
  null_percentage: number;
  unique_count: number;
  min?: number;
  max?: number;
  mean?: number;
  median?: number;
  std?: number;
  top_values?: Record<string, number>;
  min_date?: string;
  max_date?: string;
}

export interface ChartRecommendation {
  chart_type: string;
  columns: Record<string, string>;
  title: string;
  priority: number;
  reason?: string;
}

export interface ChartResponse {
  chart_spec: Record<string, unknown>;
  stats: Record<string, Record<string, number | string | null>>;
}

export interface NarrativeResponse {
  narrative: string;
  grounding: {
    is_grounded: boolean;
    warnings: string[];
    verified_claims: string[];
    accuracy_score: number;
  };
  chart_type: string;
  columns: Record<string, string>;
  refinement_applied?: string;
  evaluation?: {
    readability_score: number;
    coherence_score: number;
    word_count: number;
    sentence_count: number;
    avg_sentence_length: number;
    risk_warnings: string[];
  };

  alignment?: {
    alignment_score: number;
    strengths: string[];
    issues: string[];
    is_well_aligned: boolean;
  };
}

export interface PIIReport {
  total_columns: number;
  pii_columns_count: number;
  pii_columns: string[];
  details: Record<string, string[]>;
  recommendation: string;
}

export interface ColumnTypeResponse {
  column_types: Record<string, string>;
  summary: Record<string, unknown>;
}
