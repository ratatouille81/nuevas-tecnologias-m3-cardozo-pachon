// Configuración de las pruebas de integración con Playwright.
// Antes de probar, Playwright enciende los dos servidores reales:
//   - la API de Mi Cita (FastAPI) con una base de datos nueva para pruebas;
//   - el frontend en modo desarrollo (Vite).
// Así cada prueba recorre el flujo completo: navegador -> frontend -> API -> base de datos.
import { defineConfig, devices } from '@playwright/test';

const API = 'http://localhost:8000';
const WEB = 'http://localhost:5173';

export default defineConfig({
  testDir: './tests',
  timeout: 60_000,
  fullyParallel: false,
  workers: 1,
  // En la máquina de GitHub, más lenta que un computador local, se permite un
  // reintento por prueba; el informe marca como inestable la que lo necesite.
  retries: process.env.CI ? 1 : 0,
  reporter: [['list'], ['html', { open: 'never' }]],
  use: {
    baseURL: WEB,
    locale: 'es-CO',
    timezoneId: 'America/Bogota',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
  webServer: [
    {
      // Base nueva en cada corrida: migraciones + datos de ejemplo + servidor.
      command:
        'cd ../backend && rm -f e2e.db && .venv/bin/alembic upgrade head && .venv/bin/python -m scripts.datos_iniciales && .venv/bin/uvicorn app.main:app --port 8000',
      url: `${API}/`,
      reuseExistingServer: false,
      timeout: 120_000,
      env: {
        DATABASE_URL: 'sqlite:///./e2e.db',
        // Valores solo para pruebas locales; en producción los genera Render.
        JWT_SECRET: 'clave-solo-para-pruebas-e2e-con-32-caracteres-o-mas',
        ADMIN_CLAVE: 'AdminPruebasE2E1',
        CORS_ORIGENES: WEB,
      },
    },
    {
      command: 'npm run dev -- --port 5173 --strictPort',
      url: WEB,
      reuseExistingServer: false,
      timeout: 120_000,
      env: { VITE_API_URL: API },
    },
  ],
});
