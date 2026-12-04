// Estructura común de todas las páginas: barra superior con navegación.
import { AppShell, Burger, Button, Group, NavLink, Stack, Text, Title } from '@mantine/core';
import { useDisclosure } from '@mantine/hooks';
import { notifications } from '@mantine/notifications';
import { IconCalendarPlus, IconCalendarEvent, IconStethoscope, IconHome } from '@tabler/icons-react';
import { Link, NavLink as RouterNavLink, Outlet, useNavigate } from 'react-router';
import { useAuth } from '../hooks/useAuth';

const ENLACES = [
  { a: '/', texto: 'Inicio', icono: IconHome, privado: false },
  { a: '/medicos', texto: 'Médicos', icono: IconStethoscope, privado: false },
  { a: '/citas', texto: 'Mis citas', icono: IconCalendarEvent, privado: true },
  { a: '/citas/nueva', texto: 'Agendar cita', icono: IconCalendarPlus, privado: true },
];

export function Layout() {
  const [abierto, { toggle, close }] = useDisclosure();
  const { usuario, estaAutenticado, cerrarSesion } = useAuth();
  const navegar = useNavigate();

  const salir = () => {
    cerrarSesion();
    notifications.show({ color: 'teal', message: 'Cerraste sesión.' });
    navegar('/');
  };

  const enlaces = ENLACES.filter((e) => !e.privado || estaAutenticado).map((e) => (
    <NavLink
      key={e.a}
      component={RouterNavLink}
      to={e.a}
      end
      label={e.texto}
      leftSection={<e.icono size={18} />}
      onClick={close}
    />
  ));

  return (
    <AppShell
      header={{ height: 60 }}
      navbar={{ width: 240, breakpoint: 'sm', collapsed: { mobile: !abierto } }}
      padding="md"
    >
      <AppShell.Header>
        <Group h="100%" px="md" justify="space-between">
          <Group>
            <Burger opened={abierto} onClick={toggle} hiddenFrom="sm" size="sm" aria-label="Abrir menú" />
            <Title order={3} component={Link} to="/" c="teal.8" td="none">
              Mi Cita
            </Title>
          </Group>
          {estaAutenticado ? (
            <Group gap="sm">
              <Text size="sm" visibleFrom="xs">
                Hola, {usuario.nombre.split(' ')[0]}
              </Text>
              <Button variant="default" size="xs" onClick={salir}>
                Cerrar sesión
              </Button>
            </Group>
          ) : (
            <Group gap="xs">
              <Button variant="default" size="xs" component={Link} to="/ingresar">
                Ingresar
              </Button>
              <Button size="xs" component={Link} to="/registro">
                Crear cuenta
              </Button>
            </Group>
          )}
        </Group>
      </AppShell.Header>

      <AppShell.Navbar p="sm">
        <Stack gap={4}>{enlaces}</Stack>
      </AppShell.Navbar>

      <AppShell.Main>
        <Outlet />
      </AppShell.Main>
    </AppShell>
  );
}
