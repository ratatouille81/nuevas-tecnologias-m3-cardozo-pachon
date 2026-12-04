"""CRUD de citas. Todo exige token: el paciente solo ve y cambia sus propias
citas; el administrador ve y gestiona todas."""

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import obtener_sesion
from app.dependencies import usuario_actual
from app.models import Cita, EstadoCita, Medico, Rol, Usuario
from app.schemas import CitaActualizacion, CitaEntrada, CitaSalida

router = APIRouter(prefix="/citas", tags=["Citas"])

ERRORES_COMUNES = {401: {"description": "Sin token, token inválido o vencido"}}
ERRORES_CITA = {
    **ERRORES_COMUNES,
    403: {"description": "La cita es de otro paciente o la acción no está permitida"},
    404: {"description": "La cita no existe"},
}


def _es_admin(usuario: Usuario) -> bool:
    return usuario.rol == Rol.ADMINISTRADOR


def _buscar_cita_permitida(sesion: Session, cita_id: int, usuario: Usuario) -> Cita:
    """Devuelve la cita si existe y el usuario tiene derecho a verla."""
    cita = sesion.get(Cita, cita_id)
    if cita is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"No existe una cita con id {cita_id}.")
    if not _es_admin(usuario) and cita.paciente_id != usuario.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Esta cita pertenece a otro paciente.")
    return cita


def _validar_medico_disponible(sesion: Session, medico_id: int) -> Medico:
    medico = sesion.get(Medico, medico_id)
    if medico is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"No existe un médico con id {medico_id}.")
    if not medico.activo:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "El médico no está activo; elige otro.")
    return medico


def _validar_sin_choques(sesion: Session, cita: Cita, excepto_id: int | None = None) -> None:
    """Un médico no atiende dos citas a la vez, y un paciente no puede
    estar en dos citas a la misma hora."""
    activas = select(Cita.id).where(
        Cita.fecha_hora == cita.fecha_hora, Cita.estado != EstadoCita.CANCELADA
    )
    if excepto_id is not None:
        activas = activas.where(Cita.id != excepto_id)
    if sesion.scalar(activas.where(Cita.medico_id == cita.medico_id)):
        raise HTTPException(status.HTTP_409_CONFLICT, "El médico ya tiene una cita en ese horario.")
    if sesion.scalar(activas.where(Cita.paciente_id == cita.paciente_id)):
        raise HTTPException(status.HTTP_409_CONFLICT, "El paciente ya tiene otra cita a esa hora.")


def _guardar(sesion: Session, cita: Cita) -> Cita:
    try:
        sesion.commit()
    except IntegrityError:
        # El índice único de la base atrapa dos reservas simultáneas del mismo horario.
        sesion.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "El médico ya tiene una cita en ese horario.")
    sesion.refresh(cita)
    return cita


@router.get(
    "", response_model=list[CitaSalida], summary="Listar citas", responses=ERRORES_COMUNES
)
def listar_citas(
    estado: EstadoCita | None = Query(default=None, description="Filtra por estado"),
    medico_id: int | None = Query(default=None, gt=0, description="Filtra por médico"),
    limite: int = Query(default=50, ge=1, le=100),
    desde: int = Query(default=0, ge=0),
    sesion: Session = Depends(obtener_sesion),
    usuario: Usuario = Depends(usuario_actual),
):
    """El paciente recibe solo sus citas; el administrador recibe todas."""
    consulta = select(Cita).order_by(Cita.fecha_hora)
    if not _es_admin(usuario):
        consulta = consulta.where(Cita.paciente_id == usuario.id)
    if estado is not None:
        consulta = consulta.where(Cita.estado == estado)
    if medico_id is not None:
        consulta = consulta.where(Cita.medico_id == medico_id)
    return sesion.scalars(consulta.offset(desde).limit(limite)).all()


@router.get(
    "/{cita_id}", response_model=CitaSalida, summary="Consultar una cita", responses=ERRORES_CITA
)
def consultar_cita(
    cita_id: int,
    sesion: Session = Depends(obtener_sesion),
    usuario: Usuario = Depends(usuario_actual),
):
    return _buscar_cita_permitida(sesion, cita_id, usuario)


@router.post(
    "",
    response_model=CitaSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Agendar una cita",
    responses={
        **ERRORES_COMUNES,
        400: {"description": "El médico no existe o no está activo"},
        409: {"description": "Choque de horario"},
    },
)
def agendar_cita(
    datos: CitaEntrada,
    sesion: Session = Depends(obtener_sesion),
    usuario: Usuario = Depends(usuario_actual),
):
    """Agenda una cita a nombre del usuario del token."""
    _validar_medico_disponible(sesion, datos.medico_id)
    cita = Cita(
        paciente_id=usuario.id,
        medico_id=datos.medico_id,
        fecha_hora=datos.fecha_hora,
        motivo=datos.motivo,
    )
    _validar_sin_choques(sesion, cita)
    sesion.add(cita)
    return _guardar(sesion, cita)


@router.patch(
    "/{cita_id}",
    response_model=CitaSalida,
    summary="Reprogramar, cambiar motivo o cancelar una cita",
    responses={
        **ERRORES_CITA,
        400: {"description": "No se envió ningún campo"},
        409: {"description": "La cita ya no se puede modificar o hay choque de horario"},
    },
)
def modificar_cita(
    cita_id: int,
    datos: CitaActualizacion,
    sesion: Session = Depends(obtener_sesion),
    usuario: Usuario = Depends(usuario_actual),
):
    """Solo se modifican citas programadas. El paciente puede pasarla a
    "cancelada"; marcarla como "atendida" es solo del administrador."""
    cita = _buscar_cita_permitida(sesion, cita_id, usuario)
    cambios = datos.model_dump(exclude_unset=True, exclude_none=True)
    if not cambios:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No se envió ningún campo para modificar.")
    if cita.estado != EstadoCita.PROGRAMADA:
        raise HTTPException(
            status.HTTP_409_CONFLICT, f"La cita está {cita.estado.value} y ya no se puede modificar."
        )
    if cambios.get("estado") == EstadoCita.ATENDIDA and not _es_admin(usuario):
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "Solo un administrador puede marcar una cita como atendida."
        )

    for campo, valor in cambios.items():
        setattr(cita, campo, valor)
    if "fecha_hora" in cambios and cita.estado == EstadoCita.PROGRAMADA:
        _validar_sin_choques(sesion, cita, excepto_id=cita.id)
    return _guardar(sesion, cita)


@router.delete(
    "/{cita_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar una cita",
    responses=ERRORES_CITA,
)
def eliminar_cita(
    cita_id: int,
    sesion: Session = Depends(obtener_sesion),
    usuario: Usuario = Depends(usuario_actual),
):
    """Borra la cita del registro. Para conservar el historial, lo
    recomendado es cancelarla con PATCH."""
    cita = _buscar_cita_permitida(sesion, cita_id, usuario)
    sesion.delete(cita)
    sesion.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
