// Pruebas de integración del flujo de autenticación.
// Cada prueba usa el navegador como una persona y, además, revisa la
// respuesta HTTP real que devolvió la API (código y estructura de datos).
import { expect, test } from '@playwright/test';
import { API, CLAVE, correoUnico, crearPacientePorApi } from './ayudas';

test('1. registro exitoso: la API responde 201 y la persona entra a sus citas', async ({ page }) => {
  const correo = correoUnico('registro');
  await page.goto('/registro');
  await page.getByLabel('Nombre completo').fill('Laura Gómez');
  await page.getByLabel('Correo').fill(correo);
  await page.getByLabel('Contraseña').fill(CLAVE);

  const registro = page.waitForResponse((r) => r.url().endsWith('/auth/registro'));
  const login = page.waitForResponse((r) => r.url().endsWith('/auth/login'));
  await page.getByRole('button', { name: 'Crear cuenta' }).last().click();

  const rRegistro = await registro;
  expect(rRegistro.status()).toBe(201);
  const usuario = await rRegistro.json();
  expect(usuario).toEqual({ id: expect.any(Number), nombre: 'Laura Gómez', correo, rol: 'paciente' });

  const rLogin = await login;
  expect(rLogin.status()).toBe(200);
  const tokens = await rLogin.json();
  expect(tokens.access_token).toMatch(/^[\w-]+\.[\w-]+\.[\w-]+$/); // forma de un JWT
  expect(tokens.token_type).toBe('bearer');

  await expect(page).toHaveURL(/\/citas$/);
  await expect(page.getByRole('heading', { name: 'Mis citas' })).toBeVisible();
  await expect(page.getByText('Hola, Laura')).toBeVisible();
});

test('2. registro con correo repetido: la API responde 409 y se muestra el motivo', async ({ page, request }) => {
  const { correo } = await crearPacientePorApi(request, 'repetido');
  await page.goto('/registro');
  await page.getByLabel('Nombre completo').fill('Otra Persona');
  await page.getByLabel('Correo').fill(correo);
  await page.getByLabel('Contraseña').fill(CLAVE);

  const registro = page.waitForResponse((r) => r.url().endsWith('/auth/registro'));
  await page.getByRole('button', { name: 'Crear cuenta' }).last().click();
  const r = await registro;
  expect(r.status()).toBe(409);
  expect(await r.json()).toEqual({
    error: { codigo: 409, mensaje: 'Ese correo ya está registrado.', detalles: null },
  });
  await expect(page.getByRole('alert')).toHaveText('Ese correo ya está registrado.');
  await expect(page).toHaveURL(/\/registro$/);
});

test('3. inicio de sesión con clave incorrecta: 401, mensaje visible y sin token guardado', async ({ page, request }) => {
  const { correo } = await crearPacientePorApi(request, 'clave-errada');
  await page.goto('/ingresar');
  await page.getByLabel('Correo').fill(correo);
  await page.getByLabel('Contraseña').fill('ClaveEquivocada9');

  const login = page.waitForResponse((r) => r.url().endsWith('/auth/login'));
  await page.getByRole('button', { name: 'Ingresar' }).last().click();
  const r = await login;
  expect(r.status()).toBe(401);
  expect((await r.json()).error.mensaje).toBe('Correo o contraseña incorrectos.');

  await expect(page.getByRole('alert')).toHaveText('Correo o contraseña incorrectos.');
  await expect(page).toHaveURL(/\/ingresar$/);
  const sesion = await page.evaluate(() => JSON.parse(localStorage.getItem('mi-cita-sesion'))?.state);
  expect(sesion?.accessToken ?? null).toBeNull();
});

test('4. ruta protegida: sin sesión redirige al ingreso, la API responde 401 y al salir se borra el token', async ({ page, request }) => {
  // La API también protege el recurso: sin token responde 401.
  const sinToken = await request.get(`${API}/citas`);
  expect(sinToken.status()).toBe(401);

  // En la interfaz, la ruta privada lleva al formulario de ingreso.
  await page.goto('/citas');
  await expect(page).toHaveURL(/\/ingresar$/);
  await expect(page.getByRole('link', { name: 'Mis citas' })).toHaveCount(0);

  // Después de entrar, vuelve a la página que se pidió al principio.
  const cuenta = await crearPacientePorApi(request, 'protegida');
  await page.getByLabel('Correo').fill(cuenta.correo);
  await page.getByLabel('Contraseña').fill(cuenta.clave);
  await page.getByRole('button', { name: 'Ingresar' }).last().click();
  await expect(page).toHaveURL(/\/citas$/);

  // Cerrar sesión elimina el token y la ruta vuelve a quedar cerrada.
  await page.getByRole('button', { name: 'Cerrar sesión' }).click();
  const sesion = await page.evaluate(() => JSON.parse(localStorage.getItem('mi-cita-sesion')).state);
  expect(sesion.accessToken).toBeNull();
  expect(sesion.refreshToken).toBeNull();
  await page.goto('/citas');
  await expect(page).toHaveURL(/\/ingresar$/);
});
