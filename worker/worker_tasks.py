import json
import os
from datetime import datetime

import cv2
import numpy as np

from api.app.config import settings
from api.app.db import SessionLocal
from api.app.drive import download_file_bytes, get_drive_service, list_images_in_folder
from api.app.face_engine import get_best_similarity
from api.app.google_oauth import get_valid_access_token
from api.app.models import Job, JobFile, JobStatus
from api.app.queue import get_queue


def process_job(job_id: str):
    os.makedirs(settings.data_dir, exist_ok=True)
    db = SessionLocal()
    try:
        job = db.query(Job).filter(Job.id == job_id).first()
        if not job:
            return

        job.status = JobStatus.running
        job.updated_at = datetime.utcnow()
        db.commit()

        token = get_valid_access_token(db, job.user_id)
        drive = get_drive_service(token)

        files = list_images_in_folder(drive, job.drive_folder_id)
        job.total_count = len(files)
        db.commit()

        for item in files:
            row = JobFile(
                job_id=job.id,
                drive_file_id=item["id"],
                filename=item["name"],
                mime_type=item.get("mimeType", "image/*"),
                matched=False,
                processed=False,
            )
            db.add(row)
        db.commit()

        queue = get_queue()
        for file_row in db.query(JobFile).filter(JobFile.job_id == job.id).all():
            queue.enqueue("worker.worker_tasks.process_file", str(job.id), str(file_row.id), job_timeout=1800)

        if job.total_count == 0:
            job.status = JobStatus.completed
            db.commit()
    except Exception as exc:
        job = db.query(Job).filter(Job.id == job_id).first()
        if job:
            job.status = JobStatus.failed
            job.error_message = str(exc)
            db.commit()
        raise
    finally:
        db.close()


def process_file(job_id: str, file_row_id: str):
    db = SessionLocal()
    try:
        job = db.query(Job).filter(Job.id == job_id).first()
        if not job:
            return

        file_row = db.query(JobFile).filter(JobFile.id == file_row_id, JobFile.job_id == job.id).first()
        if not file_row or file_row.processed:
            return

        token = get_valid_access_token(db, job.user_id)
        drive = get_drive_service(token)

        blob = download_file_bytes(drive, file_row.drive_file_id)
        image_bgr = cv2.imdecode(np.frombuffer(blob, np.uint8), cv2.IMREAD_COLOR)
        if image_bgr is None:
            file_row.error = "Invalid image bytes"
            file_row.processed = True
            db.commit()
            _tick_job_progress(db, job.id)
            return

        reference_embedding = np.array(json.loads(job.reference_embedding_json), dtype=np.float32)
        score = get_best_similarity(image_bgr, reference_embedding)
        file_row.score = score
        file_row.matched = score is not None and score >= job.threshold
        file_row.processed = True
        db.commit()

        _tick_job_progress(db, job.id)
    except Exception as exc:
        file_row = db.query(JobFile).filter(JobFile.id == file_row_id).first()
        if file_row and not file_row.processed:
            file_row.error = str(exc)
            file_row.processed = True
            db.commit()
        _tick_job_progress(db, job_id)
    finally:
        db.close()


def _tick_job_progress(db, job_id: str):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        return

    processed_count = db.query(JobFile).filter(JobFile.job_id == job.id, JobFile.processed.is_(True)).count()
    job.processed_count = processed_count

    if job.total_count > 0 and processed_count >= job.total_count:
        job.status = JobStatus.completed
    db.commit()
