"""CRUD de médicos. Leer es público; crear, modificar y borrar es solo para administradores."""

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import exists, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import obtener_sesion
from app.dependencies import solo_administrador
from app.models import Cita, Medico, Usuario
from app.schemas import MedicoActualizacion, MedicoEntrada, MedicoSalida

router = APIRouter(prefix="/medicos", tags=["Médicos"])

ERRORES_ESCRITURA = {
    401: {"description": "Sin token, token inválido o vencido"},
    403: {"description": "El usuario no es administrador"},
}


def _buscar_medico(sesion: Session, medico_id: int) -> Medico:
    medico = sesion.get(Medico, medico_id)
    if medico is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"No existe un médico con id {medico_id}.")
    return medico


def _correo_en_uso(sesion: Session, correo: str, excepto_id: int | None = None) -> bool:
    consulta = select(Medico.id).where(Medico.correo == correo)
    if excepto_id is not None:
        consulta = consulta.where(Medico.id != excepto_id)
    return sesion.scalar(consulta) is not None


@router.get("", response_model=list[MedicoSalida], summary="Listar médicos")
def listar_medicos(
    especialidad: str | None = Query(default=None, description="Filtra por especialidad"),
    activo: bool | None = Query(default=None, description="Filtra por estado activo"),
    limite: int = Query(default=50, ge=1, le=100),
    desde: int = Query(default=0, ge=0),
    sesion: Session = Depends(obtener_sesion),
):
    """Lista los médicos, con filtros opcionales y paginación."""
    consulta = select(Medico).order_by(Medico.id)
    if especialidad:
        consulta = consulta.where(Medico.especialidad.ilike(especialidad.strip()))
    if activo is not None:
        consulta = consulta.where(Medico.activo == activo)
    return sesion.scalars(consulta.offset(desde).limit(limite)).all()


@router.get(
    "/{medico_id}",
    response_model=MedicoSalida,
    summary="Consultar un médico",
    responses={404: {"description": "El médico no existe"}},
)
def consultar_medico(medico_id: int, sesion: Session = Depends(obtener_sesion)):
    return _buscar_medico(sesion, medico_id)


@router.post(
    "",
    response_model=MedicoSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Crear un médico",
    responses={**ERRORES_ESCRITURA, 409: {"description": "El correo ya está en uso"}},
)
def crear_medico(
    datos: MedicoEntrada,
    sesion: Session = Depends(obtener_sesion),
    _admin: Usuario = Depends(solo_administrador),
):
    if _correo_en_uso(sesion, datos.correo):
        raise HTTPException(status.HTTP_409_CONFLICT, "Ya existe un médico con ese correo.")
    medico = Medico(**datos.model_dump())
    sesion.add(medico)
    try:
        sesion.commit()
    except IntegrityError:
        sesion.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Ya existe un médico con ese correo.")
    sesion.refresh(medico)
    return medico


@router.patch(
    "/{medico_id}",
    response_model=MedicoSalida,
    summary="Modificar un médico",
    responses={
        **ERRORES_ESCRITURA,
        404: {"description": "El médico no existe"},
        409: {"description": "El correo ya está en uso"},
    },
)
def modificar_medico(
    medico_id: int,
    datos: MedicoActualizacion,
    sesion: Session = Depends(obtener_sesion),
    _admin: Usuario = Depends(solo_administrador),
):
    """Cambia solo los campos enviados. Para retirar a un médico sin perder
    su historial, se envía {"activo": false}."""
    medico = _buscar_medico(sesion, medico_id)
    cambios = datos.model_dump(exclude_unset=True, exclude_none=True)
    if not cambios:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No se envió ningún campo para modificar.")
    if "correo" in cambios and _correo_en_uso(sesion, cambios["correo"], excepto_id=medico_id):
        raise HTTPException(status.HTTP_409_CONFLICT, "Ya existe un médico con ese correo.")
    for campo, valor in cambios.items():
        setattr(medico, campo, valor)
    sesion.commit()
    sesion.refresh(medico)
    return medico


@router.delete(
    "/{medico_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar un médico",
    responses={
        **ERRORES_ESCRITURA,
        404: {"description": "El médico no existe"},
        409: {"description": "El médico tiene citas registradas"},
    },
)
def eliminar_medico(
    medico_id: int,
    sesion: Session = Depends(obtener_sesion),
    _admin: Usuario = Depends(solo_administrador),
):
    """Borra un médico sin citas. Si tiene citas, se responde 409 para no
    perder el historial; en ese caso se desactiva con PATCH."""
    medico = _buscar_medico(sesion, medico_id)
    if sesion.scalar(select(exists().where(Cita.medico_id == medico_id))):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "El médico tiene citas registradas. Desactívalo con PATCH en lugar de borrarlo.",
        )
    sesion.delete(medico)
    sesion.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
