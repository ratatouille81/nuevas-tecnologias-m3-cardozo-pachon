// Hook propio para ESCRIBIR en la API (crear, modificar, cancelar).
// Igual que useFetch, deja visibles los tres estados, pero la petición no
// sale sola: sale cuando la persona oprime el botón (ejecutar).
import { useCallback, useState } from 'react';
import { mensajeDeError } from '../api/cliente';

export function useAccion(peticion) {
  const [cargando, setCargando] = useState(false);
  const [error, setError] = useState(null);

  const ejecutar = useCallback(
    async (...argumentos) => {
      setCargando(true);
      setError(null);
      try {
        const respuesta = await peticion(...argumentos);
        return { ok: true, datos: respuesta.data };
      } catch (e) {
        const mensaje = mensajeDeError(e);
        setError(mensaje);
        return { ok: false, error: mensaje, estado: e.response?.status };
      } finally {
        setCargando(false);
      }
    },
    [peticion],
  );

  return { ejecutar, cargando, error, limpiarError: () => setError(null) };
}
