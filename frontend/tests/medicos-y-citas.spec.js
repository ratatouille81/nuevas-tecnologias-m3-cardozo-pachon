// Pruebas de integración de los recursos: médicos y citas.
import { expect, test } from '@playwright/test';
import {
  crearCitaPorApi,
  crearPacientePorApi,
  elegirFecha,
  elegirHora,
  ingresarPorInterfaz,
  proximoDiaHabil,
  tokenPorApi,
} from './ayudas';

test('5. carga de médicos: 200, estructura esperada y filtro por especialidad', async ({ page }) => {
  const carga = page.waitForResponse((r) => /\/medicos\?/.test(r.url()) && r.request().method() === 'GET');
  await page.goto('/medicos');
  const r = await carga;
  expect(r.status()).toBe(200);

  const medicos = await r.json();
  expect(Array.isArray(medicos)).toBe(true);
  expect(medicos.length).toBeGreaterThan(0);
  for (const m of medicos) {
    expect(m).toEqual({
      id: expect.any(Number),
      nombre: expect.any(String),
      especialidad: expect.any(String),
      correo: expect.stringContaining('@'),
      activo: true,
    });
  }
  await expect(page.getByTestId('tarjeta-medico')).toHaveCount(medicos.length);

  // El filtro viaja a la API como parámetro y la lista se actualiza.
  const filtrada = page.waitForResponse((r) => r.url().includes('especialidad=Pediatr'));
  await page.getByRole('combobox', { name: 'Especialidad' }).click();
  await page.getByRole('option', { name: 'Pediatría' }).click();
  const rf = await filtrada;
  expect(rf.status()).toBe(200);
  const pediatras = await rf.json();
  expect(pediatras.every((m) => m.especialidad === 'Pediatría')).toBe(true);
  await expect(page.getByTestId('tarjeta-medico')).toHaveCount(pediatras.length);
});

test('6. agendar una cita: POST 201 con la cita completa y aparece en "Mis citas"', async ({ page, request }) => {
  const cuenta = await crearPacientePorApi(request, 'agenda');
  await ingresarPorInterfaz(page, cuenta);

  await page.goto('/citas/nueva?medico=1');
  const fecha = proximoDiaHabil(2);
  await elegirFecha(page, fecha);
  await elegirHora(page, '09:30');
  await page.getByLabel('Motivo de la consulta').fill('Control de tensión arterial');

  const creacion = page.waitForResponse((r) => r.url().endsWith('/citas') && r.request().method() === 'POST');
  await page.getByRole('button', { name: 'Agendar cita' }).last().click();
  const r = await creacion;
  expect(r.status()).toBe(201);
  expect(r.request().headers().authorization).toMatch(/^Bearer /); // viajó con el token
  const cita = await r.json();
  expect(cita).toMatchObject({
    id: expect.any(Number),
    fecha_hora: `${fecha}T09:30:00`,
    motivo: 'Control de tensión arterial',
    estado: 'programada',
    medico: { id: 1, nombre: expect.any(String), especialidad: expect.any(String) },
  });

  await expect(page).toHaveURL(/\/citas$/);
  await expect(page.getByText('Cita agendada')).toBeVisible();
  await expect(page.getByTestId('tarjeta-cita')).toHaveCount(1);
  await expect(page.getByTestId('tarjeta-cita')).toContainText('Control de tensión arterial');
});

test('7. horario ocupado: la API responde 409 y el formulario muestra el motivo', async ({ page, request }) => {
  // Otra persona ya tomó el horario con el médico 3.
  const otra = await crearPacientePorApi(request, 'ocupa');
  const fecha = proximoDiaHabil(3);
  await crearCitaPorApi(request, await tokenPorApi(request, otra), {
    medicoId: 3, fechaHora: `${fecha}T10:00`, motivo: 'Consulta de control',
  });

  const cuenta = await crearPacientePorApi(request, 'choque');
  await ingresarPorInterfaz(page, cuenta);
  await page.goto('/citas/nueva?medico=3');
  await elegirFecha(page, fecha);
  await elegirHora(page, '10:00');
  await page.getByLabel('Motivo de la consulta').fill('Dolor de cabeza frecuente');

  const creacion = page.waitForResponse((r) => r.url().endsWith('/citas') && r.request().method() === 'POST');
  await page.getByRole('button', { name: 'Agendar cita' }).last().click();
  const r = await creacion;
  expect(r.status()).toBe(409);
  expect((await r.json()).error.codigo).toBe(409);
  await expect(page.getByRole('alert')).toContainText('ya tiene una cita en ese horario');
  await expect(page).toHaveURL(/\/citas\/nueva/);
});

test('8. cancelar una cita: PATCH 200 con estado "cancelada" y sale de las programadas', async ({ page, request }) => {
  const cuenta = await crearPacientePorApi(request, 'cancela');
  const token = await tokenPorApi(request, cuenta);
  await crearCitaPorApi(request, token, {
    medicoId: 2, fechaHora: `${proximoDiaHabil(4)}T11:00`, motivo: 'Valoración pediátrica',
  });

  await ingresarPorInterfaz(page, cuenta);
  await expect(page.getByTestId('tarjeta-cita')).toHaveCount(1);
  await page.getByRole('button', { name: 'Cancelar' }).click();

  const cambio = page.waitForResponse((r) => /\/citas\/\d+$/.test(r.url()) && r.request().method() === 'PATCH');
  await page.getByRole('button', { name: 'Sí, cancelar' }).click();
  const r = await cambio;
  expect(r.status()).toBe(200);
  expect(r.request().postDataJSON()).toEqual({ estado: 'cancelada' });
  expect((await r.json()).estado).toBe('cancelada');

  await expect(page.getByText('La cita quedó cancelada.')).toBeVisible();
  await expect(page.getByText('No tienes citas en esta lista.')).toBeVisible();
  await page.getByText('Canceladas').click();
  await expect(page.getByTestId('tarjeta-cita')).toHaveCount(1);
});

test('9. error del servidor: con un 500 la interfaz avisa, ofrece reintentar y se recupera', async ({ page }) => {
  // Mientras "fallar" esté activo, toda petición de médicos recibe un 500
  // a propósito, con una demora para ver también el estado de carga.
  let fallar = true;
  await page.route(/\/medicos\?/, async (ruta) => {
    if (!fallar) return ruta.continue();
    await new Promise((listo) => setTimeout(listo, 800));
    await ruta.fulfill({
      status: 500,
      contentType: 'application/json',
      body: JSON.stringify({ error: { codigo: 500, mensaje: 'Error interno del servicio.', detalles: null } }),
    });
  });

  await page.goto('/medicos');
  await expect(page.getByRole('status')).toContainText('Cargando');
  await expect(page.getByRole('alert')).toContainText('Error interno del servicio.');

  fallar = false; // el servidor "se recupera"
  const recarga = page.waitForResponse((r) => /\/medicos\?/.test(r.url()) && r.status() === 200);
  await page.getByRole('button', { name: 'Reintentar' }).click();
  await recarga;
  await expect(page.getByRole('alert')).toHaveCount(0);
  await expect(page.getByTestId('tarjeta-medico').first()).toBeVisible();
});
