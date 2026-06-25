import base64
import time
from datetime import datetime

from flask import Blueprint, Response, current_app, jsonify, request, stream_with_context
from sqlalchemy.exc import IntegrityError

from app import db
from app.models import Asistencia, Estudiante, SesionIniciada
from app.services.facial_recognition import detect_faces, identify_student

try:
    import cv2
except Exception:
    cv2 = None


bp = Blueprint("reconocimiento", __name__)

_estado = {}
_placeholder_jpg = base64.b64decode(
    "/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAP//////////////////////////////////////////////////////////////////////////////////////"
    "////////////////////////////////////////////2wBDAf//////////////////////////////////////////////////////////////////////////////////////"
    "////////////////////////////////////////////wAARCAABAAEDASIAAhEBAxEB/8QAFQABAQAAAAAAAAAAAAAAAAAAAAX/xAAUEAEAAAAAAAAAAAAAAAAAAAAA/9oADAMBAAIQAxAAAAH/xAAUEAEAAAAAAAAAAAAAAAAAAAAA/9oACAEBAAEFAqf/xAAUEQEAAAAAAAAAAAAAAAAAAAAA/9oACAEDAQE/ASP/xAAUEQEAAAAAAAAAAAAAAAAAAAAA/9oACAECAQE/ASP/xAAUEAEAAAAAAAAAAAAAAAAAAAAA/9oACAEBAAY/Al//xAAUEAEAAAAAAAAAAAAAAAAAAAAA/9oACAEBAAE/IV//2gAMAwEAAgADAAAAEP/EABQRAQAAAAAAAAAAAAAAAAAAABD/2gAIAQMBAT8QH//EABQRAQAAAAAAAAAAAAAAAAAAABD/2gAIAQIBAT8QH//EABQQAQAAAAAAAAAAAAAAAAAAABD/2gAIAQEAAT8QH//Z"
)


def _set_estado(id_sesion, clase, mensaje, id_asistencia=None):
    data = {
        "clase": clase,
        "mensaje": mensaje,
        "hora": datetime.utcnow().isoformat(timespec="seconds"),
    }
    if id_asistencia is not None:
        data["id_asistencia"] = id_asistencia
    _estado[id_sesion] = data



def _registrar_resultado(sesion, resultado, frame=None):
    if not resultado:
        _set_estado(sesion.id_sesion, "recognition-err", "Estudiante no registrado.")
        return

    estudiante = db.session.get(Estudiante, resultado["id_estudiante"])
    if estudiante is None:
        _set_estado(sesion.id_sesion, "recognition-err", "Estudiante no registrado.")
        return

    pertenece_al_curso = any(
        inscrito.id_estudiante == estudiante.id_estudiante
        for inscrito in sesion.curso.estudiantes
    )
    if not pertenece_al_curso:
        _set_estado(sesion.id_sesion, "recognition-warn", "El estudiante no pertenece al curso actual.")
        return

    existente = Asistencia.query.filter_by(
        id_sesion=sesion.id_sesion,
        id_estudiante=estudiante.id_estudiante,
    ).first()
    if existente:
        _set_estado(sesion.id_sesion, "recognition-ok", f"Asistencia ya registrada: {estudiante.nombre_completo}", id_asistencia=existente.id_asistencia)
        return

    asistencia = Asistencia(
        sesion=sesion,
        estudiante=estudiante,
        estado="PRESENTE",
    )

    if frame is not None and cv2 is not None:
        success, foto_buf = cv2.imencode(".jpg", frame)
        if success:
            asistencia.foto = base64.b64encode(foto_buf).decode()

    db.session.add(asistencia)
    try:
        db.session.commit()
        _set_estado(sesion.id_sesion, "recognition-ok", f"Asistencia registrada correctamente: {estudiante.nombre_completo}", id_asistencia=asistencia.id_asistencia)
    except IntegrityError:
        db.session.rollback()
        _set_estado(sesion.id_sesion, "recognition-ok", f"Asistencia ya registrada: {estudiante.nombre_completo}")
# Duplicate legacy block removed – logic now handled above


def _frame_placeholder():
    while True:
        yield (
            b"--frame\r\nContent-Type: image/jpeg\r\n\r\n"
            + _placeholder_jpg
            + b"\r\n"
        )
        time.sleep(1)


def _abrir_camara(camera_index):
    if cv2 is None:
        return None

    backend_candidates = []
    if hasattr(cv2, "CAP_MSMF"):
        backend_candidates.append(cv2.CAP_MSMF)
    backend_candidates.append(None)

    for backend in backend_candidates:
        camera = cv2.VideoCapture(camera_index) if backend is None else cv2.VideoCapture(camera_index, backend)
        if camera.isOpened():
            camera.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
            camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
            return camera
        camera.release()

    return None


