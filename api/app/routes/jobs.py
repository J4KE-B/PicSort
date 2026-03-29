import json
import os
import uuid

import cv2
import numpy as np
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user
from ..drive import copy_file_to_folder, create_subfolder, extract_folder_id, get_drive_service
from ..face_engine import get_reference_embedding
from ..google_oauth import get_valid_access_token
from ..models import Job, JobFile, JobStatus, User
from ..queue import get_queue
from ..schemas import JobFileOut, JobOut


router = APIRouter(prefix="/jobs", tags=["jobs"])


def _user_dir(base: str, user_id: uuid.UUID) -> str:
    path = os.path.join(base, str(user_id))
    os.makedirs(path, exist_ok=True)
    return path


def _job_out(job: Job) -> JobOut:
    return JobOut(
        id=job.id,
        status=job.status,
        drive_folder_id=job.drive_folder_id,
        threshold=job.threshold,
        total_count=job.total_count,
        processed_count=job.processed_count,
        error_message=job.error_message,
        created_at=job.created_at,
    )


@router.post("", response_model=JobOut)
async def create_job(
    folder_link: str = Form(...),
    threshold: float = Form(0.58),
    reference_image: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if threshold < 0 or threshold > 1:
        raise HTTPException(status_code=400, detail="threshold must be between 0 and 1")

    try:
        folder_id = extract_folder_id(folder_link)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    blob = await reference_image.read()
    img = cv2.imdecode(np.frombuffer(blob, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise HTTPException(status_code=400, detail="Invalid reference image")

    try:
        reference_embedding = get_reference_embedding(img)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    os.makedirs("/app/data/references", exist_ok=True)
    user_dir = _user_dir("/app/data/references", user.id)
    image_path = os.path.join(user_dir, f"{uuid.uuid4()}_{reference_image.filename}")
    with open(image_path, "wb") as handle:
        handle.write(blob)

    job = Job(
        user_id=user.id,
        drive_folder_id=folder_id,
        reference_image_path=image_path,
        reference_embedding_json=json.dumps(reference_embedding.tolist()),
        threshold=threshold,
        status=JobStatus.queued,
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    queue = get_queue()
    queue.enqueue("worker.worker_tasks.process_job", str(job.id), job_timeout=3600)

    return _job_out(job)


@router.get("/{job_id}", response_model=JobOut)
def get_job(job_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    job = db.query(Job).filter(Job.id == job_id, Job.user_id == user.id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return _job_out(job)


@router.get("/{job_id}/results", response_model=list[JobFileOut])
def get_job_results(job_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    job = db.query(Job).filter(Job.id == job_id, Job.user_id == user.id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    files = db.query(JobFile).filter(JobFile.job_id == job.id).order_by(JobFile.filename.asc()).all()
    return [JobFileOut(id=f.id, filename=f.filename, score=f.score, matched=f.matched, error=f.error) for f in files]


@router.post("/{job_id}/create-matched-folder")
def create_matched_folder(job_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    job = db.query(Job).filter(Job.id == job_id, Job.user_id == user.id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job.status != JobStatus.completed:
        raise HTTPException(status_code=400, detail="Job must be completed first")

    token = get_valid_access_token(db, user.id)
    drive = get_drive_service(token)
    folder_id = create_subfolder(drive, job.drive_folder_id, f"Matched_{job.id}")

    matched_files = db.query(JobFile).filter(JobFile.job_id == job.id, JobFile.matched.is_(True)).all()
    for file_row in matched_files:
        copy_file_to_folder(drive, file_row.drive_file_id, file_row.filename, folder_id)

    return {"folder_id": folder_id, "copied": len(matched_files)}
