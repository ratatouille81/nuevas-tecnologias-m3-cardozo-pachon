"""Esquemas de entrada y salida. Pydantic valida cada dato antes de que
llegue a la lógica: si algo no cumple, la API responde 422 y dice qué campo falló."""

from datetime import datetime, time, timedelta, timezone

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models import EstadoCita, Rol

# ---------- Usuarios y autenticación ----------


class RegistroEntrada(BaseModel):
    nombre: str = Field(min_length=2, max_length=100, examples=["Laura Gómez"])
    correo: EmailStr = Field(examples=["laura@example.com"])
    # bcrypt solo usa los primeros 72 bytes, por eso el máximo.
    clave: str = Field(min_length=8, max_length=72, examples=["ClaveSegura1"])

    @field_validator("nombre")
    @classmethod
    def nombre_sin_espacios_sobrantes(cls, valor: str) -> str:
        valor = " ".join(valor.split())
        if len(valor) < 2:
            raise ValueError("El nombre debe tener al menos 2 caracteres.")
        return valor

    @field_validator("correo")
    @classmethod
    def correo_en_minusculas(cls, valor: str) -> str:
        return valor.lower()

    @field_validator("clave")
    @classmethod
    def clave_con_letras_y_numeros(cls, valor: str) -> str:
        if not any(c.isalpha() for c in valor) or not any(c.isdigit() for c in valor):
            raise ValueError("La contraseña debe tener al menos una letra y un número.")
        return valor


class LoginEntrada(BaseModel):
    correo: EmailStr = Field(examples=["laura@example.com"])
    clave: str = Field(min_length=1, max_length=72, examples=["ClaveSegura1"])

    @field_validator("correo")
    @classmethod
    def correo_en_minusculas(cls, valor: str) -> str:
        return valor.lower()


class RenovarEntrada(BaseModel):
    refresh_token: str = Field(min_length=1)


class TokensSalida(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expira_en: int = Field(description="Segundos de vida del token de acceso")


class UsuarioSalida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    correo: str
    rol: Rol


# ---------- Médicos ----------


class MedicoEntrada(BaseModel):
    nombre: str = Field(min_length=3, max_length=100, examples=["Andrés Rojas"])
    especialidad: str = Field(min_length=3, max_length=60, examples=["Medicina general"])
    correo: EmailStr = Field(examples=["andres.rojas@example.com"])
    activo: bool = True

    @field_validator("nombre", "especialidad")
    @classmethod
    def texto_limpio(cls, valor: str) -> str:
        return " ".join(valor.split())

    @field_validator("correo")
    @classmethod
    def correo_en_minusculas(cls, valor: str) -> str:
        return valor.lower()


class MedicoActualizacion(BaseModel):
    """PATCH: solo se envían los campos que cambian."""

    nombre: str | None = Field(default=None, min_length=3, max_length=100)
    especialidad: str | None = Field(default=None, min_length=3, max_length=60)
    correo: EmailStr | None = None
    activo: bool | None = None

    @field_validator("nombre", "especialidad")
    @classmethod
    def texto_limpio(cls, valor: str | None) -> str | None:
        return " ".join(valor.split()) if valor is not None else None

    @field_validator("correo")
    @classmethod
    def correo_en_minusculas(cls, valor: str | None) -> str | None:
        return valor.lower() if valor is not None else None


class MedicoSalida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    especialidad: str
    correo: str
    activo: bool


class MedicoResumen(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    especialidad: str


# ---------- Citas ----------

# Colombia no cambia de hora en el año: UTC-5 fijo.
ZONA_COLOMBIA = timezone(timedelta(hours=-5))
HORA_APERTURA = time(7, 0)
HORA_ULTIMA_CITA = time(17, 30)


def ahora_colombia() -> datetime:
    """Fecha y hora actual de Colombia, sin zona (así se guardan las citas)."""
    return datetime.now(ZONA_COLOMBIA).replace(tzinfo=None)


def validar_horario(valor: datetime) -> datetime:
    """Reglas del dominio para la fecha y hora de una cita."""
    if valor.tzinfo is not None:
        # Si llega con zona horaria, se pasa a hora de Colombia.
        valor = valor.astimezone(ZONA_COLOMBIA).replace(tzinfo=None)
    if valor <= ahora_colombia():
        raise ValueError("La cita debe ser en una fecha y hora futura.")
    if valor.weekday() == 6:
        raise ValueError("No se atiende los domingos.")
    if valor.minute not in (0, 30) or valor.second or valor.microsecond:
        raise ValueError("Las citas son en franjas de 30 minutos: la hora debe terminar en :00 o :30.")
    if not HORA_APERTURA <= valor.time() <= HORA_ULTIMA_CITA:
        raise ValueError("El horario de atención es de 7:00 a 18:00; la última cita es a las 17:30.")
    return valor


class CitaEntrada(BaseModel):
    medico_id: int = Field(gt=0, examples=[1])
    fecha_hora: datetime = Field(
        description="Hora de Colombia, en franjas de 30 minutos", examples=["2026-12-15T09:30"]
    )
    motivo: str = Field(min_length=5, max_length=300, examples=["Control de tensión arterial"])

    @field_validator("fecha_hora")
    @classmethod
    def horario_valido(cls, valor: datetime) -> datetime:
        return validar_horario(valor)

    @field_validator("motivo")
    @classmethod
    def motivo_limpio(cls, valor: str) -> str:
        valor = " ".join(valor.split())
        if len(valor) < 5:
            raise ValueError("El motivo debe tener al menos 5 caracteres.")
        return valor


class CitaActualizacion(BaseModel):
    """PATCH: reprogramar, cambiar el motivo o cambiar el estado."""

    fecha_hora: datetime | None = None
    motivo: str | None = Field(default=None, min_length=5, max_length=300)
    estado: EstadoCita | None = None

    @field_validator("fecha_hora")
    @classmethod
    def horario_valido(cls, valor: datetime | None) -> datetime | None:
        return validar_horario(valor) if valor is not None else None

    @field_validator("motivo")
    @classmethod
    def motivo_limpio(cls, valor: str | None) -> str | None:
        return " ".join(valor.split()) if valor is not None else None


class CitaSalida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    paciente_id: int
    fecha_hora: datetime
    motivo: str
    estado: EstadoCita
    medico: MedicoResumen
