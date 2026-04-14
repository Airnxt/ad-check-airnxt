export type Verdict = "APPLICABLE" | "NOT_APPLICABLE" | "INCONCLUSIVE";

export interface MSNRange {
  min: number;
  max: number;
}

export interface ADExtraction {
  ad_number: string | null;
  title: string | null;
  type_certificate_holder: string | null;
  aircraft_types: string[];
  type_designations: string[];
  msn_ranges: MSNRange[];
  msn_list: number[];
  effectivity_conditions: string[];
  required_action: string | null;
  compliance_deadline: string | null;
  supersedes: string[];
  notes: string | null;
}

export interface MSNResult {
  msn: number;
  verdict: Verdict;
  confidence: number;
  reasoning: string;
}

export interface CheckResponse {
  ad: ADExtraction;
  results: MSNResult[];
  cache_hit: boolean;
}
