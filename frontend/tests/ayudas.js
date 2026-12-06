// Ayudas compartidas por las pruebas: datos inventados y atajos por API.
import { expect } from '@playwright/test';

export const API = 'http://localhost:8000';
export const CLAVE = 'ClaveSegura1';

// Correo único por prueba para que las pruebas no choquen entre sí.
export const correoUnico = (etiqueta) =>
  `${etiqueta}.${Date.now()}.${Math.floor(Math.random() * 1e6)}@example.com`;

// Crea un paciente directamente en la API (preparación rápida de una prueba).
export async function crearPacientePorApi(request, etiqueta = 'paciente') {
  const correo = correoUnico(etiqueta);
  const r = await request.post(`${API}/auth/registro`, {
    data: { nombre: 'Paciente de Prueba', correo, clave: CLAVE },
  });
  expect(r.status()).toBe(201);
  return { correo, clave: CLAVE };
}

export async function tokenPorApi(request, { correo, clave }) {
  const r = await request.post(`${API}/auth/login`, { data: { correo, clave } });
  expect(r.status()).toBe(200);
  return (await r.json()).access_token;
}

// Inicia sesión por la interfaz, como lo haría una persona.
export async function ingresarPorInterfaz(page, { correo, clave }) {
  await page.goto('/ingresar');
  await page.getByLabel('Correo').fill(correo);
  await page.getByLabel('Contraseña').fill(clave);
  const login = page.waitForResponse((r) => r.url().endsWith('/auth/login'));
  await page.getByRole('button', { name: 'Ingresar' }).last().click();
  expect((await login).status()).toBe(200);
}

// Próximo día hábil (lunes a sábado) a partir de pasado mañana, en formato AAAA-MM-DD.
export function proximoDiaHabil(diasMinimos = 2) {
  const d = new Date();
  d.setDate(d.getDate() + diasMinimos);
  if (d.getDay() === 0) d.setDate(d.getDate() + 1);
  const p = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}

const MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto',
  'septiembre', 'octubre', 'noviembre', 'diciembre'];

// Elige un día en el calendario de Mantine (cada día tiene aria-label "5 diciembre 2026").
export async function elegirFecha(page, fechaIso) {
  const [a, m, d] = fechaIso.split('-').map(Number);
  const etiqueta = `${d} ${MESES[m - 1]} ${a}`;
  await page.getByLabel('Fecha').click();
  // Se espera a que el calendario termine de abrirse antes de buscar el día.
  // Antes se miraba solo si el día ya estaba visible: en un equipo lento el
  // calendario aún no aparecía, la prueba avanzaba de mes sin necesidad y
  // terminaba buscando el día en un mes equivocado.
  await page.locator('[data-direction="next"]').first().waitFor();
  const dia = page.getByRole('button', { name: etiqueta, exact: true });
  for (let i = 0; i < 3; i++) {
    try {
      await dia.waitFor({ state: 'visible', timeout: 2_000 });
      break;
    } catch {
      await page.locator('[data-direction="next"]').first().click(); // el día está en el mes siguiente
    }
  }
  await dia.click();
}

export async function elegirHora(page, hora) {
  await page.getByRole('combobox', { name: 'Hora' }).click();
  await page.getByRole('option', { name: hora, exact: true }).click();
}

// Agenda una cita directamente por API (preparación de una prueba).
export async function crearCitaPorApi(request, token, { medicoId, fechaHora, motivo }) {
  const r = await request.post(`${API}/citas`, {
    headers: { Authorization: `Bearer ${token}` },
    data: { medico_id: medicoId, fecha_hora: fechaHora, motivo },
  });
  expect(r.status()).toBe(201);
  return r.json();
}
