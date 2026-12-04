// Mis citas: GET /citas (solo las del paciente del token), reprogramar y
// cancelar con PATCH /citas/{id}. Cada acción muestra carga, error o éxito.
import { Alert, Badge, Button, Card, Group, Modal, SegmentedControl, Stack, Text, Title } from '@mantine/core';
import { notifications } from '@mantine/notifications';
import { IconCalendarPlus } from '@tabler/icons-react';
import { useState } from 'react';
import { Link } from 'react-router';
import { citasApi } from '../../api/servicios';
import { EstadoAsincrono } from '../../components/EstadoAsincrono';
import { useAccion } from '../../hooks/useAccion';
import { useFetch } from '../../hooks/useFetch';
import { formatoLargo, unirFechaHora } from '../../utils/fechas';
import { SelectorHorario } from './SelectorHorario';

const COLOR_ESTADO = { programada: 'teal', cancelada: 'gray', atendida: 'blue' };

export function MisCitasPage() {
  const [estado, setEstado] = useState('programada');
  const { datos, cargando, error, recargar } = useFetch(
    () => citasApi.listar(estado === 'todas' ? {} : { estado }),
    [estado],
  );
  const [aCancelar, setACancelar] = useState(null);
  const [aReprogramar, setAReprogramar] = useState(null);

  return (
    <Stack>
      <Group justify="space-between" align="flex-end">
        <Title order={2}>Mis citas</Title>
        <Button component={Link} to="/citas/nueva" leftSection={<IconCalendarPlus size={18} />}>
          Agendar cita
        </Button>
      </Group>
      <SegmentedControl
        value={estado}
        onChange={setEstado}
        data={[
          { value: 'programada', label: 'Programadas' },
          { value: 'cancelada', label: 'Canceladas' },
          { value: 'todas', label: 'Todas' },
        ]}
        w="fit-content"
      />

      <EstadoAsincrono
        cargando={cargando}
        error={error}
        onReintentar={recargar}
        vacio={datos?.length === 0}
        mensajeVacio="No tienes citas en esta lista."
      >
        <Stack data-testid="lista-citas">
          {datos?.map((c) => (
            <Card key={c.id} withBorder radius="md" data-testid="tarjeta-cita">
              <Group justify="space-between" align="flex-start">
                <div>
                  <Text fw={600}>{formatoLargo(c.fecha_hora)}</Text>
                  <Text size="sm">{c.medico.nombre} · {c.medico.especialidad}</Text>
                  <Text size="sm" c="dimmed">{c.motivo}</Text>
                </div>
                <Badge color={COLOR_ESTADO[c.estado]}>{c.estado}</Badge>
              </Group>
              {c.estado === 'programada' && (
                <Group mt="sm" gap="xs">
                  <Button size="xs" variant="light" onClick={() => setAReprogramar(c)}>Reprogramar</Button>
                  <Button size="xs" variant="subtle" color="red" onClick={() => setACancelar(c)}>Cancelar</Button>
                </Group>
              )}
            </Card>
          ))}
        </Stack>
      </EstadoAsincrono>

      <ModalCancelar cita={aCancelar} onCerrar={() => setACancelar(null)} onListo={recargar} />
      <ModalReprogramar cita={aReprogramar} onCerrar={() => setAReprogramar(null)} onListo={recargar} />
    </Stack>
  );
}

function ModalCancelar({ cita, onCerrar, onListo }) {
  const cancelar = useAccion(citasApi.cancelar);

  const confirmar = async () => {
    const r = await cancelar.ejecutar(cita.id);
    if (r.ok) {
      notifications.show({ color: 'teal', message: 'La cita quedó cancelada.' });
      onCerrar();
      onListo();
    }
  };

  return (
    <Modal opened={Boolean(cita)} onClose={() => { cancelar.limpiarError(); onCerrar(); }} title="Cancelar cita">
      <Stack>
        {cancelar.error && <Alert color="red" role="alert">{cancelar.error}</Alert>}
        <Text size="sm">¿Seguro que quieres cancelar la cita del {cita && formatoLargo(cita.fecha_hora)}?</Text>
        <Group justify="flex-end">
          <Button variant="default" onClick={onCerrar}>Volver</Button>
          <Button color="red" loading={cancelar.cargando} onClick={confirmar}>Sí, cancelar</Button>
        </Group>
      </Stack>
    </Modal>
  );
}

function ModalReprogramar({ cita, onCerrar, onListo }) {
  const reprogramar = useAccion(citasApi.reprogramar);
  const [fecha, setFecha] = useState(null);
  const [hora, setHora] = useState(null);

  const cerrar = () => {
    reprogramar.limpiarError();
    setFecha(null);
    setHora(null);
    onCerrar();
  };

  const guardar = async () => {
    const r = await reprogramar.ejecutar(cita.id, unirFechaHora(fecha, hora));
    if (r.ok) {
      notifications.show({ color: 'teal', message: `Cita movida al ${formatoLargo(r.datos.fecha_hora)}.` });
      cerrar();
      onListo();
    }
  };

  return (
    <Modal opened={Boolean(cita)} onClose={cerrar} title="Reprogramar cita">
      <Stack>
        {reprogramar.error && <Alert color="red" role="alert">{reprogramar.error}</Alert>}
        {cita && <Text size="sm" c="dimmed">Fecha actual: {formatoLargo(cita.fecha_hora)}</Text>}
        <SelectorHorario fecha={fecha} hora={hora} onFecha={setFecha} onHora={setHora} />
        <Group justify="flex-end">
          <Button variant="default" onClick={cerrar}>Volver</Button>
          <Button loading={reprogramar.cargando} disabled={!fecha || !hora} onClick={guardar}>Guardar</Button>
        </Group>
      </Stack>
    </Modal>
  );
}
