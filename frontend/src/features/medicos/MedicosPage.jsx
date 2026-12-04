// Directorio de médicos: GET /medicos, con filtro por especialidad que viaja
// a la API como parámetro (?especialidad=Pediatría).
import { Avatar, Badge, Button, Card, Group, Select, SimpleGrid, Stack, Text, Title } from '@mantine/core';
import { useMemo, useState } from 'react';
import { Link } from 'react-router';
import { medicosApi } from '../../api/servicios';
import { EstadoAsincrono } from '../../components/EstadoAsincrono';
import { useFetch } from '../../hooks/useFetch';

const iniciales = (nombre) => nombre.split(' ').slice(0, 2).map((p) => p[0]).join('');

export function MedicosPage() {
  const [especialidad, setEspecialidad] = useState(null);

  // Todas las especialidades, para llenar el filtro.
  const todos = useFetch(() => medicosApi.listar(), []);
  const opciones = useMemo(
    () => [...new Set((todos.datos ?? []).map((m) => m.especialidad))].sort(),
    [todos.datos],
  );

  // La lista que se muestra, filtrada por la API.
  const { datos, cargando, error, recargar } = useFetch(
    () => medicosApi.listar(especialidad ? { especialidad } : {}),
    [especialidad],
  );

  return (
    <Stack>
      <Group justify="space-between" align="flex-end">
        <div>
          <Title order={2}>Médicos</Title>
          <Text c="dimmed" size="sm">Elige un profesional y agenda tu cita.</Text>
        </div>
        <Select
          label="Especialidad"
          placeholder="Todas"
          data={opciones}
          value={especialidad}
          onChange={setEspecialidad}
          clearable
          w={240}
          disabled={!opciones.length}
        />
      </Group>

      <EstadoAsincrono
        cargando={cargando}
        error={error}
        onReintentar={recargar}
        vacio={datos?.length === 0}
        mensajeVacio="No hay médicos disponibles para esa especialidad."
      >
        <SimpleGrid cols={{ base: 1, sm: 2, lg: 3 }} data-testid="lista-medicos">
          {datos?.map((m) => (
            <Card key={m.id} withBorder radius="md" padding="lg" data-testid="tarjeta-medico">
              <Group>
                <Avatar color="teal" radius="xl">{iniciales(m.nombre)}</Avatar>
                <div>
                  <Text fw={600}>{m.nombre}</Text>
                  <Badge variant="light" color="teal">{m.especialidad}</Badge>
                </div>
              </Group>
              <Button component={Link} to={`/citas/nueva?medico=${m.id}`} mt="md" variant="light" fullWidth>
                Agendar cita
              </Button>
            </Card>
          ))}
        </SimpleGrid>
      </EstadoAsincrono>
    </Stack>
  );
}
