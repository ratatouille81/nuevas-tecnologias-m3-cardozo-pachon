"""Contraseñas con hash bcrypt y tokens JWT."""

from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.config import configuracion

TIPO_ACCESO = "acceso"
TIPO_RENOVACION = "renovacion"


def generar_hash(clave: str) -> str:
    """Convierte la contraseña en un hash irreversible con sal aleatoria."""
    return bcrypt.hashpw(clave.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verificar_clave(clave: str, clave_hash: str) -> bool:
    """Compara una contraseña escrita con el hash guardado."""
    return bcrypt.checkpw(clave.encode("utf-8"), clave_hash.encode("utf-8"))


def crear_token(usuario_id: int, tipo: str) -> str:
    """Firma un token para el usuario. El de acceso dura minutos; el de
    renovación dura días y solo sirve para pedir un par de tokens nuevo."""
    ahora = datetime.now(timezone.utc)
    if tipo == TIPO_ACCESO:
        duracion = timedelta(minutes=configuracion.access_token_minutos)
    else:
        duracion = timedelta(days=configuracion.refresh_token_dias)
    contenido = {
        "sub": str(usuario_id),
        "tipo": tipo,
        "iat": ahora,
        "exp": ahora + duracion,
    }
    return jwt.encode(contenido, configuracion.jwt_secret, algorithm=configuracion.jwt_algoritmo)


def leer_token(token: str, tipo_esperado: str) -> int:
    """Valida firma, vencimiento y tipo del token, y devuelve el id del usuario.

    Lanza jwt.ExpiredSignatureError si venció y jwt.InvalidTokenError si la
    firma no coincide, está mal formado o es de otro tipo.
    """
    contenido = jwt.decode(
        token,
        configuracion.jwt_secret,
        algorithms=[configuracion.jwt_algoritmo],
        options={"require": ["exp", "sub", "tipo"]},
    )
    if contenido["tipo"] != tipo_esperado:
        raise jwt.InvalidTokenError("Tipo de token incorrecto.")
    return int(contenido["sub"])


def duracion_acceso_segundos() -> int:
    return configuracion.access_token_minutos * 60
