// Página de inicio pública.
import { Button, Container, Group, SimpleGrid, Text, ThemeIcon, Title } from '@mantine/core';
import { IconCalendarEvent, IconLock, IconStethoscope } from '@tabler/icons-react';
import { Link } from 'react-router';
import { useAuth } from '../../hooks/useAuth';

const PUNTOS = [
  { icono: IconStethoscope, titulo: 'Elige tu médico', texto: 'Consulta el directorio y filtra por especialidad.' },
  { icono: IconCalendarEvent, titulo: 'Agenda en minutos', texto: 'Escoge día y hora; el sistema evita choques de horario.' },
  { icono: IconLock, titulo: 'Tus citas, solo tuyas', texto: 'Cada paciente ve y gestiona únicamente sus citas.' },
];

export function InicioPage() {
  const { estaAutenticado } = useAuth();
  return (
    <Container size="md" py="xl">
      <Title order={1}>Agenda tu cita médica sin filas ni llamadas</Title>
      <Text c="dimmed" size="lg" mt="sm" maw={620}>
        Mi Cita conecta a los pacientes con los médicos disponibles. Reserva, reprograma o cancela desde cualquier dispositivo.
      </Text>
      <Group mt="lg">
        <Button size="md" component={Link} to={estaAutenticado ? '/citas/nueva' : '/registro'}>
          {estaAutenticado ? 'Agendar una cita' : 'Crear mi cuenta'}
        </Button>
        <Button size="md" variant="default" component={Link} to="/medicos">Ver médicos</Button>
      </Group>
      <SimpleGrid cols={{ base: 1, sm: 3 }} mt={48}>
        {PUNTOS.map((p) => (
          <div key={p.titulo}>
            <ThemeIcon size="lg" variant="light" color="teal"><p.icono size={20} /></ThemeIcon>
            <Text fw={600} mt="sm">{p.titulo}</Text>
            <Text size="sm" c="dimmed">{p.texto}</Text>
          </div>
        ))}
      </SimpleGrid>
    </Container>
  );
}

export function NoEncontradoPage() {
  return (
    <Container py="xl">
      <Title order={2}>Página no encontrada</Title>
      <Button mt="md" component={Link} to="/">Volver al inicio</Button>
    </Container>
  );
}
