"""Manejo uniforme de errores.

Todas las respuestas de error tienen la misma forma:

    {"error": {"codigo": 404, "mensaje": "La cita no existe.", "detalles": null}}

así quien consume la API siempre sabe dónde leer qué salió mal.
"""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


# Traducción al español de los errores de validación más comunes de Pydantic.
_MENSAJES = {
    "missing": lambda c: "Este campo es obligatorio.",
    "string_too_short": lambda c: f"Debe tener al menos {c.get('min_length')} caracteres.",
    "string_too_long": lambda c: f"Debe tener máximo {c.get('max_length')} caracteres.",
    "string_type": lambda c: "Debe ser un texto.",
    "int_parsing": lambda c: "Debe ser un número entero.",
    "int_type": lambda c: "Debe ser un número entero.",
    "bool_parsing": lambda c: "Debe ser verdadero o falso.",
    "greater_than": lambda c: f"Debe ser mayor que {c.get('gt')}.",
    "greater_than_equal": lambda c: f"Debe ser mayor o igual que {c.get('ge')}.",
    "less_than_equal": lambda c: f"Debe ser menor o igual que {c.get('le')}.",
    "datetime_parsing": lambda c: "Debe ser una fecha y hora con formato AAAA-MM-DDTHH:MM.",
    "datetime_from_date_parsing": lambda c: "Debe ser una fecha y hora con formato AAAA-MM-DDTHH:MM.",
    "datetime_type": lambda c: "Debe ser una fecha y hora con formato AAAA-MM-DDTHH:MM.",
    "enum": lambda c: f"Debe ser uno de estos valores: {c.get('expected')}.",
    "json_invalid": lambda c: "El cuerpo de la solicitud no es un JSON válido.",
    "model_attributes_type": lambda c: "El cuerpo de la solicitud debe ser un objeto JSON.",
    "dict_type": lambda c: "El cuerpo de la solicitud debe ser un objeto JSON.",
    "extra_forbidden": lambda c: "Este campo no se permite.",
}


def _traducir(error: dict) -> str:
    tipo = error.get("type", "")
    if tipo in _MENSAJES:
        return _MENSAJES[tipo](error.get("ctx") or {})
    if tipo == "value_error" and "email" in error.get("msg", ""):
        return "No es un correo electrónico válido."
    # Errores propios (validadores del dominio) ya vienen en español.
    return error["msg"].removeprefix("Value error, ")


def _respuesta_error(codigo: int, mensaje: str, detalles=None, headers=None):
    return JSONResponse(
        status_code=codigo,
        content={"error": {"codigo": codigo, "mensaje": mensaje, "detalles": detalles}},
        headers=headers,
    )


def registrar_manejadores(app: FastAPI) -> None:
    """Conecta los manejadores de error a la aplicación."""

    @app.exception_handler(StarletteHTTPException)
    async def error_http(_request: Request, exc: StarletteHTTPException):
        # Errores lanzados a propósito en el código (404, 401, 403, 409...).
        mensaje = exc.detail if isinstance(exc.detail, str) else "Error en la solicitud."
        return _respuesta_error(exc.status_code, mensaje, headers=exc.headers)

    @app.exception_handler(RequestValidationError)
    async def error_validacion(_request: Request, exc: RequestValidationError):
        # Datos de entrada que no cumplen el esquema: se dice qué campo y por qué.
        detalles = []
        for error in exc.errors():
            # La ubicación llega como ("body", "correo"); se quita el primer nivel.
            ruta = [str(parte) for parte in error["loc"][1:]] or [str(error["loc"][0])]
            if error.get("type") == "json_invalid":
                ruta = ["cuerpo"]
            detalles.append({"campo": ".".join(ruta), "mensaje": _traducir(error)})
        return _respuesta_error(422, "Los datos enviados no son válidos.", detalles)

    @app.exception_handler(Exception)
    async def error_inesperado(_request: Request, _exc: Exception):
        # Nunca se devuelve el detalle interno del error al cliente.
        return _respuesta_error(500, "Error interno del servicio.")
