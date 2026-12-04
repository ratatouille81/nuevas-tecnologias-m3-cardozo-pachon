// Ayudas de fecha y hora. Las citas se manejan en hora de Colombia, en franjas
// de 30 minutos, de lunes a sábado, de 7:00 a 17:30 (reglas de la API).
import dayjs from 'dayjs';
import 'dayjs/locale/es';

dayjs.locale('es');

export const FRANJAS = Array.from({ length: 22 }, (_, i) => {
  const minutos = 7 * 60 + i * 30;
  const hh = String(Math.floor(minutos / 60)).padStart(2, '0');
  const mm = String(minutos % 60).padStart(2, '0');
  return `${hh}:${mm}`;
});

// "2026-12-09" + "09:30" -> "2026-12-09T09:30" (el formato que espera la API).
export const unirFechaHora = (fecha, hora) => `${dayjs(fecha).format('YYYY-MM-DD')}T${hora}`;

export const esDomingo = (fecha) => dayjs(fecha).day() === 0;

export const formatoLargo = (fechaHora) => dayjs(fechaHora).format('dddd D [de] MMMM, h:mm a');

export const manana = () => dayjs().add(1, 'day').format('YYYY-MM-DD');
