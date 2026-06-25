from flask import Blueprint, render_template

from app.models import Asistencia, Curso, Estudiante, SesionIniciada


bp = Blueprint("main", __name__)


@bp.route("/")
def index():
    stats = {
        "estudiantes": Estudiante.query.count(),
        "cursos": Curso.query.count(),
        "sesiones_activas": SesionIniciada.query.filter_by(estado="ACTIVA").count(),
        "asistencias": Asistencia.query.count(),
    }
    sesiones = (
        SesionIniciada.query.order_by(SesionIniciada.hora_inicio.desc())
        .limit(5)
        .all()
    )
    return render_template("index.html", stats=stats, sesiones=sesiones)

