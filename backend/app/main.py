"""Punto de entrada de la API de Mi Cita."""

from fastapi import FastAPI

from app.errors import registrar_manejadores
from app.routers import auth, citas, medicos

app = FastAPI(
    title="API de Mi Cita",
    description=(
        "Servicio backend para agendar citas médicas. Las lecturas de médicos son "
        "públicas; crear, modificar y borrar exige un token JWT. Para probar aquí: "
        "inicia sesión en /auth/login, copia el access_token y pégalo en el botón Authorize."
    ),
    version="1.0.0",
)

registrar_manejadores(app)
app.include_router(auth.router)
app.include_router(medicos.router)
app.include_router(citas.router)


@app.get("/", tags=["Estado"], summary="Estado del servicio")
def estado():
    """Comprueba que el servicio está en línea."""
    return {"servicio": "Mi Cita", "estado": "en línea"}
