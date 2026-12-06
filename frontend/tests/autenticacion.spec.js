// Pruebas de integración del flujo de autenticación.
// Cada prueba usa el navegador como una persona y, además, revisa la
// respuesta HTTP real que devolvió la API (código y estructura de datos).
import { expect, test } from '@playwright/test';
import { API, CLAVE, correoUnico, crearPacientePorApi, ingresarPorInterfaz } from './ayudas';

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

test('10. token vencido: ante un 401 el cliente renueva el token una vez y repite la petición', async ({ page, request }) => {
  const cuenta = await crearPacientePorApi(request, 'renovacion');
  await ingresarPorInterfaz(page, cuenta);
  await expect(page).toHaveURL(/\/citas$/);
  await page.waitForLoadState('networkidle'); // termina la carga inicial con el token válido

  // Se reemplaza el token de acceso guardado por uno que la API rechaza,
  // como pasaría cuando el token vence. El token de renovación sigue vigente.
  const tokenViejo = 'token.vencido.invalido';
  await page.evaluate((t) => {
    const guardado = JSON.parse(localStorage.getItem('mi-cita-sesion'));
    guardado.state.accessToken = t;
    localStorage.setItem('mi-cita-sesion', JSON.stringify(guardado));
  }, tokenViejo);

  // Se registran en orden las respuestas de /citas y /auth/renovar.
  const respuestas = [];
  page.on('response', (r) => {
    const { origin, pathname: ruta } = new URL(r.url());
    const esApi = origin === API && r.request().method() !== 'OPTIONS';
    if (esApi && (ruta === '/citas' || ruta === '/auth/renovar')) {
      respuestas.push({ ruta, codigo: r.status(), auth: r.request().headers().authorization });
    }
  });
  const renovar = page.waitForResponse((r) => r.url().endsWith('/auth/renovar'));
  await page.reload();

  const rRenovar = await renovar;
  expect(rRenovar.status()).toBe(200);
  expect((await rRenovar.json()).access_token).toMatch(/^[\w-]+\.[\w-]+\.[\w-]+$/); // forma de un JWT

  // La pantalla carga sin pedir otra vez la contraseña.
  await expect(page.getByRole('heading', { name: 'Mis citas' })).toBeVisible();
  await expect(page).toHaveURL(/\/citas$/);

  // En desarrollo, React monta la pantalla dos veces (modo estricto), así que
  // /citas puede salir dos veces. Lo que importa es la secuencia de cada una:
  // 401 con el token viejo, renovación 200 y repetición 200 con el token nuevo.
  await expect.poll(() => respuestas.filter((x) => x.codigo === 200 && x.ruta === '/citas').length).toBeGreaterThanOrEqual(1);
  const conTokenViejo = respuestas.filter((x) => x.auth === `Bearer ${tokenViejo}`);
  const renovaciones = respuestas.filter((x) => x.ruta === '/auth/renovar');
  const repetidas = respuestas.filter((x) => x.ruta === '/citas' && x.auth !== `Bearer ${tokenViejo}`);
  expect(conTokenViejo.length).toBeGreaterThanOrEqual(1);
  expect(conTokenViejo.every((x) => x.ruta === '/citas' && x.codigo === 401)).toBe(true);
  expect(renovaciones.length).toBeGreaterThanOrEqual(1);
  expect(renovaciones.length).toBeLessThanOrEqual(conTokenViejo.length); // una sola vez por petición rechazada
  expect(renovaciones.every((x) => x.codigo === 200)).toBe(true);
  expect(repetidas.length).toBe(conTokenViejo.length);
  expect(repetidas.every((x) => x.codigo === 200)).toBe(true);
  expect(respuestas.indexOf(renovaciones[0])).toBeGreaterThan(respuestas.indexOf(conTokenViejo[0]));

  // El token nuevo quedó guardado en el estado global y ya no es el viejo.
  const sesion = await page.evaluate(() => JSON.parse(localStorage.getItem('mi-cita-sesion')).state);
  expect(sesion.accessToken).not.toBe(tokenViejo);
  expect(repetidas.at(-1).auth).toBe(`Bearer ${sesion.accessToken}`);
});
