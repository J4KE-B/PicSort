import uuid
from datetime import datetime

from pydantic import BaseModel

from .models import JobStatus


class UserOut(BaseModel):
    id: uuid.UUID
    email: str
    name: str | None


class JobOut(BaseModel):
    id: uuid.UUID
    status: JobStatus
    drive_folder_id: str
    threshold: float
    total_count: int
    processed_count: int
    error_message: str | None
    created_at: datetime


class JobFileOut(BaseModel):
    id: uuid.UUID
    filename: str
    score: float | None
    matched: bool
    error: str | None
