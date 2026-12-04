"""Crea la cuenta de administrador y unos médicos de ejemplo.

Uso (después de aplicar las migraciones):

    python -m scripts.datos_iniciales

Los datos son inventados. La contraseña del administrador sale de la
variable ADMIN_CLAVE del archivo .env; no está escrita en el código.
"""

from sqlalchemy import select

from app.config import configuracion
from app.database import SesionLocal
from app.models import Medico, Rol, Usuario
from app.security import generar_hash

MEDICOS_EJEMPLO = [
    ("Andrés Rojas", "Medicina general", "andres.rojas@example.com"),
    ("Camila Torres", "Pediatría", "camila.torres@example.com"),
    ("Julián Herrera", "Medicina interna", "julian.herrera@example.com"),
    ("Natalia Pérez", "Dermatología", "natalia.perez@example.com"),
]


def main() -> None:
    if not configuracion.admin_clave:
        raise SystemExit("Falta ADMIN_CLAVE en el archivo .env.")

    with SesionLocal() as sesion:
        correo = configuracion.admin_correo.lower()
        if sesion.scalar(select(Usuario).where(Usuario.correo == correo)) is None:
            sesion.add(
                Usuario(
                    nombre=configuracion.admin_nombre,
                    correo=correo,
                    clave_hash=generar_hash(configuracion.admin_clave),
                    rol=Rol.ADMINISTRADOR,
                )
            )
            print(f"Administrador creado: {correo}")
        else:
            print(f"El administrador {correo} ya existía.")

        for nombre, especialidad, correo_medico in MEDICOS_EJEMPLO:
            if sesion.scalar(select(Medico).where(Medico.correo == correo_medico)) is None:
                sesion.add(Medico(nombre=nombre, especialidad=especialidad, correo=correo_medico))
                print(f"Médico creado: {nombre} ({especialidad})")
        sesion.commit()


if __name__ == "__main__":
    main()
