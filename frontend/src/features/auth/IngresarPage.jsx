// Inicio de sesión: POST /auth/login. Muestra carga en el botón y el error
// que devuelve la API (por ejemplo, 401 con credenciales incorrectas).
import { Alert, Anchor, Button, Container, Paper, PasswordInput, Stack, Text, TextInput, Title } from '@mantine/core';
import { notifications } from '@mantine/notifications';
import { useState } from 'react';
import { Link, Navigate, useLocation, useNavigate } from 'react-router';
import { mensajeDeError } from '../../api/cliente';
import { useAuth } from '../../hooks/useAuth';

export function IngresarPage() {
  const { iniciarSesion, estaAutenticado } = useAuth();
  const navegar = useNavigate();
  const destino = useLocation().state?.desde ?? '/citas';
  const [correo, setCorreo] = useState('');
  const [clave, setClave] = useState('');
  const [cargando, setCargando] = useState(false);
  const [error, setError] = useState(null);

  if (estaAutenticado && !cargando) return <Navigate to={destino} replace />;

  const enviar = async (evento) => {
    evento.preventDefault();
    setCargando(true);
    setError(null);
    try {
      const usuario = await iniciarSesion({ correo, clave });
      notifications.show({ color: 'teal', message: `Bienvenido, ${usuario.nombre.split(' ')[0]}.` });
      navegar(destino, { replace: true });
    } catch (e) {
      setError(mensajeDeError(e));
    } finally {
      setCargando(false);
    }
  };

  return (
    <Container size={420} py="xl">
      <Title order={2} ta="center">Ingresar</Title>
      <Text c="dimmed" size="sm" ta="center" mt={5}>
        ¿No tienes cuenta?{' '}
        <Anchor component={Link} to="/registro" state={{ desde: destino }}>Créala aquí</Anchor>
      </Text>
      <Paper withBorder shadow="sm" p="lg" mt="lg" radius="md">
        <form onSubmit={enviar} noValidate>
          <Stack>
            {error && <Alert color="red" role="alert">{error}</Alert>}
            <TextInput label="Correo" type="email" required value={correo}
              onChange={(e) => setCorreo(e.currentTarget.value)} autoComplete="email" />
            <PasswordInput label="Contraseña" required value={clave}
              onChange={(e) => setClave(e.currentTarget.value)} autoComplete="current-password" />
            <Button type="submit" loading={cargando} disabled={!correo || !clave}>Ingresar</Button>
          </Stack>
        </form>
      </Paper>
    </Container>
  );
}
