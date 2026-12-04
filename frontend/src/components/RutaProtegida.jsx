// Ruta protegida: si no hay sesión, lleva al inicio de sesión y recuerda a
// dónde quería ir la persona para devolverla allí después de entrar.
import { Navigate, Outlet, useLocation } from 'react-router';
import { useAuth } from '../hooks/useAuth';

export function RutaProtegida() {
  const { estaAutenticado } = useAuth();
  const ubicacion = useLocation();

  if (!estaAutenticado) {
    return <Navigate to="/ingresar" replace state={{ desde: ubicacion.pathname + ubicacion.search }} />;
  }
  return <Outlet />;
}
