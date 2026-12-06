# Mi Cita: aplicación web full-stack

Aplicación web para agendar citas médicas. Un paciente crea su cuenta, consulta el directorio de médicos, agenda una cita y luego la reprograma o la cancela. La interfaz está hecha con React y consume la API REST de Mi Cita, construida con FastAPI en el módulo anterior.

Proyecto integrador de la asignatura Nuevas Tecnologías de Desarrollo, módulo 3 (Fundación Universitaria Konrad Lorenz, Tecnología en Desarrollo de Software). Mi Cita no corresponde a ninguna EPS real y todos los datos son inventados.

## Despliegue en producción

- Aplicación web (Vercel): https://mi-cita-m3.vercel.app
- API (Render): https://mi-cita-api.onrender.com
- Documentación interactiva de la API: https://mi-cita-api.onrender.com/docs

La API está en el plan gratuito de Render, que apaga el servicio tras unos 15 minutos sin uso. La primera petición después de una pausa puede tardar cerca de un minuto mientras el servicio despierta; la interfaz lo avisa con un mensaje bajo el indicador de carga. Además, la base de datos del plan gratuito se reinicia con cada despliegue: al arrancar, el servicio vuelve a crear los médicos de ejemplo.

## Integrantes

- Omar Eduardo Cardozo Pachón. Trabajo individual, como en los módulos anteriores: por mis horarios de trabajo no pude coordinar con un equipo. Por eso el historial de Git tiene un solo autor y cada bloque de trabajo tiene su propia rama `feature/...`.

## Funcionalidades

1. Cuenta del paciente: registro, inicio de sesión y cierre de sesión. Las páginas de citas son privadas: sin sesión, la aplicación lleva al formulario de ingreso y, después de entrar, devuelve a la página que se había pedido.
2. Directorio de médicos: listado público con filtro por especialidad. El filtro viaja a la API como parámetro de consulta.
3. Mis citas: agendar (médico, día, franja de 30 minutos y motivo), ver la lista por estado, reprogramar y cancelar.

Cada petición a la API muestra sus tres estados: cargando (indicador y, si tarda, aviso de que el servidor está despertando), error (mensaje de la API y botón para reintentar) y éxito (datos en pantalla y notificación).

## Tecnologías

| Capa | Herramienta | Para qué |
|---|---|---|
| Interfaz | React 19 | Librería de componentes: dibuja la interfaz a partir del estado |
| Herramienta de construcción | Vite | Servidor de desarrollo y empaquetado para producción |
| Navegación | React Router | Rutas públicas, rutas privadas y redirecciones |
| Componentes UI | Mantine 9 | Formularios, calendario, indicadores de carga, alertas y notificaciones |
| Cliente HTTP | Axios | Peticiones a la API con el token JWT en un interceptor |
| Estado global | Zustand | Sesión del usuario compartida entre componentes, guardada en localStorage |
| Pruebas | Playwright | Pruebas de integración en un navegador real contra la API real |
| API | FastAPI, SQLAlchemy, Alembic, SQLite, PyJWT, bcrypt | Backend del módulo 2 (carpeta `backend/`) |
| Despliegue | Vercel (frontend) y Render (API) | Publicación gratuita conectada al repositorio |

## Estructura del repositorio

```
backend/                 API de Mi Cita (FastAPI), ver backend/README.md
frontend/
  src/
    api/                 cliente Axios y funciones por endpoint
    store/               estado global de la sesión (Zustand)
    hooks/               useAuth, useFetch y useAccion
    components/          Layout, RutaProtegida y EstadoAsincrono
    features/            una carpeta por dominio
      auth/              registro e inicio de sesión
      medicos/           directorio de médicos
      citas/             agendar y gestionar citas
      inicio/            página de inicio
    utils/               fechas y franjas horarias
  tests/                 pruebas de integración con Playwright
render.yaml              instrucciones de despliegue de la API en Render
```

## Ejecución local

Requisitos: Python 3.12, Node.js 20 o superior y Git.

### 1. API (terminal 1)

```bash
git clone https://github.com/ratatouille81/nuevas-tecnologias-m3-cardozo-pachon.git
cd nuevas-tecnologias-m3-cardozo-pachon/backend
python -m venv .venv
source .venv/bin/activate        # en Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env             # y completar JWT_SECRET y ADMIN_CLAVE
alembic upgrade head
python -m scripts.datos_iniciales
uvicorn app.main:app --reload --port 8000
```

La API queda en http://localhost:8000 y su documentación en http://localhost:8000/docs.

### 2. Aplicación web (terminal 2)

```bash
cd nuevas-tecnologias-m3-cardozo-pachon/frontend
npm install
cp .env.example .env.local       # VITE_API_URL=http://localhost:8000
npm run dev
```

