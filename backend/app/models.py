"""Modelo de datos: usuarios, médicos y citas."""

import enum
from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    String,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Rol(str, enum.Enum):
    PACIENTE = "paciente"
    ADMINISTRADOR = "administrador"


class EstadoCita(str, enum.Enum):
    PROGRAMADA = "programada"
    CANCELADA = "cancelada"
    ATENDIDA = "atendida"


def _valores(enumeracion):
    """Guarda en la base el valor en texto ("paciente"), no el nombre."""
    return [opcion.value for opcion in enumeracion]


class Usuario(Base):
    """Persona que usa el sistema. Un paciente agenda citas; un
    administrador gestiona los médicos y ve todas las citas."""

    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100))
    correo: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    # Solo se guarda el hash de la contraseña, nunca la contraseña.
    clave_hash: Mapped[str] = mapped_column(String(100))
    rol: Mapped[Rol] = mapped_column(
        Enum(Rol, values_callable=_valores, name="rol", create_constraint=True),
        default=Rol.PACIENTE,
    )
    creado_en: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    citas: Mapped[list["Cita"]] = relationship(back_populates="paciente")


class Medico(Base):
    """Profesional que atiende citas."""

    __tablename__ = "medicos"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100))
    especialidad: Mapped[str] = mapped_column(String(60), index=True)
    correo: Mapped[str] = mapped_column(String(120), unique=True)
    activo: Mapped[bool] = mapped_column(Boolean, default=True)

    citas: Mapped[list["Cita"]] = relationship(back_populates="medico")


class Cita(Base):
    """Cita de un paciente con un médico en una fecha y hora."""

    __tablename__ = "citas"
    # Un médico no puede tener dos citas activas en la misma fecha y hora.
    # Es un índice único parcial: las citas canceladas no cuentan, así el
    # horario queda libre para otro paciente.
    __table_args__ = (
        Index(
            "uq_cita_medico_horario_activa",
            "medico_id",
            "fecha_hora",
            unique=True,
            sqlite_where=text("estado != 'cancelada'"),
            postgresql_where=text("estado != 'cancelada'"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    # RESTRICT: no se puede borrar un usuario o un médico que tenga citas.
    paciente_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="RESTRICT"), index=True
    )
    medico_id: Mapped[int] = mapped_column(
        ForeignKey("medicos.id", ondelete="RESTRICT"), index=True
    )
    fecha_hora: Mapped[datetime] = mapped_column(DateTime)
    motivo: Mapped[str] = mapped_column(String(300))
    estado: Mapped[EstadoCita] = mapped_column(
        Enum(
            EstadoCita, values_callable=_valores, name="estado_cita", create_constraint=True
        ),
        default=EstadoCita.PROGRAMADA,
    )
    creado_en: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    paciente: Mapped[Usuario] = relationship(back_populates="citas")
    medico: Mapped[Medico] = relationship(back_populates="citas")
