// Hook propio de autenticación. Reúne en un solo lugar lo que necesita
// cualquier pantalla: quién es el usuario, si hay sesión, y las acciones de
// registrarse, entrar y salir. Por dentro usa el estado global (Zustand).
import { useCallback } from 'react';
import { authApi } from '../api/servicios';
import { useSesionStore } from '../store/sesion';

export function useAuth() {
  const usuario = useSesionStore((s) => s.usuario);
  const accessToken = useSesionStore((s) => s.accessToken);
  const iniciar = useSesionStore((s) => s.iniciar);
  const cerrar = useSesionStore((s) => s.cerrar);

  // POST /auth/login -> tokens; luego GET /auth/yo -> datos del usuario.
  const iniciarSesion = useCallback(
    async ({ correo, clave }) => {
      const { data: tokens } = await authApi.iniciarSesion({ correo, clave });
      // Se guarda el token primero para que /auth/yo viaje autenticado.
      iniciar({ usuario: null, accessToken: tokens.access_token, refreshToken: tokens.refresh_token });
      try {
        const { data: yo } = await authApi.yo();
        iniciar({ usuario: yo, accessToken: tokens.access_token, refreshToken: tokens.refresh_token });
        return yo;
      } catch (e) {
        cerrar();
        throw e;
      }
    },
    [iniciar, cerrar],
  );

  // POST /auth/registro (201) y, si sale bien, entra de una vez.
  const registrar = useCallback(
    async ({ nombre, correo, clave }) => {
      await authApi.registrar({ nombre, correo, clave });
      return iniciarSesion({ correo, clave });
    },
    [iniciarSesion],
  );

  return {
    usuario,
    estaAutenticado: Boolean(accessToken && usuario),
    iniciarSesion,
    registrar,
    cerrarSesion: cerrar,
  };
}
