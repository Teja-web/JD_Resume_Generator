from datetime import datetime

from pydantic import BaseModel
from pydantic import Field


class PersonalDetails(BaseModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None


class WorkExperience(BaseModel):
    company: str | None = None
    title: str | None = None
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


class ResumeOptimizationRequest(BaseModel):
    resume_id: int
    job_descrption_id: int


class JDResumeMatchRequest(BaseModel):
    job_descrption_id: int


class ResumeMatchResult(BaseModel):
    id: int
    file_name: str
    match: str
    matched_skills: int
    skills: list[str] = Field(default_factory=list)


class JDResumeMatchResponse(BaseModel):
    job_descrption_id: int
    required_skills: list[str] = Field(default_factory=list)
    threshold: int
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
    match: str = "NO"


class ResumeDetail(ResumeSummary):
    file_path: str
    resume_text: str


class MessageResponse(BaseModel):
    message: str
