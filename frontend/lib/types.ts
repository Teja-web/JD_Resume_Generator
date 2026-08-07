export type ResumeSummary = {
  id: number;
  user_id?: number | null;
  name?: string | null;
  file_name: string;
  created_at: string;
  skills: string[];
  companies: string[];
  graduation_year?: number | null;
  number_of_companies?: number | null;
  years_of_experience?: number | null;
  roles: string[];
  locations: string[];
  match: "YES" | "NO" | string;
};

export type ResumeDetail = ResumeSummary & {
  file_path: string;
  resume_text: string;
  title?: string | null;
};

export type JobDescriptionSummary = {
  id: number;
  file_name: string;
  created_at: string;
};

export type JobDescriptionDetail = JobDescriptionSummary & {
  file_path: string;
  jd_text: string;
};

export type UploadResponse = {
  message: string;
  resume_id?: number;
  jd_id?: number;
};

export type OptimizedResume = {
  header?: { name?: string; address?: string; email?: string; phone?: string };
  education?: {
    school: string;
    university: string;
    degree: string;
    gpa: string;
    graduation_date: string;
    thesis: string;
    coursework?: string[];
  };
  experience?: Array<{
    organization: string;
    position: string;
    start_date: string;
    end_date: string;
    bullets?: string[];
  }>;
  projects?: Array<{
    name: string;
    deployment: string;
    description: string;
    bullets?: string[];
  }>;
  skills?: {
    technical?: string[];
    languages?: string[];
    laboratory?: string[];
    interests?: string[];
  };
};

export type MatchResponse = {
  job_descrption_id: number;
  required_skills: string[];
  threshold: number;
  matching_resumes: Array<{
    id: number;
    file_name: string;
    match: string;
    matched_skills: number;
    skills: string[];
    match_score: number;
    hard_match_score: number;
    soft_match_score: number;
    semantic_score: number;
    matched_requirements: string[];
    missing_requirements: string[];
    requirement_scores: Array<{
      type: "hard" | "soft";
      canonical_name: string;
      evidence_score: number;
      ranking_score: number;
      matched: boolean;
      method: string;
      evidence?: string | null;
    }>;
  }>;
};

export type DerivedCandidate = ResumeSummary & {
  matchedSkills: string[];
  missingSkills: string[];
  matchPercent: number;
  qualified: boolean;
};
