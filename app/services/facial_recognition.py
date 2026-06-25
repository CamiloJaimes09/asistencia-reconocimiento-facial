from pathlib import Path


def _import_cv2():
    try:
        import cv2

        return cv2
    except Exception:
        return None


def detect_faces(frame):
    cv2 = _import_cv2()
    if cv2 is None or frame is None:
        return []

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    cascade_path = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
    detector = cv2.CascadeClassifier(str(cascade_path))
    faces = detector.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(80, 80))
    return [{"x": int(x), "y": int(y), "w": int(w), "h": int(h)} for (x, y, w, h) in faces]


def identify_student(frame, db_session, reference_dir, threshold=0.6, model_name="VGG-Face"):
    cv2 = _import_cv2()
    if cv2 is None or frame is None:
        return None

    try:
        from deepface import DeepFace
    except Exception as exc:
        return {"error": f"DeepFace no esta disponible: {exc}"}

    from app.models import Estudiante

    reference_path = Path(reference_dir)
    # Filter out _probe_runtime.jpg when checking for reference photos
    ref_files = [f for f in reference_path.glob("*.jpg") if f.name != "_probe_runtime.jpg"]
    if not reference_path.exists() or not ref_files:
        return None

    faces = detect_faces(frame)
    if faces:
        face = max(faces, key=lambda item: item["w"] * item["h"])
        x, y, w, h = face["x"], face["y"], face["w"], face["h"]
        margin_x = int(w * 0.25)
        margin_y = int(h * 0.25)
        y1 = max(0, y - margin_y)
        y2 = min(frame.shape[0], y + h + margin_y)
        x1 = max(0, x - margin_x)
        x2 = min(frame.shape[1], x + w + margin_x)
        probe_frame = frame[y1:y2, x1:x2]
    else:
        probe_frame = frame

    probe = reference_path / "_probe_runtime.jpg"
    cv2.imwrite(str(probe), probe_frame)
    try:
        best_match = None
        best_distance = None
        last_error = None
        # Iterate over each reference photo and verify similarity
        for ref_file in ref_files:
            try:
                result = DeepFace.verify(
                    img1_path=str(probe),
                    img2_path=str(ref_file),
                    model_name=model_name,
                    enforce_detection=False,
                    silent=True,
                )
                if not result or result.get("verified") is None:
                    continue
                distance = float(result.get("distance", 1.0))
                # Keep the lowest distance (most similar)
                if best_distance is None or distance < best_distance:
                    best_distance = distance
                    best_match = ref_file
            except Exception as exc:
                last_error = exc
                continue
        if best_match is None or best_distance is None:
            if last_error is not None:
                return {"error": f"No se pudo comparar con DeepFace: {last_error}"}
            return None
        # Convert distance to confidence (higher is better)
        confidence = max(0.0, 1.0 - best_distance)
        if best_distance > threshold:
            return None
        codigo = best_match.stem
        estudiante = db_session.query(Estudiante).filter_by(codigo=codigo).first()
        if not estudiante:
            return None
        return {
            "codigo": estudiante.codigo,
            "nombre": estudiante.nombre_completo,
            "confianza": confidence,
            "id_estudiante": estudiante.id_estudiante,
        }
    finally:
        probe.unlink(missing_ok=True)
