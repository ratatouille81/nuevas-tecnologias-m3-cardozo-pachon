"""Pruebas del CRUD de citas: permisos por dueño y rol, y reglas de horario."""

from datetime import datetime, timedelta

import pytest


def agendar(cliente, encabezado, medico, horario, motivo="Control general"):
    return cliente.post(
        "/citas",
        json={"medico_id": medico, "fecha_hora": horario, "motivo": motivo},
        headers=encabezado,
    )


def test_agendar_cita_responde_201(cliente, paciente, medico, horario):
    respuesta = agendar(cliente, paciente, medico, horario)
    assert respuesta.status_code == 201
    cuerpo = respuesta.json()
    assert cuerpo["estado"] == "programada"
    assert cuerpo["medico"]["nombre"] == "Andrés Rojas"


def test_agendar_sin_token_responde_401(cliente, medico, horario):
    respuesta = cliente.post(
        "/citas", json={"medico_id": medico, "fecha_hora": horario, "motivo": "Control general"}
    )
    assert respuesta.status_code == 401


def test_agendar_horario_ocupado_responde_409(cliente, paciente, otro_paciente, medico, horario):
    agendar(cliente, paciente, medico, horario)
    assert agendar(cliente, otro_paciente, medico, horario).status_code == 409


def test_paciente_no_puede_tener_dos_citas_a_la_misma_hora(
    cliente, admin, paciente, medico, horario
):
    otro = cliente.post(
        "/medicos",
        json={"nombre": "Camila Torres", "especialidad": "Pediatría", "correo": "c@example.com"},
        headers=admin,
    ).json()["id"]
    agendar(cliente, paciente, medico, horario)
    assert agendar(cliente, paciente, otro, horario).status_code == 409


def test_agendar_con_medico_inexistente_responde_400(cliente, paciente, horario):
    assert agendar(cliente, paciente, 999, horario).status_code == 400


def test_agendar_con_medico_inactivo_responde_400(cliente, admin, paciente, medico, horario):
    cliente.patch(f"/medicos/{medico}", json={"activo": False}, headers=admin)
    assert agendar(cliente, paciente, medico, horario).status_code == 400


@pytest.mark.parametrize(
    "fecha, mensaje",
    [
        ("2020-01-06T09:00", "futura"),
        ("FECHA+09:15", "30 minutos"),
        ("FECHA+06:30", "horario de atención"),
        ("FECHA+18:00", "horario de atención"),
        ("no-es-fecha", "AAAA-MM-DD"),
    ],
)
def test_agendar_con_horario_invalido_responde_422(cliente, paciente, medico, horario, fecha, mensaje):
    dia = horario[:10]
    fecha = fecha.replace("FECHA+", f"{dia}T")
    respuesta = agendar(cliente, paciente, medico, fecha)
    assert respuesta.status_code == 422
    assert mensaje in respuesta.json()["error"]["detalles"][0]["mensaje"]


def test_agendar_un_domingo_responde_422(cliente, paciente, medico, horario):
    fecha = datetime.fromisoformat(horario)
    while fecha.weekday() != 6:
        fecha += timedelta(days=1)
    respuesta = agendar(cliente, paciente, medico, fecha.isoformat())
    assert respuesta.status_code == 422


def test_paciente_solo_lista_sus_citas(cliente, paciente, otro_paciente, admin, medico, horario):
    agendar(cliente, paciente, medico, horario)
    assert cliente.get("/citas", headers=otro_paciente).json() == []
    assert len(cliente.get("/citas", headers=paciente).json()) == 1
    assert len(cliente.get("/citas", headers=admin).json()) == 1


def test_consultar_cita_propia(cliente, paciente, medico, horario):
    cita = agendar(cliente, paciente, medico, horario).json()
    respuesta = cliente.get(f"/citas/{cita['id']}", headers=paciente)
    assert respuesta.status_code == 200
    assert respuesta.json()["motivo"] == "Control general"


def test_consultar_cita_ajena_responde_403(cliente, paciente, otro_paciente, medico, horario):
    cita = agendar(cliente, paciente, medico, horario).json()
    assert cliente.get(f"/citas/{cita['id']}", headers=otro_paciente).status_code == 403


def test_consultar_cita_inexistente_responde_404(cliente, paciente):
    assert cliente.get("/citas/999", headers=paciente).status_code == 404


def test_reprogramar_cita(cliente, paciente, medico, horario):
    cita = agendar(cliente, paciente, medico, horario).json()
    nueva = horario.replace("09:30", "10:00")
    respuesta = cliente.patch(f"/citas/{cita['id']}", json={"fecha_hora": nueva}, headers=paciente)
    assert respuesta.status_code == 200
    assert respuesta.json()["fecha_hora"].startswith(nueva[:16])


def test_cancelar_libera_el_horario(cliente, paciente, otro_paciente, medico, horario):
    cita = agendar(cliente, paciente, medico, horario).json()
    cancelada = cliente.patch(
        f"/citas/{cita['id']}", json={"estado": "cancelada"}, headers=paciente
    )
    assert cancelada.json()["estado"] == "cancelada"
    assert agendar(cliente, otro_paciente, medico, horario).status_code == 201


def test_cita_cancelada_no_se_modifica(cliente, paciente, medico, horario):
    cita = agendar(cliente, paciente, medico, horario).json()
    cliente.patch(f"/citas/{cita['id']}", json={"estado": "cancelada"}, headers=paciente)
    respuesta = cliente.patch(
        f"/citas/{cita['id']}", json={"motivo": "Otro motivo"}, headers=paciente
    )
    assert respuesta.status_code == 409


def test_paciente_no_marca_atendida_pero_admin_si(cliente, paciente, admin, medico, horario):
    cita = agendar(cliente, paciente, medico, horario).json()
    ruta = f"/citas/{cita['id']}"
    assert cliente.patch(ruta, json={"estado": "atendida"}, headers=paciente).status_code == 403
    assert cliente.patch(ruta, json={"estado": "atendida"}, headers=admin).status_code == 200


def test_modificar_con_estado_invalido_responde_422(cliente, paciente, medico, horario):
    cita = agendar(cliente, paciente, medico, horario).json()
    respuesta = cliente.patch(
        f"/citas/{cita['id']}", json={"estado": "perdida"}, headers=paciente
    )
    assert respuesta.status_code == 422


def test_eliminar_cita_propia_responde_204(cliente, paciente, medico, horario):
    cita = agendar(cliente, paciente, medico, horario).json()
    assert cliente.delete(f"/citas/{cita['id']}", headers=paciente).status_code == 204
    assert cliente.get(f"/citas/{cita['id']}", headers=paciente).status_code == 404


def test_eliminar_cita_ajena_responde_403(cliente, paciente, otro_paciente, medico, horario):
    cita = agendar(cliente, paciente, medico, horario).json()
    assert cliente.delete(f"/citas/{cita['id']}", headers=otro_paciente).status_code == 403


def test_json_mal_formado_responde_422(cliente, paciente):
    respuesta = cliente.post(
        "/citas",
        content="{esto no es json",
        headers={**paciente, "Content-Type": "application/json"},
    )
    assert respuesta.status_code == 422
    assert respuesta.json()["error"]["detalles"][0]["campo"] == "cuerpo"
