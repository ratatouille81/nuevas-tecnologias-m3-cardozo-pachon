// Estado global de la sesión con Zustand.
// Lo leen componentes que no tienen relación directa entre sí: el menú
// (muestra el nombre y el botón de salir), las rutas protegidas (deciden si
// dejan pasar) y el cliente HTTP (pone el token en cada petición).
// "persist" lo guarda en localStorage para que la sesión sobreviva a una recarga.
import { create } from 'zustand';
import { persist } from 'zustand/middleware';

export const useSesionStore = create(
  persist(
    (set) => ({
      usuario: null, // { id, nombre, correo, rol }
      accessToken: null,
      refreshToken: null,

      iniciar: ({ usuario, accessToken, refreshToken }) =>
        set({ usuario, accessToken, refreshToken }),

      actualizarTokens: ({ accessToken, refreshToken }) =>
        set({ accessToken, refreshToken }),

      // Cerrar sesión borra el token: sin él, la API responde 401.
      cerrar: () => set({ usuario: null, accessToken: null, refreshToken: null }),
    }),
    { name: 'mi-cita-sesion' },
  ),
);
