// Selector de fecha y franja horaria, reutilizado al agendar y al reprogramar.
import { Group, Select } from '@mantine/core';
import { DatePickerInput } from '@mantine/dates';
import { FRANJAS, esDomingo, manana } from '../../utils/fechas';

export function SelectorHorario({ fecha, hora, onFecha, onHora }) {
  return (
    <Group grow align="flex-start">
      <DatePickerInput
        label="Fecha"
        placeholder="Elige el día"
        value={fecha}
        onChange={onFecha}
        minDate={manana()}
        excludeDate={esDomingo}
        required
        valueFormat="DD/MM/YYYY"
      />
      <Select label="Hora" placeholder="Elige la hora" data={FRANJAS} value={hora} onChange={onHora}
        required searchable />
    </Group>
  );
}
