from datetime import datetime

from pydantic import BaseModel


class ResumeUploadResponse(BaseModel):
    message: str
    resume_id: int


class ResumeSummary(BaseModel):
    id: int
    file_name: str
    created_at: datetime


class ResumeDetail(ResumeSummary):
    file_path: str
    resume_text: str


class MessageResponse(BaseModel):
    message: str
