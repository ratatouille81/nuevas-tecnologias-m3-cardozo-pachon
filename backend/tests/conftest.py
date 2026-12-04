"""Preparación común de las pruebas.

Cada prueba corre contra una base SQLite en memoria, nueva y vacía: las
pruebas no tocan la base real ni dependen unas de otras.
"""

import os

# La configuración se lee al importar la app, por eso va antes de los imports.
os.environ.setdefault("JWT_SECRET", "clave-solo-para-pruebas-con-32-caracteres-o-mas")

from datetime import timedelta  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.database import Base, crear_motor, obtener_sesion  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Medico, Rol, Usuario  # noqa: E402
from app.schemas import ahora_colombia  # noqa: E402
from app.security import generar_hash  # noqa: E402

CLAVE_PACIENTE = "ClaveSegura1"
CLAVE_ADMIN = "AdminPrueba1"


@pytest.fixture
def sesion_pruebas():
    # StaticPool: una sola conexión, para que la base en memoria no se pierda.
    motor = crear_motor("sqlite://", poolclass=StaticPool)
    Base.metadata.create_all(motor)
    Sesion = sessionmaker(bind=motor, autoflush=False, expire_on_commit=False)
    yield Sesion
    Base.metadata.drop_all(motor)
    motor.dispose()


@pytest.fixture
def cliente(sesion_pruebas):
    def sesion_de_prueba():
        sesion = sesion_pruebas()
        try:
            yield sesion
        finally:
            sesion.close()

    app.dependency_overrides[obtener_sesion] = sesion_de_prueba
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def _login(cliente, correo, clave) -> dict:
    respuesta = cliente.post("/auth/login", json={"correo": correo, "clave": clave})
    assert respuesta.status_code == 200, respuesta.text
    return {"Authorization": f"Bearer {respuesta.json()['access_token']}"}


@pytest.fixture
def admin(cliente, sesion_pruebas) -> dict:
    """Encabezado de autorización de un administrador."""
    with sesion_pruebas() as sesion:
        sesion.add(
            Usuario(
                nombre="Admin Pruebas",
                correo="admin@example.com",
                clave_hash=generar_hash(CLAVE_ADMIN),
                rol=Rol.ADMINISTRADOR,
            )
        )
        sesion.commit()
    return _login(cliente, "admin@example.com", CLAVE_ADMIN)


def registrar_paciente(cliente, correo: str) -> dict:
    respuesta = cliente.post(
        "/auth/registro",
        json={"nombre": "Paciente Prueba", "correo": correo, "clave": CLAVE_PACIENTE},
    )
    assert respuesta.status_code == 201, respuesta.text
    return _login(cliente, correo, CLAVE_PACIENTE)


@pytest.fixture
def paciente(cliente) -> dict:
    return registrar_paciente(cliente, "laura@example.com")


@pytest.fixture
def otro_paciente(cliente) -> dict:
    return registrar_paciente(cliente, "pedro@example.com")


@pytest.fixture
def medico(sesion_pruebas) -> int:
    """Crea un médico activo y devuelve su id."""
    with sesion_pruebas() as sesion:
        nuevo = Medico(
            nombre="Andrés Rojas", especialidad="Medicina general", correo="andres@example.com"
        )
        sesion.add(nuevo)
        sesion.commit()
        return nuevo.id


@pytest.fixture
def horario() -> str:
    """Una fecha válida: dentro de 3 días o más, no domingo, a las 9:30."""
    fecha = ahora_colombia() + timedelta(days=3)
    while fecha.weekday() == 6:
        fecha += timedelta(days=1)
    return fecha.replace(hour=9, minute=30, second=0, microsecond=0).isoformat()
