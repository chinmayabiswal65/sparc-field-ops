export interface FieldNoteRequest {
  observation: string;
  region: string;
  crop_type: string;
}

export interface SOPMatch {
  id: string;
  title: string;
  category: string;
  relevance_score: number;
  evidence_snippet: string;
}

export interface FieldNoteResponse {
  note_id: string;
  matches: SOPMatch[];
}

export interface Citation {
  text_quoted: string;
  char_range: [number, number];
}

export interface RecommendationResponse {
  recommendation_bullets: string[];
  citations: Citation[];
  fallback_used: boolean;
}

export interface Coordinates {
  latitude: number;
  longitude: number;
}

export interface LastObservation {
  note_id: string;
  observation: string;
  timestamp: string;
  matched_sops: number;
}

export interface ActiveRecommendation {
  recommendation_id: string;
  doc_id: string;
  doc_title: string;
  bullets_count: number;
  generated_at: string;
}

export interface Plot {
  plot_id: string;
  name: string;
  region: string;
  crop_type: string;
  coordinates: Coordinates;
  hectares: number;
  last_observation: LastObservation | null;
  active_recommendation: ActiveRecommendation | null;
}

export interface MapStateResponse {
  plots: Plot[];
}

export interface FiltersAvailable {
  regions: string[];
  domains: string[];
  categories: string[];
  crop_types: string[];
}

export interface SOPListItem {
  id: string;
  title: string;
  region: string;
  domain: string;
  category: string;
  crop_or_forest_type: string;
  keywords: string[];
}

export interface SOPListResponse {
  total: number;
  sops: SOPListItem[];
  filters_available: FiltersAvailable;
}
