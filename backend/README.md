# Mi Cita: API backend

> Esta API viene del módulo 2 y en este repositorio vive en la carpeta `backend/`. Las instrucciones de instalación de la raíz del repositorio (README principal) son las vigentes para el módulo 3.

Servicio backend para agendar citas médicas. Un paciente se registra, inicia sesión, consulta los médicos disponibles y agenda, reprograma o cancela sus citas. Un administrador gestiona los médicos y ve todas las citas.

Proyecto académico de la asignatura Nuevas Tecnologías de Desarrollo, módulo 2 (Fundación Universitaria Konrad Lorenz, Tecnología en Desarrollo de Software). Continúa el caso Mi Cita del módulo 1, donde se diseñó la arquitectura del sistema. Mi Cita no corresponde a ninguna EPS real y todos los datos son inventados.

## Integrantes

- Omar Eduardo Cardozo Pachón. Trabajo individual: por mis horarios de trabajo no pude coordinar con un equipo, y no encontré compañeros sin grupo. Por eso el historial de Git tiene un solo autor.

## Modelo de datos

![Diagrama entidad relación](docs/diagrama_er.png)

## Tecnologías

| Pieza | Herramienta | Para qué |
|---|---|---|
| Framework | FastAPI | Rutas de la API, validación y documentación automática |
| Validación | Pydantic | Revisa tipos, formatos y reglas antes de llegar a la lógica |
| ORM | SQLAlchemy 2 | Traduce las clases de Python a tablas |
| Migraciones | Alembic | Crea y versiona el esquema de la base |
| Base de datos | SQLite | Base relacional en un archivo, sin instalar un servidor |
| Autenticación | PyJWT y bcrypt | Tokens firmados y contraseñas con hash |
| Pruebas | pytest y TestClient | Pruebas automáticas de los endpoints |

## Requisitos

- Python 3.12 (el proyecto se probó con 3.12.15).
- Git.

## Instalación

```bash
git clone https://github.com/ratatouille81/nuevas-tecnologias-m2-cardozo-pachon.git
cd nuevas-tecnologias-m2-cardozo-pachon
python -m venv .venv
```

Activar el entorno virtual:

```bash
# Linux o macOS
source .venv/bin/activate
# Windows (PowerShell)
.venv\Scripts\Activate.ps1
```

Instalar las dependencias:

```bash
pip install -r requirements.txt
```

## Variables de entorno

Copia `.env.example` como `.env` y cambia los valores. El archivo `.env` está en `.gitignore`, así que los secretos nunca se suben al repositorio.

```bash
cp .env.example .env        # en Windows: copy .env.example .env
```

| Variable | Qué es | Ejemplo |
|---|---|---|
| `DATABASE_URL` | Dirección de la base de datos | `sqlite:///./mi_cita.db` |
| `JWT_SECRET` | Clave para firmar los tokens. Obligatoria, mínimo 32 caracteres | Genérala con el comando de abajo |
| `ACCESS_TOKEN_MINUTOS` | Vida del token de acceso | `30` |
| `REFRESH_TOKEN_DIAS` | Vida del token de renovación | `7` |
| `ADMIN_NOMBRE`, `ADMIN_CORREO`, `ADMIN_CLAVE` | Cuenta de administrador que crea el script de datos iniciales | `admin@example.com` |

Para generar una clave segura:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Si `JWT_SECRET` falta o es más corta de 32 caracteres, el servicio no arranca: es preferible fallar al inicio que firmar tokens con una clave débil.

## Base de datos y migraciones

```bash
alembic upgrade head                 # crea las tablas
python -m scripts.datos_iniciales    # crea el administrador y cuatro médicos de ejemplo
```

La migración está en `alembic/versions/`. Para un cambio futuro del modelo: `alembic revision --autogenerate -m "descripción"` y luego `alembic upgrade head`.

## Ejecución

```bash
uvicorn app.main:app --reload
```

- API: http://127.0.0.1:8000
- Documentación interactiva (Swagger): http://127.0.0.1:8000/docs
- Documentación alternativa (ReDoc): http://127.0.0.1:8000/redoc

## Pruebas automáticas

```bash
pytest
```

