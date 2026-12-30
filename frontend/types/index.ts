export interface User {
  id: number;
  email: string;
  is_active: boolean;
  created_at: string;
  name?: string | null;
  profile_id?: number | null;
}

export interface AuthResponse {
  user: User;
  access_token: string;
  token_type: string;
  message: string;
}

export interface SkillItem {
  name: string;
  category: string;
  proficiency?: string | null;
  evidence?: string | null;
  source?: string;
}

export interface EducationEntry {
  degree?: string | null;
  institution?: string | null;
  field_of_study?: string | null;
  start_year?: string | null;
  end_year?: string | null;
  gpa_or_score?: string | null;
  raw_text?: string | null;
}

export interface ExperienceEntry {
  title?: string | null;
  company?: string | null;
  duration?: string | null;
  location?: string | null;
  description?: string | null;
  highlights?: string[];
}

export interface ProjectEntry {
  name?: string | null;
  description?: string | null;
  technologies?: string[];
  url?: string | null;
}

export interface CareerPreferences {
  target_roles: string[];
  preferred_locations: string[];
  workplace_types: string[];
  employment_types: string[];
  min_salary?: number | null;
  salary_currency: string;
  open_to_relocation: boolean;
  is_fresher: boolean;
}

export interface CandidateProfile {
  id: number;
  user_id: number;
  name?: string | null;
  phone?: string | null;
  location?: string | null;
  linkedin_url?: string | null;
  github_url?: string | null;
  portfolio_url?: string | null;
  summary?: string | null;
  experience_years?: number | null;
  experience: ExperienceEntry[];
  internships: ExperienceEntry[];
  education: EducationEntry[];
  projects: ProjectEntry[];
  certifications: string[];
  achievements: string[];
  skills: SkillItem[];
  career_preferences: Partial<CareerPreferences>;
  profile_confirmed: boolean;
  updated_at: string;
}

export interface ResumeAnalysisRecommendation {
  title: string;
  priority: "high" | "medium" | "low";
  recommendation: string;
  reason: string;
}

export interface ATSCheckItem {
  check: string;
  passed: boolean;
  detail: string;
}

export interface ResumeAnalysis {
  id: number;
  resume_id: number;
  overall_score: number;
  dimension_scores: Record<string, number>;
  strengths: string[];
  weaknesses: string[];
  recommendations: ResumeAnalysisRecommendation[];
  missing_keywords: string[];
  suggested_skills: string[];
  missing_information: string[];
  ats_checks: ATSCheckItem[];
  analysis_method: string;
  disclaimer: string;
  generated_at: string;
}

export interface Resume {
  id: number;
  original_filename: string;
  mime_type: string;
  file_size_bytes: number;
  extracted_text: string;
  structured_data: {
    full_name?: string | null;
    email?: string | null;
    phone?: string | null;
    location?: string | null;
    linkedin_url?: string | null;
    github_url?: string | null;
    portfolio_url?: string | null;
    summary?: string | null;
    experience_years?: number | null;
    education?: EducationEntry[];
    experience?: ExperienceEntry[];
    internships?: ExperienceEntry[];
    projects?: ProjectEntry[];
    certifications?: string[];
    achievements?: string[];
    skills?: SkillItem[];
    skills_by_category?: Record<string, string[]>;
  };
  extraction_warnings: string[];
  parser_method: string;
  uploaded_at: string;
  latest_analysis?: ResumeAnalysis | null;
  profile_confirmed: boolean;
}

