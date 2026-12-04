"""Dependencias que protegen los endpoints: quién es el usuario y qué puede hacer."""

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.database import obtener_sesion
from app.models import Rol, Usuario
from app.security import TIPO_ACCESO, leer_token

# auto_error=False: si falta el token, respondemos 401 con nuestro propio mensaje.
esquema_bearer = HTTPBearer(auto_error=False, description="Token de acceso JWT")


def _no_autenticado(mensaje: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=mensaje,
        headers={"WWW-Authenticate": "Bearer"},
    )


def usuario_actual(
    credenciales: HTTPAuthorizationCredentials | None = Depends(esquema_bearer),
    sesion: Session = Depends(obtener_sesion),
) -> Usuario:
    """Exige un token de acceso válido y devuelve el usuario dueño del token."""
    if credenciales is None:
        raise _no_autenticado("Falta el token de acceso.")
    try:
        usuario_id = leer_token(credenciales.credentials, TIPO_ACCESO)
    except jwt.ExpiredSignatureError:
        raise _no_autenticado("El token venció. Renuévalo en /auth/renovar.")
    except jwt.InvalidTokenError:
        raise _no_autenticado("El token no es válido.")

    usuario = sesion.get(Usuario, usuario_id)
    if usuario is None:
        raise _no_autenticado("El usuario del token ya no existe.")
    return usuario


def solo_administrador(usuario: Usuario = Depends(usuario_actual)) -> Usuario:
    """Permite el paso solo a usuarios con rol de administrador."""
    if usuario.rol != Rol.ADMINISTRADOR:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Esta acción requiere rol de administrador.",
        )
    return usuario
