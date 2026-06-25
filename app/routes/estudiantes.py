import base64
from pathlib import Path

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from sqlalchemy.exc import IntegrityError

from app import db
from app.models import Estudiante


bp = Blueprint("estudiantes", __name__)


def _guardar_foto(codigo, foto_data, foto_archivo=None):
    destino_dir = Path(current_app.config["REFERENCE_PHOTOS_DIR"])
    destino_dir.mkdir(parents=True, exist_ok=True)
    destino = destino_dir / f"{codigo}.jpg"

    if foto_data:
        _, _, payload = foto_data.partition(",")
        destino.write_bytes(base64.b64decode(payload))
        return f"fotos_referencia/{destino.name}"

    if foto_archivo and foto_archivo.filename:
        foto_archivo.save(destino)
        return f"fotos_referencia/{destino.name}"

    return None


@bp.route("/")
def listar():
    estudiantes = Estudiante.query.order_by(Estudiante.apellidos, Estudiante.nombres).all()
    return render_template("estudiantes/listar.html", estudiantes=estudiantes)


@bp.route("/nuevo", methods=["GET", "POST"])
def nuevo():
    if request.method == "POST":
        codigo = request.form["codigo"].strip()
        foto = _guardar_foto(codigo, request.form.get("foto_data"), request.files.get("foto_archivo"))
        if not foto:
            flash("Captura o carga una foto de referencia antes de registrar el estudiante.", "warning")
            return redirect(url_for("estudiantes.nuevo"))

        estudiante = Estudiante(
            codigo=codigo,
            nombres=request.form["nombres"].strip(),
            apellidos=request.form["apellidos"].strip(),
            correo=request.form["correo"].strip().lower(),
            foto_referencia=foto,
        )
        db.session.add(estudiante)
        try:
            db.session.commit()
            flash("Estudiante registrado correctamente.", "success")
            return redirect(url_for("estudiantes.listar"))
        except IntegrityError:
            db.session.rollback()
            Path(current_app.config["REFERENCE_PHOTOS_DIR"], f"{codigo}.jpg").unlink(missing_ok=True)
            flash("El código o correo ya existe en el sistema.", "error")

    return render_template("estudiantes/form.html", estudiante=None)


@bp.route("/<int:id_estudiante>/editar", methods=["GET", "POST"])
def editar(id_estudiante):
    estudiante = Estudiante.query.get_or_404(id_estudiante)
    if request.method == "POST":
        codigo_anterior = estudiante.codigo
        nuevo_codigo = request.form["codigo"].strip()
        estudiante.codigo = nuevo_codigo
        estudiante.nombres = request.form["nombres"].strip()
        estudiante.apellidos = request.form["apellidos"].strip()
        estudiante.correo = request.form["correo"].strip().lower()

        foto = _guardar_foto(nuevo_codigo, request.form.get("foto_data"), request.files.get("foto_archivo"))
        if foto:
            estudiante.foto_referencia = foto
            if codigo_anterior != nuevo_codigo:
                Path(current_app.config["REFERENCE_PHOTOS_DIR"], f"{codigo_anterior}.jpg").unlink(missing_ok=True)
        elif codigo_anterior != nuevo_codigo:
            anterior = Path(current_app.config["REFERENCE_PHOTOS_DIR"], f"{codigo_anterior}.jpg")
            nuevo = Path(current_app.config["REFERENCE_PHOTOS_DIR"], f"{nuevo_codigo}.jpg")
            if anterior.exists():
                anterior.rename(nuevo)
                estudiante.foto_referencia = f"fotos_referencia/{nuevo.name}"

        try:
            db.session.commit()
            flash("Estudiante actualizado correctamente.", "success")
            return redirect(url_for("estudiantes.listar"))
        except IntegrityError:
            db.session.rollback()
            flash("El código o correo ya pertenece a otro estudiante.", "error")

    return render_template("estudiantes/form.html", estudiante=estudiante)


@bp.route("/<int:id_estudiante>/eliminar", methods=["POST"])
def eliminar(id_estudiante):
    estudiante = Estudiante.query.get_or_404(id_estudiante)
    foto = Path(current_app.root_path).parent / estudiante.foto_referencia
    db.session.delete(estudiante)
    db.session.commit()
    foto.unlink(missing_ok=True)
    flash("Estudiante eliminado junto con sus relaciones y biometría local.", "success")
    return redirect(url_for("estudiantes.listar"))

