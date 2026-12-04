// Cliente HTTP único de la aplicación, construido con Axios.
// Centraliza tres cosas para no repetirlas en cada pantalla:
//   1. La dirección de la API (variable VITE_API_URL).
//   2. El encabezado Authorization con el token JWT.
//   3. El manejo del 401: intenta renovar el token una vez y, si no puede,
//      cierra la sesión.
import axios from 'axios';
import { useSesionStore } from '../store/sesion';

export const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000';

export const api = axios.create({
  baseURL: API_URL,
  // El plan gratuito de Render "duerme" el servicio; despertarlo tarda cerca de un minuto.
  timeout: 90_000,
  headers: { 'Content-Type': 'application/json' },
});

// Antes de cada petición: si hay token, se adjunta.
api.interceptors.request.use((config) => {
  const { accessToken } = useSesionStore.getState();
  if (accessToken) config.headers.Authorization = `Bearer ${accessToken}`;
  return config;
});

// Después de cada respuesta: si el token venció (401), se renueva una sola vez.
let renovacionEnCurso = null;

api.interceptors.response.use(
  (respuesta) => respuesta,
  async (error) => {
    const original = error.config;
    const esRutaDeAuth = original?.url?.startsWith('/auth/');
    const { refreshToken, actualizarTokens, cerrar } = useSesionStore.getState();

    if (error.response?.status === 401 && !esRutaDeAuth && refreshToken && !original._reintento) {
      original._reintento = true;
      try {
        renovacionEnCurso ??= axios
          .post(`${API_URL}/auth/renovar`, { refresh_token: refreshToken })
          .finally(() => (renovacionEnCurso = null));
        const { data } = await renovacionEnCurso;
        actualizarTokens({ accessToken: data.access_token, refreshToken: data.refresh_token });
        original.headers.Authorization = `Bearer ${data.access_token}`;
        return api(original);
      } catch {
        cerrar(); // La ruta protegida ve que no hay sesión y lleva al inicio de sesión.
      }
    } else if (error.response?.status === 401 && !esRutaDeAuth) {
      cerrar();
    }
    return Promise.reject(error);
  },
);

// Convierte cualquier error de Axios en un mensaje claro para la persona.
// La API de Mi Cita responde: {"error": {"codigo", "mensaje", "detalles"}}.
export function mensajeDeError(error) {
  if (error?.code === 'ECONNABORTED') {
    return 'El servidor tardó demasiado en responder. Intenta de nuevo en un momento.';
  }
  if (!error?.response) {
    return 'No hay conexión con el servidor. Revisa tu internet o intenta más tarde.';
  }
  const cuerpo = error.response.data?.error;
  if (cuerpo?.detalles?.length) {
    return cuerpo.detalles.map((d) => `${d.campo}: ${d.mensaje}`).join(' · ');
  }
  return cuerpo?.mensaje ?? `Error inesperado (código ${error.response.status}).`;
}
