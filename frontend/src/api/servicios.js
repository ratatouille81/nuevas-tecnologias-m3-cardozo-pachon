// Funciones que llaman a cada endpoint de la API. Las pantallas no escriben
// URLs: llaman a estas funciones, y si un endpoint cambia se corrige aquí.
import { api } from './cliente';

export const authApi = {
  registrar: (datos) => api.post('/auth/registro', datos), // 201
  iniciarSesion: (datos) => api.post('/auth/login', datos), // 200 con tokens
  yo: () => api.get('/auth/yo'), // 200 con el usuario del token
};

export const medicosApi = {
  listar: (filtros = {}) => api.get('/medicos', { params: { activo: true, ...filtros } }),
  consultar: (id) => api.get(`/medicos/${id}`),
};

export const citasApi = {
  listar: (filtros = {}) => api.get('/citas', { params: filtros }),
  agendar: (datos) => api.post('/citas', datos), // 201
  reprogramar: (id, fechaHora) => api.patch(`/citas/${id}`, { fecha_hora: fechaHora }),
  cancelar: (id) => api.patch(`/citas/${id}`, { estado: 'cancelada' }),
};
