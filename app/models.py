from datetime import date, datetime

from app import db


class EstudianteCurso(db.Model):
    __tablename__ = "estudiante_curso"

    id_relacion = db.Column(db.Integer, primary_key=True, autoincrement=True)
    id_estudiante = db.Column(db.Integer, db.ForeignKey("estudiante.id_estudiante"), nullable=False)
    id_curso = db.Column(db.Integer, db.ForeignKey("curso.id_curso"), nullable=False)

    __table_args__ = (
        db.UniqueConstraint("id_estudiante", "id_curso", name="uq_estudiante_curso"),
    )


class Estudiante(db.Model):
    __tablename__ = "estudiante"

    id_estudiante = db.Column(db.Integer, primary_key=True, autoincrement=True)
    codigo = db.Column(db.Text, nullable=False, unique=True)
    nombres = db.Column(db.Text, nullable=False)
    apellidos = db.Column(db.Text, nullable=False)
    correo = db.Column(db.Text, nullable=False, unique=True)
    foto_referencia = db.Column(db.Text, nullable=False)
    fecha_registro = db.Column(db.DateTime, default=datetime.utcnow)

    cursos = db.relationship(
        "Curso",
        secondary="estudiante_curso",
        back_populates="estudiantes",
        lazy="select",
    )
    asistencias = db.relationship(
        "Asistencia",
        back_populates="estudiante",
        cascade="all, delete-orphan",
    )

    @property
    def nombre_completo(self):
        return f"{self.nombres} {self.apellidos}".strip()


class Curso(db.Model):
    __tablename__ = "curso"

    id_curso = db.Column(db.Integer, primary_key=True, autoincrement=True)
    nombre = db.Column(db.Text, nullable=False)
    salon = db.Column(db.Text, nullable=False)
    horario = db.Column(db.Text, nullable=False)
    fecha_programada = db.Column(db.Date)
    hora_inicio_programada = db.Column(db.Time)
    hora_fin_programada = db.Column(db.Time)

    estudiantes = db.relationship(
        "Estudiante",
        secondary="estudiante_curso",
        back_populates="cursos",
        lazy="select",
    )
    sesiones = db.relationship(
        "SesionIniciada",
        back_populates="curso",
        cascade="all, delete-orphan",
    )

    @property
    def horario_legible(self):
        if self.fecha_programada and self.hora_inicio_programada and self.hora_fin_programada:
            fecha = self.fecha_programada.strftime("%Y-%m-%d")
            inicio = self.hora_inicio_programada.strftime("%H:%M")
            fin = self.hora_fin_programada.strftime("%H:%M")
            return f"{fecha} · {inicio} a {fin}"
        return self.horario

    @property
    def fecha_form(self):
        return self.fecha_programada.isoformat() if self.fecha_programada else ""

    @property
    def hora_inicio_form(self):
        return self.hora_inicio_programada.strftime("%H:%M") if self.hora_inicio_programada else ""

    @property
    def hora_fin_form(self):
        return self.hora_fin_programada.strftime("%H:%M") if self.hora_fin_programada else ""


class SesionIniciada(db.Model):
    __tablename__ = "sesion_iniciada"

    id_sesion = db.Column(db.Integer, primary_key=True, autoincrement=True)
    id_curso = db.Column(db.Integer, db.ForeignKey("curso.id_curso"), nullable=False)
    fecha = db.Column(db.Date, nullable=False, default=date.today)
    hora_inicio = db.Column(db.DateTime, default=datetime.utcnow)
    hora_fin = db.Column(db.DateTime)
    estado = db.Column(db.Text, nullable=False, default="ACTIVA")

    curso = db.relationship("Curso", back_populates="sesiones")
    asistencias = db.relationship(
        "Asistencia",
        back_populates="sesion",
        cascade="all, delete-orphan",
    )


class Asistencia(db.Model):
    __tablename__ = "asistencia"

    id_asistencia = db.Column(db.Integer, primary_key=True, autoincrement=True)
    id_sesion = db.Column(db.Integer, db.ForeignKey("sesion_iniciada.id_sesion"), nullable=False)
    id_estudiante = db.Column(db.Integer, db.ForeignKey("estudiante.id_estudiante"), nullable=False)
    fecha_hora = db.Column(db.DateTime, default=datetime.utcnow)
    estado = db.Column(db.Text, nullable=False, default="PRESENTE")
    foto = db.Column(db.Text, nullable=True)

    sesion = db.relationship("SesionIniciada", back_populates="asistencias")
    estudiante = db.relationship("Estudiante", back_populates="asistencias")

    __table_args__ = (
        db.UniqueConstraint("id_sesion", "id_estudiante", name="uq_asistencia_sesion_estudiante"),
    )
