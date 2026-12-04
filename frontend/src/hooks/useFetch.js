// Hook propio para LEER datos de la API.
// Expone de forma explícita los tres estados de toda operación asíncrona:
//   cargando: la petición está en curso.
//   error:    la petición falló (mensaje listo para mostrar).
//   datos:    la petición salió bien (éxito).
// Uso: const { datos, cargando, error, recargar } = useFetch(() => medicosApi.listar(), []);
import { useCallback, useEffect, useRef, useState } from 'react';
import { mensajeDeError } from '../api/cliente';

export function useFetch(peticion, dependencias = []) {
  const [datos, setDatos] = useState(null);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState(null);
  const ultimaPeticion = useRef(0);

  const ejecutar = useCallback(async () => {
    // Si el usuario cambia un filtro rápido, solo cuenta la respuesta más reciente.
    const id = ++ultimaPeticion.current;
    setCargando(true);
    setError(null);
    try {
      const respuesta = await peticion();
      if (id === ultimaPeticion.current) setDatos(respuesta.data);
    } catch (e) {
      if (id === ultimaPeticion.current) setError(mensajeDeError(e));
    } finally {
      if (id === ultimaPeticion.current) setCargando(false);
    }
    // Las dependencias las define quien usa el hook (por ejemplo, un filtro).
    // oxlint-disable-next-line react/use-memo, react-hooks/exhaustive-deps
  }, dependencias);

  useEffect(() => {
    ejecutar();
  }, [ejecutar]);

  return { datos, cargando, error, recargar: ejecutar };
}