La aplicación queda en http://localhost:5173.

## Pruebas de integración

Las pruebas usan Playwright. Antes de empezar, Playwright enciende solo la API (con una base de datos nueva para pruebas) y la aplicación web; luego abre un navegador, recorre cada flujo como lo haría una persona y revisa la respuesta HTTP real de la API: código de estado y estructura de los datos.

```bash
cd frontend
npx playwright install chromium   # solo la primera vez
npx playwright test
npx playwright show-report         # informe en el navegador
```

Requiere haber creado antes el entorno `backend/.venv` del paso 1 (no hace falta el archivo `.env`: la configuración de pruebas trae sus propios valores).

| # | Flujo | Qué verifica |
|---|---|---|
| 1 | Registro exitoso | `POST /auth/registro` responde 201 con `{id, nombre, correo, rol}`; `POST /auth/login` responde 200 con un JWT; la persona llega a "Mis citas" |
| 2 | Registro con correo repetido | 409 con `{"error": {"codigo", "mensaje", "detalles"}}` y el mensaje en pantalla |
| 3 | Inicio de sesión con clave incorrecta | 401, mensaje en pantalla y ningún token guardado |
| 4 | Ruta protegida y cierre de sesión | `GET /citas` sin token responde 401; la ruta privada redirige al ingreso; al salir se borra el token |
| 5 | Carga de médicos | `GET /medicos` responde 200 con la estructura esperada; el filtro por especialidad viaja a la API |
| 6 | Agendar una cita | `POST /citas` responde 201 con la cita completa, viaja con el token y la cita aparece en la lista |
| 7 | Horario ocupado | 409 por choque de horario y el motivo en el formulario |
| 8 | Cancelar una cita | `PATCH /citas/{id}` con `{"estado": "cancelada"}` responde 200 y la cita sale de las programadas |
| 9 | Error del servidor | Con un 500 simulado, la interfaz muestra la carga, luego el error con "Reintentar", y se recupera |
| 10 | Token vencido | Ante un 401, el cliente llama una vez a `POST /auth/renovar` (200), repite la petición con el token nuevo (200) y la persona sigue en su página sin volver a escribir la contraseña |

Las pruebas de la API del módulo 2 (pytest) siguen disponibles en `backend/`: `python -m pytest`.

### Revisión automática en GitHub

El archivo `.github/workflows/pruebas.yml` le pide a GitHub Actions que, cada vez que se sube un cambio, encienda una máquina limpia y corra todo: las pruebas de la API con pytest, la compilación de producción del frontend y las pruebas de integración con Playwright. El resultado aparece junto a cada commit en la pestaña Actions del repositorio; si una prueba falla, el commit queda marcado en rojo y el informe de Playwright queda disponible para descargar.

## Decisiones técnicas

- React con Vite y no Next.js. Mi Cita es una aplicación privada detrás de un inicio de sesión: no necesita posicionamiento en buscadores ni renderizado en el servidor, que es la principal ventaja de Next.js. Una aplicación de página única (SPA) renderizada en el cliente es más simple de construir, probar y desplegar como sitio estático.
- Zustand para el estado global. La sesión la necesitan componentes sin relación directa (barra superior, rutas protegidas, cliente HTTP). Zustand lo resuelve con un solo archivo y sin el código repetitivo de Redux; su middleware `persist` guarda la sesión para que sobreviva a una recarga.
- Hooks propios en lugar de una librería de datos. `useFetch` (lecturas) y `useAccion` (escrituras) exponen de forma explícita `cargando`, `error` y `datos`, que es justo lo que el proyecto debía demostrar. React Query habría resuelto lo mismo con caché, pero ocultaría ese manejo.
- Un solo cliente Axios. El interceptor de petición pone el token; el de respuesta, ante un 401, renueva el token una vez con `/auth/renovar` y, si no puede, cierra la sesión. La prueba 10 comprueba esa renovación.
- Pruebas de extremo a extremo con Playwright y no simuladas con msw. Prueban el sistema completo (navegador, React, API y base de datos) y leen las respuestas HTTP reales. Solo la prueba 9 simula una respuesta, porque un error 500 real no se puede provocar a voluntad.
- Vercel y Render en planes gratuitos. Se conectan al repositorio y publican solos cada cambio. `vercel.json` redirige todas las rutas a `index.html`, porque en una SPA las rutas las resuelve React Router en el navegador.

## Uso de inteligencia artificial

El código, las pruebas y esta documentación se elaboraron con apoyo de Claude (Anthropic), que escribió, validó y corrigió el código bajo mi dirección y revisión. Las decisiones del proyecto y la reflexión son mías.