Las pruebas usan una base SQLite en memoria, nueva para cada prueba: no tocan `mi_cita.db` ni necesitan el archivo `.env`. Cubren casos exitosos, datos inválidos, recursos inexistentes, falta de token, token falso, token vencido, token de otro tipo y acceso a recursos de otro usuario. Resultado actual: 55 pruebas, todas pasan.

| Archivo | Qué prueba |
|---|---|
| `tests/test_auth.py` | Registro, hash de la contraseña, inicio de sesión, renovación y validación de tokens |
| `tests/test_medicos.py` | CRUD de médicos, filtros y permisos de administrador |
| `tests/test_citas.py` | CRUD de citas, reglas de horario, choques, permisos por dueño y estados |

### Pruebas manuales

Cada endpoint principal se probó también desde la documentación interactiva (`/docs`), con al menos un caso exitoso y uno de error. Las 26 capturas, con la solicitud y la respuesta, están en [`docs/capturas`](docs/capturas): el nombre de cada archivo dice el caso y el código obtenido (por ejemplo, `14_cita_agendar_409.png`). El caso 26 (`limite=0` en `GET /medicos`) se probó con curl, porque Swagger UI bloquea ese valor antes de enviarlo.

## Autenticación

El servicio usa JSON Web Tokens (JWT) con dos tokens:

- Token de acceso: dura 30 minutos y va en cada petición protegida, en el encabezado `Authorization: Bearer <token>`.
- Token de renovación: dura 7 días y solo sirve para pedir un par nuevo en `/auth/renovar`, sin volver a escribir la contraseña.

Cada token lleva su tipo, así uno no se puede usar en lugar del otro. Las contraseñas se guardan con hash bcrypt, que incluye una sal aleatoria; la contraseña original nunca se guarda ni se devuelve.

Flujo de uso:

1. `POST /auth/registro` crea la cuenta (siempre con rol paciente).
2. `POST /auth/login` entrega `access_token` y `refresh_token`.
3. Se envía `Authorization: Bearer <access_token>` en las peticiones protegidas. En `/docs`, se pega el token en el botón Authorize.
4. Cuando el token de acceso vence (401), `POST /auth/renovar` entrega uno nuevo.

Reglas de autorización:

| Acción | Sin token | Paciente | Administrador |
|---|---|---|---|
| Ver médicos | Sí | Sí | Sí |
| Crear, modificar o borrar médicos | No (401) | No (403) | Sí |
| Agendar una cita | No (401) | Sí, a su nombre | Sí |
| Ver, reprogramar, cancelar o borrar una cita | No (401) | Solo las suyas (403 si es ajena) | Todas |
| Marcar una cita como atendida | No (401) | No (403) | Sí |

## Endpoints

Todas las respuestas son JSON. Los errores tienen siempre la misma forma:

```json
{"error": {"codigo": 404, "mensaje": "No existe una cita con id 7.", "detalles": null}}
```

En los errores de validación (422), `detalles` dice qué campo falló y por qué.

### Autenticación

| Método | Ruta | Protección | Cuerpo | Respuestas |
|---|---|---|---|---|
| POST | `/auth/registro` | Pública | `nombre`, `correo`, `clave` (mínimo 8 caracteres, con letras y números) | 201 usuario, 409 correo repetido, 422 |
| POST | `/auth/login` | Pública | `correo`, `clave` | 200 tokens, 401 credenciales incorrectas, 422 |
| POST | `/auth/renovar` | Pública | `refresh_token` | 200 tokens, 401 token inválido o vencido |
| GET | `/auth/yo` | Token | | 200 usuario, 401 |

### Médicos

| Método | Ruta | Protección | Parámetros o cuerpo | Respuestas |
|---|---|---|---|---|
| GET | `/medicos` | Pública | Filtros opcionales `especialidad`, `activo`; paginación `limite` (1 a 100) y `desde` | 200 lista |
| GET | `/medicos/{id}` | Pública | | 200 médico, 404 |
| POST | `/medicos` | Administrador | `nombre`, `especialidad`, `correo`, `activo` (opcional) | 201, 401, 403, 409 correo repetido, 422 |
| PATCH | `/medicos/{id}` | Administrador | Solo los campos que cambian | 200, 400 sin campos, 401, 403, 404, 409, 422 |
| DELETE | `/medicos/{id}` | Administrador | | 204, 401, 403, 404, 409 si tiene citas |

### Citas

