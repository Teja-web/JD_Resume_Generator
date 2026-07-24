from datetime import datetime

from pydantic import BaseModel
from pydantic import Field


class PersonalDetails(BaseModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None


class WorkExperience(BaseModel):
    company: str | None = None
    start_date: str | None = None
    end_date: str | None = None


class ResumeAnalysis(BaseModel):
    skills: list[str] = Field(default_factory=list)
    companies: list[str] = Field(default_factory=list)
    graduation_year: int | None = None
    work_experience: list[WorkExperience] = Field(default_factory=list)


class ResumeUploadResponse(BaseModel):
    message: str
    resume_id: int


class ResumeSummary(BaseModel):
    id: int
    file_name: str
    created_at: datetime
    skills: list[str] = Field(default_factory=list)
    companies: list[str] = Field(default_factory=list)
    graduation_year: int | None = None
    number_of_companies: int | None = None
    years_of_experience: int | None = None


class ResumeDetail(ResumeSummary):
    file_path: str
    resume_text: str


class MessageResponse(BaseModel):
    message: str
