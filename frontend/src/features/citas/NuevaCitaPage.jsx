// Agendar una cita: GET /medicos para elegir y POST /citas (201).
// Si el horario ya está tomado, la API responde 409 y se muestra el motivo.
import { Alert, Button, Container, Paper, Select, Stack, Text, Textarea, Title } from '@mantine/core';
import { notifications } from '@mantine/notifications';
import { useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router';
import { citasApi, medicosApi } from '../../api/servicios';
import { EstadoAsincrono } from '../../components/EstadoAsincrono';
import { useAccion } from '../../hooks/useAccion';
import { useFetch } from '../../hooks/useFetch';
import { unirFechaHora } from '../../utils/fechas';
import { SelectorHorario } from './SelectorHorario';

export function NuevaCitaPage() {
  const [parametros] = useSearchParams();
  const navegar = useNavigate();
  const medicos = useFetch(() => medicosApi.listar(), []);
  const agendar = useAccion(citasApi.agendar);

  const [medicoId, setMedicoId] = useState(parametros.get('medico'));
  const [fecha, setFecha] = useState(null);
  const [hora, setHora] = useState(null);
  const [motivo, setMotivo] = useState('');

  const completo = medicoId && fecha && hora && motivo.trim().length >= 5;

  const enviar = async (evento) => {
    evento.preventDefault();
    const resultado = await agendar.ejecutar({
      medico_id: Number(medicoId),
      fecha_hora: unirFechaHora(fecha, hora),
      motivo: motivo.trim(),
    });
    if (resultado.ok) {
      notifications.show({ color: 'teal', title: 'Cita agendada', message: 'Te esperamos en la fecha elegida.' });
      navegar('/citas');
    }
  };

  return (
    <Container size={560}>
      <Title order={2}>Agendar cita</Title>
      <Text c="dimmed" size="sm" mb="md">Lunes a sábado, de 7:00 a. m. a 5:30 p. m., en franjas de 30 minutos.</Text>
      <EstadoAsincrono cargando={medicos.cargando} error={medicos.error} onReintentar={medicos.recargar}>
        <Paper withBorder p="lg" radius="md">
          <form onSubmit={enviar}>
            <Stack>
              {agendar.error && <Alert color="red" role="alert">{agendar.error}</Alert>}
              <Select
                label="Médico"
                placeholder="Elige el médico"
                data={(medicos.datos ?? []).map((m) => ({ value: String(m.id), label: `${m.nombre} · ${m.especialidad}` }))}
                value={medicoId}
                onChange={setMedicoId}
                required
                searchable
              />
              <SelectorHorario fecha={fecha} hora={hora} onFecha={setFecha} onHora={setHora} />
              <Textarea label="Motivo de la consulta" placeholder="Ej.: control de tensión arterial"
                value={motivo} onChange={(e) => setMotivo(e.currentTarget.value)} required minRows={3}
                description="Mínimo 5 caracteres." />
              <Button type="submit" loading={agendar.cargando} disabled={!completo}>Agendar cita</Button>
            </Stack>
          </form>
        </Paper>
      </EstadoAsincrono>
    </Container>
  );
}
