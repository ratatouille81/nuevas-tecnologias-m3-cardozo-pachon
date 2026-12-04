"""Pruebas de registro, inicio de sesión, renovación y protección con JWT."""

from datetime import datetime, timedelta, timezone

import jwt

from app.config import configuracion
from tests.conftest import CLAVE_PACIENTE


def test_registro_exitoso_no_devuelve_la_clave(cliente):
    respuesta = cliente.post(
        "/auth/registro",
        json={"nombre": "Laura Gómez", "correo": "Laura@Example.com", "clave": "ClaveSegura1"},
    )
    assert respuesta.status_code == 201
    cuerpo = respuesta.json()
    assert cuerpo["correo"] == "laura@example.com"
    assert cuerpo["rol"] == "paciente"
    assert "clave" not in cuerpo and "clave_hash" not in cuerpo


def test_la_clave_se_guarda_con_hash(cliente, sesion_pruebas):
    from app.models import Usuario

    cliente.post(
        "/auth/registro",
        json={"nombre": "Laura Gómez", "correo": "laura@example.com", "clave": "ClaveSegura1"},
    )
    with sesion_pruebas() as sesion:
        usuario = sesion.query(Usuario).one()
        assert usuario.clave_hash != "ClaveSegura1"
        assert usuario.clave_hash.startswith("$2b$")


def test_registro_correo_repetido_responde_409(cliente, paciente):
    respuesta = cliente.post(
        "/auth/registro",
        json={"nombre": "Otra Laura", "correo": "laura@example.com", "clave": "ClaveSegura1"},
    )
    assert respuesta.status_code == 409


def test_registro_datos_invalidos_responde_422_con_detalle(cliente):
    respuesta = cliente.post(
        "/auth/registro", json={"nombre": "L", "correo": "no-es-correo", "clave": "sinnumeros"}
    )
    assert respuesta.status_code == 422
    campos = {d["campo"] for d in respuesta.json()["error"]["detalles"]}
    assert campos == {"nombre", "correo", "clave"}


def test_registro_sin_campos_obligatorios_responde_422(cliente):
    respuesta = cliente.post("/auth/registro", json={})
    assert respuesta.status_code == 422
    mensajes = {d["mensaje"] for d in respuesta.json()["error"]["detalles"]}
    assert mensajes == {"Este campo es obligatorio."}


def test_login_exitoso_entrega_dos_tokens(cliente, paciente):
    respuesta = cliente.post(
        "/auth/login", json={"correo": "laura@example.com", "clave": CLAVE_PACIENTE}
    )
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["token_type"] == "bearer"
    assert cuerpo["access_token"] and cuerpo["refresh_token"]


def test_login_clave_incorrecta_responde_401(cliente, paciente):
    respuesta = cliente.post(
        "/auth/login", json={"correo": "laura@example.com", "clave": "ClaveErrada9"}
    )
    assert respuesta.status_code == 401


def test_login_correo_inexistente_da_el_mismo_mensaje(cliente, paciente):
    errada = cliente.post("/auth/login", json={"correo": "laura@example.com", "clave": "Otra1234"})
    inexistente = cliente.post(
        "/auth/login", json={"correo": "nadie@example.com", "clave": "Otra1234"}
    )
    assert inexistente.status_code == 401
    assert inexistente.json() == errada.json()


def test_yo_con_token_valido(cliente, paciente):
    respuesta = cliente.get("/auth/yo", headers=paciente)
    assert respuesta.status_code == 200
    assert respuesta.json()["correo"] == "laura@example.com"


def test_yo_sin_token_responde_401(cliente):
    respuesta = cliente.get("/auth/yo")
    assert respuesta.status_code == 401
    assert respuesta.json()["error"]["mensaje"] == "Falta el token de acceso."


def test_yo_con_token_falso_responde_401(cliente):
    respuesta = cliente.get("/auth/yo", headers={"Authorization": "Bearer token.falso.123"})
    assert respuesta.status_code == 401


def test_token_firmado_con_otra_clave_responde_401(cliente, paciente):
    ahora = datetime.now(timezone.utc)
    token = jwt.encode(
        {"sub": "1", "tipo": "acceso", "exp": ahora + timedelta(minutes=5)},
        "otra-clave-que-no-es-la-del-servidor-1234567890",
        algorithm="HS256",
    )
    respuesta = cliente.get("/auth/yo", headers={"Authorization": f"Bearer {token}"})
    assert respuesta.status_code == 401


def test_token_vencido_responde_401(cliente, paciente):
    ahora = datetime.now(timezone.utc)
    token = jwt.encode(
        {"sub": "1", "tipo": "acceso", "exp": ahora - timedelta(minutes=1)},
        configuracion.jwt_secret,
        algorithm="HS256",
    )
    respuesta = cliente.get("/auth/yo", headers={"Authorization": f"Bearer {token}"})
    assert respuesta.status_code == 401
    assert "venció" in respuesta.json()["error"]["mensaje"]


def test_renovar_entrega_tokens_nuevos(cliente, paciente):
    tokens = cliente.post(
        "/auth/login", json={"correo": "laura@example.com", "clave": CLAVE_PACIENTE}
    ).json()
    respuesta = cliente.post("/auth/renovar", json={"refresh_token": tokens["refresh_token"]})
    assert respuesta.status_code == 200
    nuevo = respuesta.json()["access_token"]
    assert cliente.get("/auth/yo", headers={"Authorization": f"Bearer {nuevo}"}).status_code == 200


def test_renovar_con_token_de_acceso_responde_401(cliente, paciente):
    tokens = cliente.post(
        "/auth/login", json={"correo": "laura@example.com", "clave": CLAVE_PACIENTE}
    ).json()
    respuesta = cliente.post("/auth/renovar", json={"refresh_token": tokens["access_token"]})
    assert respuesta.status_code == 401


def test_token_de_renovacion_no_sirve_como_acceso(cliente, paciente):
    tokens = cliente.post(
        "/auth/login", json={"correo": "laura@example.com", "clave": CLAVE_PACIENTE}
    ).json()
    encabezado = {"Authorization": f"Bearer {tokens['refresh_token']}"}
    assert cliente.get("/auth/yo", headers=encabezado).status_code == 401
