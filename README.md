# Sistema de Reconocimiento Facial para Control de Asistencia

Aplicación web local para la Universidad de Pamplona, sede Villa del Rosario. Implementa gestión de estudiantes, cursos, sesiones de asistencia, reportes y un módulo de reconocimiento facial preparado para OpenCV + DeepFace.

## Ejecución

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python run.py
```

Luego abre `http://127.0.0.1:5000`.

## Flujo principal

1. Registra estudiantes y captura o carga una foto facial de referencia.
2. Crea cursos y asigna estudiantes inscritos.
3. Inicia una sesión de asistencia para un curso.
4. Abre la vista de reconocimiento facial.
5. El sistema valida estudiante registrado, pertenencia al curso y duplicados por sesión.

## Notas importantes

- El archivo oficial del escudo debe ubicarse manualmente en `static/img/escudo.png`.
- Las fotos biométricas se guardan solo en `fotos_referencia/`.
- La base SQLite se crea automáticamente en `database/asistencia.db`.
- DeepFace puede descargar pesos del modelo en su primer uso si no existen en el equipo. Para operación sin internet, prepara esos pesos previamente en el entorno local.

