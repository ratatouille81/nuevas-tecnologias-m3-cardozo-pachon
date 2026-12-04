"""Configuración del servicio, leída de variables de entorno o del archivo .env."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Configuracion(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./mi_cita.db"
    # Sin valor por defecto: si falta la clave, el servicio no arranca.
    # Mínimo 32 caracteres, lo recomendado para firmar con HS256 (RFC 7518).
    jwt_secret: str = Field(min_length=32)
    jwt_algoritmo: str = "HS256"
    access_token_minutos: int = 30
    refresh_token_dias: int = 7

    admin_nombre: str = "Administrador Mi Cita"
    admin_correo: str = "admin@example.com"
    admin_clave: str | None = None


configuracion = Configuracion()
