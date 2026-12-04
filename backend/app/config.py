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

    # Direcciones web (orígenes) a las que el navegador les permite llamar a la API.
    # Varias se separan con coma. Por defecto, el frontend en desarrollo con Vite.
    cors_origenes: str = "http://localhost:5173,http://127.0.0.1:5173"

    @property
    def lista_cors(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.cors_origenes.split(",") if o.strip()]


configuracion = Configuracion()
