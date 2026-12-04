// Registro de paciente: POST /auth/registro (201). Valida en el navegador lo
// básico para dar aviso inmediato; la API vuelve a validar todo (422 o 409).
import { Alert, Anchor, Button, Container, Paper, PasswordInput, Stack, Text, TextInput, Title } from '@mantine/core';
import { notifications } from '@mantine/notifications';
import { useState } from 'react';
import { Link, Navigate, useLocation, useNavigate } from 'react-router';
import { mensajeDeError } from '../../api/cliente';
import { useAuth } from '../../hooks/useAuth';

function validar({ nombre, correo, clave }) {
  const errores = {};
  if (nombre.trim().length < 2) errores.nombre = 'Escribe tu nombre (mínimo 2 caracteres).';
  if (!/^\S+@\S+\.\S+$/.test(correo)) errores.correo = 'Escribe un correo válido.';
  if (clave.length < 8 || !/[a-zA-Z]/.test(clave) || !/\d/.test(clave)) {
    errores.clave = 'Mínimo 8 caracteres, con al menos una letra y un número.';
  }
  return errores;
}

export function RegistroPage() {
  const { registrar, estaAutenticado } = useAuth();
  const navegar = useNavigate();
  const destino = useLocation().state?.desde ?? '/citas';
  const [form, setForm] = useState({ nombre: '', correo: '', clave: '' });
  const [errores, setErrores] = useState({});
  const [cargando, setCargando] = useState(false);
  const [error, setError] = useState(null);

  if (estaAutenticado && !cargando) return <Navigate to={destino} replace />;

  const cambiar = (campo) => (e) => setForm({ ...form, [campo]: e.currentTarget.value });

  const enviar = async (evento) => {
    evento.preventDefault();
    const encontrados = validar(form);
    setErrores(encontrados);
    if (Object.keys(encontrados).length) return;
    setCargando(true);
    setError(null);
    try {
      await registrar(form);
      notifications.show({ color: 'teal', message: 'Cuenta creada. Ya puedes agendar tu cita.' });
      navegar(destino, { replace: true });
    } catch (e) {
      setError(mensajeDeError(e));
    } finally {
      setCargando(false);
    }
  };

  return (
    <Container size={420} py="xl">
      <Title order={2} ta="center">Crear cuenta</Title>
      <Text c="dimmed" size="sm" ta="center" mt={5}>
        ¿Ya tienes cuenta? <Anchor component={Link} to="/ingresar">Ingresa</Anchor>
      </Text>
      <Paper withBorder shadow="sm" p="lg" mt="lg" radius="md">
        <form onSubmit={enviar} noValidate>
          <Stack>
            {error && <Alert color="red" role="alert">{error}</Alert>}
            <TextInput label="Nombre completo" required value={form.nombre} onChange={cambiar('nombre')}
              error={errores.nombre} autoComplete="name" />
            <TextInput label="Correo" type="email" required value={form.correo} onChange={cambiar('correo')}
              error={errores.correo} autoComplete="email" />
            <PasswordInput label="Contraseña" required value={form.clave} onChange={cambiar('clave')}
              error={errores.clave} description="Mínimo 8 caracteres, con letras y números."
              autoComplete="new-password" />
            <Button type="submit" loading={cargando}>Crear cuenta</Button>
          </Stack>
        </form>
      </Paper>
    </Container>
  );
}
