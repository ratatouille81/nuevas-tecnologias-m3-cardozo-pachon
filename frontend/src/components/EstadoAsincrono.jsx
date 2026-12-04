// Muestra el estado de una petición: cargando, error o éxito.
// Toda pantalla que lee datos pasa por aquí, así la persona siempre sabe qué
// está ocurriendo (no hay pantallas en blanco ni errores silenciosos).
import { Alert, Button, Center, Loader, Stack, Text } from '@mantine/core';
import { IconAlertTriangle } from '@tabler/icons-react';
import { useEffect, useState } from 'react';

// Vista de carga. Solo existe mientras se carga: al montarse arranca el reloj
// y, si pasa de 4 segundos, explica por qué tarda (servidor en reposo).
function Cargando() {
  const [lento, setLento] = useState(false);
  useEffect(() => {
    const t = setTimeout(() => setLento(true), 4000);
    return () => clearTimeout(t);
  }, []);

  return (
    <Center py="xl" role="status" aria-live="polite">
      <Stack align="center" gap="xs">
        <Loader />
        <Text c="dimmed" size="sm">Cargando…</Text>
        {lento && (
          <Text c="dimmed" size="xs" ta="center" maw={360}>
            El servidor estaba en reposo y se está despertando. Puede tardar hasta un minuto.
          </Text>
        )}
      </Stack>
    </Center>
  );
}

export function EstadoAsincrono({ cargando, error, onReintentar, vacio, mensajeVacio, children }) {
  if (cargando) return <Cargando />;
  if (error) {
    return (
      <Alert color="red" title="No pudimos cargar la información" icon={<IconAlertTriangle />} role="alert">
        <Stack gap="xs" align="flex-start">
          <Text size="sm">{error}</Text>
          {onReintentar && (
            <Button size="xs" variant="light" color="red" onClick={onReintentar}>
              Reintentar
            </Button>
          )}
        </Stack>
      </Alert>
    );
  }

  if (vacio) {
    return (
      <Text c="dimmed" ta="center" py="xl">
        {mensajeVacio}
      </Text>
    );
  }

  return children;
}
