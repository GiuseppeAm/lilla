// Mirrors app/schemas.py

export interface Contact {
  name: string | null;
  email: string | null;
  phone: string | null;
  location: string | null;
  links: string[];
}

export interface Experience {
  company: string | null;
  role: string | null;
  start_date: string | null;
  end_date: string | null;
  location: string | null;
  highlights: string[];
}

export interface Education {
  institution: string | null;
  degree: string | null;
  field: string | null;
  start_date: string | null;
  end_date: string | null;
}

export interface Language {
  language: string | null;
  proficiency: string | null;
}

export interface MasterCV {
  contact: Contact;
  summary: string | null;
  experiences: Experience[];
  skills: string[];
  education: Education[];
  achievements: string[];
  languages: Language[];
}

export interface MasterCVOut extends MasterCV {
  id: number;
  source_pdf_path: string | null;
  extraction_skipped: boolean;
  search_profile_rebuilt: boolean;
  search_profile_edits_replaced: boolean;
}

export interface TargetCompany {
  name: string;
  url: string;
  ats_provider: string | null;
  board_token: string | null;
}

export interface Preferences {
  job_description: string | null;
  locations: string[];
  ral_min: number | null;
  remote_ok: boolean;
  target_companies: TargetCompany[];
}

export interface PreferencesOut extends Preferences {
  id: number;
  search_profile_rebuilt: boolean;
  search_profile_edits_replaced: boolean;
}

export interface UsageEvent {
  created_at: string;
  service: string;
  operation: string;
  model: string | null;
  input_tokens: number;
  output_tokens: number;
  cost_usd: number;
}

export interface UsageGroup {
  label: string;
  cost_usd: number;
  calls: number;
}

export interface UsageSummary {
  today_usd: number;
  month_usd: number;
  calls_this_month: number;
  by_model: UsageGroup[];
  by_service: UsageGroup[];
  budget_usd: number;
  warn_threshold_pct: number;
  recent: UsageEvent[];
}

export interface BudgetData {
  monthly_limit_usd: number;
  warn_threshold_pct: number;
}

export interface ScheduleData {
  days: number[]; // ISO weekday: 0=Monday..6=Sunday
  time_of_day: string; // "HH:MM"
  last_run_at?: string | null;
  last_run_summary?: ScheduleRunSummary | null;
}

export interface ScheduleRunSummary {
  new_opportunities: number;
  scored: number;
  notified: number;
  errors: string[];
}

export interface OpportunityFeatureBreakdown {
  seniority_fit: string;
  domain_fit: string;
  location_fit: string;
  compensation_fit: string;
  highlights: string[];
  concerns: string[];
}

export interface OpportunityOut {
  id: number;
  source: string;
  external_id: string;
  title: string;
  company: string | null;
  location: string | null;
  description: string | null;
  salary: string | null;
  url: string | null;
  normalized_fields: Record<string, unknown>;
  fetched_at: string;
  predicted_fit: number | null;
  rationale: string | null;
  feature_breakdown: OpportunityFeatureBreakdown | null;
  scored_at: string | null;
}

export interface ScanResultOut {
  queries_run: number;
  fetched_by_source: Record<string, number>;
  new_opportunities: number;
  duplicates_skipped: number;
  low_relevance_skipped: number;
  location_filtered_skipped: number;
  ats_companies_checked: number;
  errors: string[];
}

export interface ScoringResultOut {
  scored: number;
  skipped_low_relevance: number;
  skipped_location: number;
  errors: string[];
}

export interface NotifyResultOut {
  sent: boolean;
  count: number;
  errors: string[];
}

export interface SearchProfileData {
  target_titles: string[];
  function_terms: string[];
  sector_terms: string[];
  exclusion_terms: string[];
}

export interface SearchProfileOut extends SearchProfileData {
  generated_at: string;
  user_edited: boolean;
  stale: boolean;
  query_count: number;
  long_titles: string[];
}

export interface TailoredExperienceOut {
  highlights: string[];
}

export interface ApplicationOut {
  opportunity_id: number;
  tailored_summary: string | null;
  tailored_experiences: TailoredExperienceOut[];
  tailored_skills: string[];
  cover_letter: string | null;
  gaps_flagged: string[];
  status: string;
  updated_at: string;
}

export const emptyCV = (): MasterCV => ({
  contact: { name: null, email: null, phone: null, location: null, links: [] },
  summary: null,
  experiences: [],
  skills: [],
  education: [],
  achievements: [],
  languages: [],
});
