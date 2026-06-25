from datetime import datetime

from flask import Blueprint, flash, redirect, render_template, request, url_for

from app import db
from app.models import Curso, Estudiante


bp = Blueprint("cursos", __name__)


def _datos_horario():
    fecha = datetime.strptime(request.form["fecha_programada"], "%Y-%m-%d").date()
    hora_inicio = datetime.strptime(request.form["hora_inicio_programada"], "%H:%M").time()
    hora_fin = datetime.strptime(request.form["hora_fin_programada"], "%H:%M").time()
    horario = f"{fecha.isoformat()} · {hora_inicio.strftime('%H:%M')} a {hora_fin.strftime('%H:%M')}"
    return fecha, hora_inicio, hora_fin, horario


@bp.route("/")
def listar():
    cursos = Curso.query.order_by(Curso.nombre).all()
    return render_template("cursos/listar.html", cursos=cursos)


@bp.route("/nuevo", methods=["GET", "POST"])
def nuevo():
    if request.method == "POST":
        fecha, hora_inicio, hora_fin, horario = _datos_horario()
        curso = Curso(
            nombre=request.form["nombre"].strip(),
            salon=request.form["salon"].strip(),
            horario=horario,
            fecha_programada=fecha,
            hora_inicio_programada=hora_inicio,
            hora_fin_programada=hora_fin,
        )
        db.session.add(curso)
        db.session.commit()
        flash("Curso creado correctamente.", "success")
        return redirect(url_for("cursos.listar"))
    return render_template("cursos/form.html", curso=None)


@bp.route("/<int:id_curso>/editar", methods=["GET", "POST"])
def editar(id_curso):
    curso = Curso.query.get_or_404(id_curso)
    if request.method == "POST":
        fecha, hora_inicio, hora_fin, horario = _datos_horario()
        curso.nombre = request.form["nombre"].strip()
        curso.salon = request.form["salon"].strip()
        curso.horario = horario
        curso.fecha_programada = fecha
        curso.hora_inicio_programada = hora_inicio
        curso.hora_fin_programada = hora_fin
        db.session.commit()
        flash("Curso actualizado correctamente.", "success")
        return redirect(url_for("cursos.listar"))
    return render_template("cursos/form.html", curso=curso)


@bp.route("/<int:id_curso>")
def detalle(id_curso):
    curso = Curso.query.get_or_404(id_curso)
    estudiantes = Estudiante.query.order_by(Estudiante.apellidos, Estudiante.nombres).all()
    inscritos = {estudiante.id_estudiante for estudiante in curso.estudiantes}
    return render_template("cursos/detalle.html", curso=curso, estudiantes=estudiantes, inscritos=inscritos)


@bp.route("/<int:id_curso>/asignaciones", methods=["POST"])
def asignaciones(id_curso):
    curso = Curso.query.get_or_404(id_curso)
    ids = {int(valor) for valor in request.form.getlist("estudiantes")}
    curso.estudiantes = Estudiante.query.filter(Estudiante.id_estudiante.in_(ids)).all() if ids else []
    db.session.commit()
    flash("Asignaciones del curso actualizadas.", "success")
    return redirect(url_for("cursos.detalle", id_curso=id_curso))


@bp.route("/<int:id_curso>/eliminar", methods=["POST"])
def eliminar(id_curso):
    curso = Curso.query.get_or_404(id_curso)
    db.session.delete(curso)
    db.session.commit()
    flash("Curso eliminado correctamente.", "success")
    return redirect(url_for("cursos.listar"))
