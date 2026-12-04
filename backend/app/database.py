"""Conexión a la base de datos con SQLAlchemy."""

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import configuracion


class Base(DeclarativeBase):
    """Clase base de la que heredan todos los modelos."""


def crear_motor(url: str, **opciones):
    """Crea el motor de conexión. En SQLite activa las llaves foráneas,
    que vienen apagadas por defecto."""
    argumentos = {"check_same_thread": False} if url.startswith("sqlite") else {}
    motor = create_engine(url, connect_args=argumentos, **opciones)

    if url.startswith("sqlite"):

        @event.listens_for(motor, "connect")
        def activar_llaves_foraneas(conexion, _registro):
            cursor = conexion.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return motor


motor = crear_motor(configuracion.database_url)
SesionLocal = sessionmaker(bind=motor, autoflush=False, expire_on_commit=False)


def obtener_sesion():
    """Entrega una sesión por petición y la cierra al terminar."""
    sesion = SesionLocal()
    try:
        yield sesion
    finally:
        sesion.close()
