export interface ResumeItem {
  _id: string;
  filename: string;
  created_at: string;
  analysis_id: string | null;
  score: number | null;
}

export interface Analysis {
  _id?: string;
  resume_id?: string;
  created_at?: string;
  score: number;
  summary: string;
  skills: {
    all_skills: string[];
    technical_skills: string[];
    soft_skills: string[];
  };
  ats_analysis: {
    is_ats_friendly: boolean;
    issues: string[];
    recommendations: string[];
  };
  sections?: Record<string, string>;
  strengths: string[];
  suggestions: string[];
  word_count: number;
}

export interface MatchResult {
  match_percentage: number;
  matching_skills: string[];
  missing_skills: string[];
  alignment_summary: string;
  suggested_improvements: string[];
}