@bp.route("/video_feed/<int:id_sesion>")
def video_feed(id_sesion):
    sesion = SesionIniciada.query.get_or_404(id_sesion)
    _set_estado(id_sesion, "recognition-warn", "Inicializando cámara local")

    try:
        import cv2
    except Exception:
        _set_estado(id_sesion, "recognition-err", "OpenCV no está instalado en el entorno actual")
        return Response(_frame_placeholder(), mimetype="multipart/x-mixed-replace; boundary=frame")

    def generar():
        import platform
        camera = None
        if False and platform.system() == "Windows":
            camera = cv2.VideoCapture(current_app.config["CAMERA_INDEX"], cv2.CAP_DSHOW)
            if not camera.isOpened():
                camera = None

        if camera is None:
            camera = _abrir_camara(current_app.config["CAMERA_INDEX"])

        if camera is None or not camera.isOpened():
            _set_estado(id_sesion, "recognition-err", "No se pudo abrir la cámara local")
            yield from _frame_placeholder()
            return

        frame_count = 0
        try:
            while True:
                sesion_actual = db.session.get(SesionIniciada, id_sesion)
                if not sesion_actual or sesion_actual.estado != "ACTIVA":
                    break

                ok, frame = camera.read()
                if not ok:
                    _set_estado(id_sesion, "recognition-err", "No se recibió imagen desde la cámara")
                    break

                faces = detect_faces(frame)
                for face in faces:
                    x, y, w, h = face["x"], face["y"], face["w"], face["h"]
                    cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 101, 153), 2)

                if frame_count % current_app.config["RECOGNITION_EVERY_N_FRAMES"] == 0 and faces:
                    resultado = identify_student(
                        frame,
                        db.session,
                        current_app.config["REFERENCE_PHOTOS_DIR"],
                        current_app.config["FACE_THRESHOLD"],
                        current_app.config["FACE_MODEL"],
                    )
                    if resultado and resultado.get("error"):
                        _set_estado(id_sesion, "recognition-err", resultado["error"])
                        resultado = None
                    else:
                        _registrar_resultado(sesion_actual, resultado, frame=frame)
                    if resultado:
                        cv2.putText(
                            frame,
                            resultado["nombre"],
                            (faces[0]["x"], max(25, faces[0]["y"] - 10)),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.7,
                            (127, 255, 127),
                            2,
                        )

                frame_count += 1
                _, buffer = cv2.imencode(".jpg", frame)
                yield (
                    b"--frame\r\nContent-Type: image/jpeg\r\n\r\n"
                    + buffer.tobytes()
                    + b"\r\n"
                )
        finally:
            camera.release()

    return Response(stream_with_context(generar()), mimetype="multipart/x-mixed-replace; boundary=frame")


@bp.route("/procesar_frame/<int:id_sesion>", methods=["POST"])
def procesar_frame(id_sesion):
    sesion = SesionIniciada.query.get_or_404(id_sesion)
    if sesion.estado != "ACTIVA":
        _set_estado(id_sesion, "recognition-err", "La sesion de asistencia no esta activa.")
        return jsonify(_estado[id_sesion]), 400

    if cv2 is None:
        _set_estado(id_sesion, "recognition-err", "OpenCV no esta instalado en el entorno actual")
        return jsonify(_estado[id_sesion]), 500

    try:
        import numpy as np

        payload = request.get_json(silent=True) or {}
        image_data = payload.get("image", "")
        _, _, encoded = image_data.partition(",")
        if not encoded:
            raise ValueError("Imagen vacia")

        raw = base64.b64decode(encoded)
        image_array = np.frombuffer(raw, dtype=np.uint8)
        frame = cv2.imdecode(image_array, cv2.IMREAD_COLOR)
        if frame is None:
            raise ValueError("No se pudo decodificar la imagen")
    except Exception as exc:
        _set_estado(id_sesion, "recognition-err", f"No se pudo leer la imagen de la camara: {exc}")
        return jsonify(_estado[id_sesion]), 400

    faces = detect_faces(frame)
    if not faces:
        _set_estado(id_sesion, "recognition-warn", "Esperando deteccion facial")
        return jsonify(_estado[id_sesion])

    resultado = identify_student(
        frame,
        db.session,
        current_app.config["REFERENCE_PHOTOS_DIR"],
        current_app.config["FACE_THRESHOLD"],
        current_app.config["FACE_MODEL"],
    )
    if resultado and resultado.get("error"):
        _set_estado(id_sesion, "recognition-err", resultado["error"])
    else:
        _registrar_resultado(sesion, resultado, frame=frame)

    return jsonify(_estado.get(id_sesion, {}))


@bp.route("/estado_reconocimiento/<int:id_sesion>")
def estado_reconocimiento(id_sesion):
    from app.models import Asistencia
    asistencias = Asistencia.query.filter_by(id_sesion=id_sesion).order_by(Asistencia.fecha_hora.desc()).all()
    
    recientes = []
    for a in asistencias[:4]:
        recientes.append({
            "nombre": a.estudiante.nombre_completo,
            "codigo": a.estudiante.codigo,
            "hora": a.fecha_hora.strftime("%H:%M:%S")
        })
        
    estado_actual = _estado.get(
        id_sesion,
        {
            "clase": "recognition-warn",
            "mensaje": "Esperando detección facial",
            "hora": None,
        }
    ).copy()
    
    estado_actual["contador"] = len(asistencias)
    estado_actual["recientes"] = recientes
    
    return jsonify(estado_actual)