| Método | Ruta | Protección | Parámetros o cuerpo | Respuestas |
|---|---|---|---|---|
| GET | `/citas` | Token | Filtros opcionales `estado`, `medico_id`; paginación `limite` y `desde` | 200 lista (el paciente solo ve las suyas) |
| GET | `/citas/{id}` | Token | | 200, 401, 403 cita ajena, 404 |
| POST | `/citas` | Token | `medico_id`, `fecha_hora` (`2026-12-15T09:30`), `motivo` | 201, 400 médico inexistente o inactivo, 401, 409 choque de horario, 422 |
| PATCH | `/citas/{id}` | Token | `fecha_hora`, `motivo` o `estado` (`cancelada`; `atendida` solo administrador) | 200, 400, 401, 403, 404, 409 cita cerrada o choque, 422 |
| DELETE | `/citas/{id}` | Token | | 204, 401, 403, 404 |

### Reglas del dominio

- Las citas son en hora de Colombia, en franjas de 30 minutos, de lunes a sábado entre las 7:00 y las 17:30, y siempre en el futuro.
- Un médico no puede tener dos citas activas en el mismo horario, y un paciente tampoco puede estar en dos citas a la misma hora (409).
- Una cita cancelada libera su horario. Una cita cancelada o atendida ya no se modifica.
- Un médico con citas no se borra (409): se desactiva con `PATCH {"activo": false}` para conservar el historial.

### Uso de los códigos de estado

| Código | Cuándo |
|---|---|
| 200 | Consulta o modificación exitosa |
| 201 | Recurso creado |
| 204 | Recurso eliminado (sin cuerpo) |
| 400 | La petición está bien formada, pero no se puede cumplir: médico inexistente o inactivo, PATCH sin campos |
| 401 | Falta el token, es falso, venció o las credenciales son incorrectas |
| 403 | El usuario está identificado, pero no tiene permiso |
| 404 | El recurso no existe |
| 409 | Conflicto con el estado actual: correo repetido, choque de horario, cita cerrada, médico con citas |
| 422 | Los datos no cumplen el esquema o las reglas de formato |
| 500 | Error inesperado (el detalle interno no se expone) |

## Decisiones técnicas

- FastAPI: valida los datos con Pydantic a partir de los tipos de Python y genera la documentación OpenAPI sola, así el código y la documentación de los endpoints no se desalinean. Para una API de este tamaño exige menos código que Django REST Framework o Spring Boot.
- Base relacional: el dominio son entidades con relaciones fijas (un paciente tiene muchas citas, un médico tiene muchas citas) y la regla central es de consistencia: un horario no se puede asignar dos veces. Una base relacional hace cumplir esa regla con llaves foráneas y un índice único. Las consultas esperadas (citas de un paciente, agenda de un médico por fecha) son filtros y uniones sobre columnas indexadas.
- SQLite: no necesita servidor, así cualquiera ejecuta el proyecto con los comandos de arriba. El código no depende de SQLite: para pasar a PostgreSQL basta cambiar `DATABASE_URL` e instalar su controlador.
- Índice único parcial: `uq_cita_medico_horario_activa` impide dos citas activas del mismo médico en el mismo horario, pero ignora las canceladas. Así cancelar libera el horario, y si dos pacientes reservan al mismo tiempo la base rechaza la segunda (409).
- Dos tokens: un token de acceso corto limita el daño si se filtra; el de renovación evita pedir la contraseña cada 30 minutos.

## Estructura del proyecto

```
app/
  main.py           punto de entrada y registro de rutas
  config.py         variables de entorno
  database.py       conexión y sesión de SQLAlchemy
  models.py         modelo de datos (Usuario, Medico, Cita)
  schemas.py        validación de entrada y forma de las respuestas
  security.py       hash de contraseñas y tokens JWT
  dependencies.py   usuario actual y permiso de administrador
  errors.py         formato uniforme de errores
  routers/          endpoints de auth, medicos y citas
alembic/            migraciones del esquema
scripts/            datos iniciales
tests/              pruebas automáticas
```

## Flujo de trabajo en Git

Cada funcionalidad se desarrolló en su propia rama (`feature/modelo-datos`, `feature/autenticacion`, `feature/crud`, `feature/pruebas`, `feature/documentacion`, `feature/evidencias`) y se unió a `main` cuando sus pruebas pasaron.
