// Mapa de rutas de la aplicación. Las rutas dentro de <RutaProtegida> exigen sesión.
import { Route, Routes } from 'react-router';
import { Layout } from './components/Layout';
import { RutaProtegida } from './components/RutaProtegida';
import { IngresarPage } from './features/auth/IngresarPage';
import { RegistroPage } from './features/auth/RegistroPage';
import { MisCitasPage } from './features/citas/MisCitasPage';
import { NuevaCitaPage } from './features/citas/NuevaCitaPage';
import { InicioPage, NoEncontradoPage } from './features/inicio/InicioPage';
import { MedicosPage } from './features/medicos/MedicosPage';

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<InicioPage />} />
        <Route path="medicos" element={<MedicosPage />} />
        <Route path="ingresar" element={<IngresarPage />} />
        <Route path="registro" element={<RegistroPage />} />
        <Route element={<RutaProtegida />}>
          <Route path="citas" element={<MisCitasPage />} />
          <Route path="citas/nueva" element={<NuevaCitaPage />} />
        </Route>
        <Route path="*" element={<NoEncontradoPage />} />
      </Route>
    </Routes>
  );
}