export interface Job {
  id: number;
  external_id?: string | null;
  title: string;
  company: string;
  company_logo_url?: string | null;
  description: string;
  responsibilities: string[];
  required_qualifications: string[];
  location: string;
  country?: string | null;
  salary?: string | null;
  salary_min?: number | null;
  salary_max?: number | null;
  salary_currency?: string | null;
  experience_min?: number | null;
  experience_max?: number | null;
  employment_type: string;
  workplace_type: string;
  education_requirement?: string | null;
  department?: string | null;
  source_platform: string;
  source_url: string;
  apply_url: string;
  published_at?: string | null;
  application_deadline?: string | null;
  retrieved_at: string;
  last_verified_at: string;
  verification_status: string;
  status: string;
  required_skills: string[];
  preferred_skills: string[];
  is_saved: boolean;
  match_score?: number | null;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface JobSourceRun {
  id: number;
  source_platform: string;
  source_identifier: string;
  status: string;
  jobs_fetched: number;
  jobs_saved: number;
  error_message?: string | null;
  started_at: string;
  finished_at?: string | null;
}

export interface JobDiscoverResponse {
  sources_attempted: number;
  sources_succeeded: number;
  sources_failed: number;
  jobs_fetched: number;
  jobs_created: number;
  jobs_updated: number;
  duplicates_skipped: number;
  runs: JobSourceRun[];
  message: string;
}

export interface DefaultATSSource {
  platform: string;
  identifier: string;
  company_name: string;
  region_note: string;
}

export interface ScoreBreakdown {
  skills: number;
  semantic: number;
  experience: number;
  role: number;
  education: number;
  preferences: number;
  weights: Record<string, number>;
}

export interface MatchExplanation {
  summary: string;
  reasons: string[];
  concerns: string[];
  suggestions: string[];
  experience_compatibility: string;
  location_compatibility: string;
  education_compatibility: string;
  semantic_method: string;
  disclaimer: string;
}

export interface JobMatch {
  id: number;
  job_id: number;
  match_score: number;
  score_breakdown: ScoreBreakdown;
  matched_skills: string[];
  missing_skills: string[];
  matched_preferred_skills: string[];
  explanation: MatchExplanation;
  generated_at: string;
  job: Job;
}

export interface BestMatchResponse {
  has_suitable_match: boolean;
  min_threshold: number;
  best_match?: JobMatch | null;
  top_five: JobMatch[];
  reason_if_none?: string | null;
  suggested_searches: string[];
  disclaimer: string;
}

export interface MatchCompareResponse {
  matches: JobMatch[];
  shared_matched_skills: string[];
  distinct_gaps: Record<string, string[]>;
}

export interface SavedJob {
  id: number;
  job_id: number;
  notes?: string | null;
  saved_at: string;
  job: Job;
}

export interface GapSkillItem {
  skill: string;
  category: string;
  demand_count: number;
  demand_percent: number;
  priority: "high" | "medium" | "low";
  origin: string;
}

export interface ResourceLink {
  title: string;
  url: string;
  type: string;
  skill: string;
  verified: boolean;
}

export interface ProjectIdea {
  title: string;
  description: string;
  skills_practiced: string[];
  difficulty: string;
  origin: string;
}

export interface GapAnalysisResponse {
  target_role: string;
  jobs_analyzed: number;
  existing_skills: string[];
  missing_skills: GapSkillItem[];
  high_priority_skills: string[];
  recommended_certifications: string[];
  learning_resources: ResourceLink[];
  suggested_projects: ProjectIdea[];
  coverage_percent: number;
  data_note: string;
  generated_at: string;
}

export interface RoadmapPhase {
  phase: string;
  goal: string;
  focus_skills: string[];
  weekly_plan: Array<{
    week: string;
    focus: string;
    hours: number;
    tasks: string[];
  }>;
  deliverables: string[];
}

export interface CareerRoadmap {
  id: number;
  target_role: string;
  existing_skills_from_resume: string[];
  suggested_target_skills: string[];
  phases: RoadmapPhase[];
  learning_resources: ResourceLink[];
  suggested_projects: ProjectIdea[];
  recommended_certifications: string[];
  generation_method: string;
  disclaimer: string;
  generated_at: string;
}

export interface DashboardOverview {
  candidate_name: string;
  profile_confirmed: boolean;
  location?: string | null;
  skills_count: number;
  has_resume: boolean;
  latest_resume_id?: number | null;
  latest_resume_filename?: string | null;
  resume_score?: number | null;
  latest_analysis?: ResumeAnalysis | null;
  active_jobs_count: number;
  matched_jobs_count: number;
  saved_jobs_count: number;
  best_match?: JobMatch | null;
  recent_matches: JobMatch[];
  top_missing_skills: string[];
  latest_roadmap?: {
    id: number;
    target_role: string;
    generated_at: string;
    phases_count: number;
    suggested_target_skills: string[];
  } | null;
  recent_discovery_runs: JobSourceRun[];
  integrations: {
    llm_configured: boolean;
    llm_provider: string;
    search_configured: boolean;
    search_provider: string;
    playwright_enabled: boolean;
  };
}
