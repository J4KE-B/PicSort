import numpy as np


_face_app = None


def get_face_app():
    global _face_app
    if _face_app is None:
        from insightface.app import FaceAnalysis

        _face_app = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"])
        _face_app.prepare(ctx_id=0, det_size=(640, 640))
    return _face_app


def get_best_similarity(image_bgr: np.ndarray, reference_embedding: np.ndarray) -> float | None:
    app = get_face_app()
    faces = app.get(image_bgr)
    if not faces:
        return None

    ref = reference_embedding / np.linalg.norm(reference_embedding)
    best = -1.0
    for face in faces:
        emb = face.embedding
        emb = emb / np.linalg.norm(emb)
        score = float(np.dot(ref, emb))
        if score > best:
            best = score
    return best if best >= 0 else None


def get_reference_embedding(image_bgr: np.ndarray) -> np.ndarray:
    app = get_face_app()
    faces = app.get(image_bgr)
    if not faces:
        raise ValueError("No face found in reference image")
    if len(faces) > 1:
        faces.sort(key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]), reverse=True)
    return faces[0].embedding
