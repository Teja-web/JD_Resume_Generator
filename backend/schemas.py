from datetime import datetime
from typing import Literal

from pydantic import BaseModel, model_validator
from pydantic import Field

class PersonalDetails(BaseModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None


class WorkExperience(BaseModel):
    company: str | None = None
    title: str | None = None
    location: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    bullets: list[str] = Field(default_factory=list)


class Project(BaseModel):
    name: str | None = None
    description: str | None = None
    technologies: list[str] = Field(default_factory=list)
    achievements: list[str] = Field(default_factory=list)


class ResumeAnalysis(BaseModel):
    professional_summary: str | None = None
    skills: list[str] = Field(default_factory=list)
    companies: list[str] = Field(default_factory=list)
    graduation_year: int | None = None
    work_experience: list[WorkExperience] = Field(default_factory=list)
    projects: list[Project] = Field(default_factory=list)


class OptimizedHeader(BaseModel):
    name: str = ""
    address: str = ""
    email: str = ""
    phone: str = ""


class OptimizedEducation(BaseModel):
    school: str = ""
    university: str = ""
    degree: str = ""
    gpa: str = ""
    graduation_date: str = ""
    thesis: str = ""
    coursework: list[str] = Field(default_factory=list)


class OptimizedExperience(BaseModel):
    organization: str = ""
    position: str = ""
    start_date: str = ""
    end_date: str = ""
    bullets: list[str] = Field(default_factory=list)


class OptimizedProject(BaseModel):
    name: str = ""
    deployment: str = ""
    description: str = ""
    bullets: list[str] = Field(default_factory=list)


class OptimizedSkills(BaseModel):
    technical: list[str] = Field(default_factory=list)
    languages: list[str] = Field(default_factory=list)
    laboratory: list[str] = Field(default_factory=list)
    interests: list[str] = Field(default_factory=list)


class OptimizedResume(BaseModel):
    header: OptimizedHeader = Field(default_factory=OptimizedHeader)
    education: OptimizedEducation = Field(default_factory=OptimizedEducation)
    experience: list[OptimizedExperience] = Field(default_factory=list)
    projects: list[OptimizedProject] = Field(default_factory=list)
    skills: OptimizedSkills = Field(default_factory=OptimizedSkills)


HardRequirementCategory = Literal[
    "programming_language",
    "framework",
    "tool",
    "platform",
    "credential",
    "certification",
    "domain_knowledge",
    "experience",
    "education",
    "role",
    "location",
]

SoftRequirementCategory = Literal[
    "communication",
    "collaboration",
    "leadership",
    "problem_solving",
    "adaptability",
]

RequirementCategory = Literal[
    "programming_language",
    "framework",
    "tool",
    "platform",
    "credential",
    "certification",
    "domain_knowledge",
    "experience",
    "education",
    "role",
    "location",
    "communication",
    "collaboration",
    "leadership",
    "problem_solving",
    "adaptability",
]

RequirementType = Literal["hard", "soft"]
RequirementLevel = Literal["required", "preferred", "nice_to_have"]


class JobRequirement(BaseModel):
    type: RequirementType
    name: str
    canonical_name: str
    category: RequirementCategory
    requirement_level: RequirementLevel
    alternative_group: str | None = None
    minimum_years: int | None = None
    graduation_years: list[int] = Field(default_factory=list)
    weight: float = Field(ge=0, le=1)
    source_text: str

    @model_validator(mode="after")
    def validate_category(self):
        hard_categories = {
            "domain_knowledge",
            "experience",
            "education",
        }
        soft_categories = {
            "programming_language",
            "framework",
            "tool",
            "platform",
            "credential",
            "certification",
            "role",
            "location",
            "communication",
            "collaboration",
            "leadership",
            "problem_solving",
            "adaptability",
        }
        allowed = hard_categories if self.type == "hard" else soft_categories
        if self.category not in allowed:
            raise ValueError(
                f"Category '{self.category}' is invalid for {self.type} requirements"
            )
        if self.type == "soft" and self.minimum_years is not None:
            raise ValueError("Soft requirements cannot specify minimum_years")
        return self


class JobRequirements(BaseModel):
    job_id: str
    extracted_at: datetime
    parser_version: str
    requirements: list[JobRequirement] = Field(default_factory=list)


class JobDescriptionDetail(BaseModel):
    id: int
    file_name: str
    file_path: str
    jd_text: str
    requirements: JobRequirements | None = None
    created_at: datetime


class JobDescriptionSummary(BaseModel):
    id: int
    file_name: str
    created_at: datetime


class ResumeOptimizationRequest(BaseModel):
    resume_id: int
    job_descrption_id: int


class JDResumeMatchRequest(BaseModel):
    job_descrption_id: int
    top_k: int = Field(default=10, ge=1, le=100)


class RequirementMatchDetail(BaseModel):
    type: RequirementType
    canonical_name: str
    evidence_score: float = Field(ge=0, le=1)
    ranking_score: float = Field(ge=0, le=1)
    matched: bool
    method: str
    evidence: str | None = None


class ResumeMatchResult(BaseModel):
    id: int
    file_name: str
    match: str
    matched_skills: int
    skills: list[str] = Field(default_factory=list)
    match_score: float = 0
    matched_requirements: list[str] = Field(default_factory=list)
    missing_requirements: list[str] = Field(default_factory=list)
    hard_match_score: float = 0
    soft_match_score: float = 0
    semantic_score: float = 0
    requirement_scores: list[RequirementMatchDetail] = Field(default_factory=list)


class JDResumeMatchResponse(BaseModel):
    job_descrption_id: int
    required_skills: list[str] = Field(default_factory=list)
    threshold: int
    requirements: list[JobRequirement] = Field(default_factory=list)
    matching_resumes: list[ResumeMatchResult] = Field(default_factory=list)


class ResumeUploadResponse(BaseModel):
    message: str
    resume_id: int


class ResumeSummary(BaseModel):
    id: int
    user_id: int | None = None
    name: str | None = None
    file_name: str
    created_at: datetime
    skills: list[str] = Field(default_factory=list)
    companies: list[str] = Field(default_factory=list)
    graduation_year: int | None = None
    number_of_companies: int | None = None
    years_of_experience: int | None = None
    roles: list[str] = Field(default_factory=list)
    locations: list[str] = Field(default_factory=list)
    match: str = "NO"


class ResumeDetail(ResumeSummary):
    file_path: str
    resume_text: str


class MessageResponse(BaseModel):
    message: str
