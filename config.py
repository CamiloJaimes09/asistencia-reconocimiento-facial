from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent


class Config:
    SECRET_KEY = "cambiar-esta-clave-en-produccion"
    SQLALCHEMY_DATABASE_URI = f"sqlite:///{BASE_DIR / 'database' / 'asistencia.db'}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    REFERENCE_PHOTOS_DIR = BASE_DIR / "fotos_referencia"
    DEEPFACE_HOME = BASE_DIR / "database" / "deepface"
    FACE_THRESHOLD = 0.60
    FACE_MODEL = "VGG-Face"
    CAMERA_INDEX = 0
    RECOGNITION_EVERY_N_FRAMES = 12
