"""Registro, inicio de sesión, renovación y validación del token."""

import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import obtener_sesion
from app.dependencies import usuario_actual
from app.models import Rol, Usuario
from app.schemas import (
    LoginEntrada,
    RegistroEntrada,
    RenovarEntrada,
    TokensSalida,
    UsuarioSalida,
)
from app.security import (
    TIPO_ACCESO,
    TIPO_RENOVACION,
    crear_token,
    duracion_acceso_segundos,
    generar_hash,
    leer_token,
    verificar_clave,
)

router = APIRouter(prefix="/auth", tags=["Autenticación"])


def _emitir_tokens(usuario: Usuario) -> TokensSalida:
    return TokensSalida(
        access_token=crear_token(usuario.id, TIPO_ACCESO),
        refresh_token=crear_token(usuario.id, TIPO_RENOVACION),
        expira_en=duracion_acceso_segundos(),
    )


@router.post(
    "/registro",
    response_model=UsuarioSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar un paciente",
    responses={409: {"description": "El correo ya está registrado"}},
)
def registrar(datos: RegistroEntrada, sesion: Session = Depends(obtener_sesion)):
    """Crea una cuenta con rol de paciente. El rol de administrador no se
    puede pedir desde aquí: se crea con el script de datos iniciales."""
    if sesion.scalar(select(Usuario).where(Usuario.correo == datos.correo)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Ese correo ya está registrado.")
    usuario = Usuario(
        nombre=datos.nombre,
        correo=datos.correo,
        clave_hash=generar_hash(datos.clave),
        rol=Rol.PACIENTE,
    )
    sesion.add(usuario)
    try:
        sesion.commit()
    except IntegrityError:
        # Dos registros simultáneos con el mismo correo.
        sesion.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Ese correo ya está registrado.")
    sesion.refresh(usuario)
    return usuario


@router.post(
    "/login",
    response_model=TokensSalida,
    summary="Iniciar sesión",
    responses={401: {"description": "Correo o contraseña incorrectos"}},
)
def iniciar_sesion(datos: LoginEntrada, sesion: Session = Depends(obtener_sesion)):
    """Verifica correo y contraseña y entrega un token de acceso y uno de renovación."""
    usuario = sesion.scalar(select(Usuario).where(Usuario.correo == datos.correo))
    # El mismo mensaje para correo inexistente y clave errada: así no se
    # revela qué correos están registrados.
    if usuario is None or not verificar_clave(datos.clave, usuario.clave_hash):
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Correo o contraseña incorrectos.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return _emitir_tokens(usuario)


@router.post(
    "/renovar",
    response_model=TokensSalida,
    summary="Renovar los tokens",
    responses={401: {"description": "Token de renovación inválido o vencido"}},
)
def renovar(datos: RenovarEntrada, sesion: Session = Depends(obtener_sesion)):
    """Recibe el token de renovación y entrega un par de tokens nuevo, sin
    pedir otra vez la contraseña."""
    try:
        usuario_id = leer_token(datos.refresh_token, TIPO_RENOVACION)
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "El token de renovación venció. Inicia sesión de nuevo."
        )
    except jwt.InvalidTokenError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "El token de renovación no es válido.")
    usuario = sesion.get(Usuario, usuario_id)
    if usuario is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "El usuario del token ya no existe.")
    return _emitir_tokens(usuario)


@router.get(
    "/yo",
    response_model=UsuarioSalida,
    summary="Validar el token y ver mi usuario",
    responses={401: {"description": "Sin token, token inválido o vencido"}},
)
def quien_soy(usuario: Usuario = Depends(usuario_actual)):
    """Devuelve el usuario dueño del token. Sirve para comprobar que el token sigue vigente."""
    return usuario
