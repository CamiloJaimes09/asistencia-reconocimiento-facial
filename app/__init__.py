import os
import sys
from pathlib import Path

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text


db = SQLAlchemy()


def create_app():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8")
            except Exception:
                pass

    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="../static",
    )
    app.config.from_object("config.Config")

    Path(app.config["REFERENCE_PHOTOS_DIR"]).mkdir(parents=True, exist_ok=True)
    Path(app.config["DEEPFACE_HOME"]).mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("DEEPFACE_HOME", str(app.config["DEEPFACE_HOME"]))
    Path(app.config["SQLALCHEMY_DATABASE_URI"].removeprefix("sqlite:///")).parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    db.init_app(app)

    from app.routes.main import bp as main_bp
    from app.routes.estudiantes import bp as estudiantes_bp
    from app.routes.cursos import bp as cursos_bp
    from app.routes.asistencia import bp as asistencia_bp
    from app.routes.reconocimiento import bp as reconocimiento_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(estudiantes_bp, url_prefix="/estudiantes")
    app.register_blueprint(cursos_bp, url_prefix="/cursos")
    app.register_blueprint(asistencia_bp, url_prefix="/asistencia")
    app.register_blueprint(reconocimiento_bp)

    from app.models import SesionIniciada

    @app.context_processor
    def inject_active_session():
        sesion_activa = SesionIniciada.query.filter_by(estado="ACTIVA").first()
        return {"sesion_activa": sesion_activa}

    with app.app_context():
        db.create_all()
        _ensure_schema()

    return app


def _ensure_schema():
    curso_columns = {
        row[1]
        for row in db.session.execute(text("PRAGMA table_info(curso)")).fetchall()
    }
    curso_required_columns = {
        "fecha_programada": "DATE",
        "hora_inicio_programada": "TIME",
        "hora_fin_programada": "TIME",
    }
    for column, column_type in curso_required_columns.items():
        if column not in curso_columns:
            db.session.execute(text(f"ALTER TABLE curso ADD COLUMN {column} {column_type}"))

    asistencia_columns = {
        row[1]
        for row in db.session.execute(text("PRAGMA table_info(asistencia)")).fetchall()
    }
    if "foto" not in asistencia_columns:
        db.session.execute(text("ALTER TABLE asistencia ADD COLUMN foto TEXT"))

    db.session.commit()
