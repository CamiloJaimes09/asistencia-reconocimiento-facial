from datetime import datetime

from flask import Blueprint, flash, redirect, render_template, request, url_for, abort, jsonify

from app import db
from app.models import Asistencia, Curso, Estudiante, SesionIniciada


bp = Blueprint("asistencia", __name__)


@bp.route("/sesiones")
def sesiones():
    cursos = Curso.query.order_by(Curso.nombre).all()
    sesiones = SesionIniciada.query.order_by(SesionIniciada.hora_inicio.desc()).all()
    return render_template("asistencia/sesiones.html", cursos=cursos, sesiones=sesiones)

@bp.route("/foto/<int:id_asistencia>")
def foto_asistencia(id_asistencia):
    asistencia = Asistencia.query.get_or_404(id_asistencia)
    if not asistencia.foto:
        abort(404)
    return jsonify({"foto": asistencia.foto})


@bp.route("/iniciar", methods=["POST"])
def iniciar():
    id_curso = int(request.form["id_curso"])
    curso = Curso.query.get_or_404(id_curso)
    activa = SesionIniciada.query.filter_by(id_curso=id_curso, estado="ACTIVA").first()
    if activa:
        flash("Este curso ya tiene una sesión activa.", "warning")
        return redirect(url_for('asistencia.punto'))

    fecha_str = request.form.get("fecha")
    inicio_str = request.form.get("hora_inicio")
    fin_str = request.form.get("hora_fin")

    if fecha_str and inicio_str and fin_str:
        fecha = datetime.strptime(fecha_str, "%Y-%m-%d").date()
        dt_inicio = datetime.strptime(f"{fecha_str} {inicio_str}", "%Y-%m-%d %H:%M")
        dt_fin = datetime.strptime(f"{fecha_str} {fin_str}", "%Y-%m-%d %H:%M")
    else:
        fecha = datetime.now().date()
        dt_inicio = datetime.now()
        dt_fin = None

    sesion = SesionIniciada(
        curso=curso,
        fecha=fecha,
        hora_inicio=dt_inicio,
        hora_fin=dt_fin,
        estado="ACTIVA"
    )
    db.session.add(sesion)
    db.session.commit()
    flash(f"Sesión iniciada para {curso.nombre}.", "success")
    return redirect(url_for('asistencia.punto'))


@bp.route("/<int:id_sesion>/finalizar", methods=["POST"])
def finalizar(id_sesion):
    sesion = SesionIniciada.query.get_or_404(id_sesion)
    sesion.estado = "CERRADA"
    sesion.hora_fin = datetime.now()
    db.session.commit()
    flash("Sesión finalizada correctamente.", "success")
    return redirect(url_for("asistencia.detalle", id_sesion=id_sesion))


@bp.route("/<int:id_sesion>")
def detalle(id_sesion):
    sesion = SesionIniciada.query.get_or_404(id_sesion)
    return render_template("asistencia/detalle.html", sesion=sesion)


@bp.route("/<int:id_sesion>/reconocimiento")
def reconocimiento(id_sesion):
    sesion = SesionIniciada.query.get_or_404(id_sesion)
    if sesion.estado != "ACTIVA":
        flash("La sesion seleccionada ya esta cerrada.", "warning")
        return redirect(url_for("asistencia.detalle", id_sesion=id_sesion))
    return render_template("asistencia/reconocimiento.html", sesion=sesion)


@bp.route("/punto")
def punto():
    sesiones_activas = (
        SesionIniciada.query.filter_by(estado="ACTIVA")
        .order_by(SesionIniciada.hora_inicio.desc())
        .all()
    )
    return render_template("asistencia/punto.html", sesiones=sesiones_activas)

@bp.route("/<int:id_sesion>/punto-estudiante")
def punto_estudiante(id_sesion):
    sesion = SesionIniciada.query.get_or_404(id_sesion)
    return render_template("asistencia/punto_estudiante.html", sesion=sesion)









@bp.route("/reportes")
def reportes():
    id_curso = request.args.get("id_curso", type=int)
    id_estudiante = request.args.get("id_estudiante", type=int)

    query = Asistencia.query.join(SesionIniciada).join(Estudiante)
    if id_curso:
        query = query.filter(SesionIniciada.id_curso == id_curso)
    if id_estudiante:
        query = query.filter(Asistencia.id_estudiante == id_estudiante)

    asistencias = query.order_by(Asistencia.fecha_hora.desc()).all()
    cursos = Curso.query.order_by(Curso.nombre).all()
    estudiantes = Estudiante.query.order_by(Estudiante.apellidos, Estudiante.nombres).all()
    return render_template(
        "asistencia/reportes.html",
        asistencias=asistencias,
        cursos=cursos,
        estudiantes=estudiantes,
        filtros={"id_curso": id_curso, "id_estudiante": id_estudiante},
    )
