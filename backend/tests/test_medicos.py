"""Pruebas del CRUD de médicos y de sus permisos."""

NUEVO = {"nombre": "Camila Torres", "especialidad": "Pediatría", "correo": "camila@example.com"}


def test_listar_medicos_es_publico(cliente, medico):
    respuesta = cliente.get("/medicos")
    assert respuesta.status_code == 200
    assert [m["id"] for m in respuesta.json()] == [medico]


def test_listar_filtra_por_especialidad(cliente, medico, admin):
    cliente.post("/medicos", json=NUEVO, headers=admin)
    respuesta = cliente.get("/medicos", params={"especialidad": "pediatría"})
    assert [m["nombre"] for m in respuesta.json()] == ["Camila Torres"]


def test_consultar_medico_existente(cliente, medico):
    respuesta = cliente.get(f"/medicos/{medico}")
    assert respuesta.status_code == 200
    assert respuesta.json()["especialidad"] == "Medicina general"


def test_consultar_medico_inexistente_responde_404(cliente):
    respuesta = cliente.get("/medicos/999")
    assert respuesta.status_code == 404
    assert respuesta.json()["error"]["codigo"] == 404


def test_crear_medico_como_admin_responde_201(cliente, admin):
    respuesta = cliente.post("/medicos", json=NUEVO, headers=admin)
    assert respuesta.status_code == 201
    assert respuesta.json()["activo"] is True


def test_crear_medico_sin_token_responde_401(cliente):
    assert cliente.post("/medicos", json=NUEVO).status_code == 401


def test_crear_medico_como_paciente_responde_403(cliente, paciente):
    assert cliente.post("/medicos", json=NUEVO, headers=paciente).status_code == 403


def test_crear_medico_correo_repetido_responde_409(cliente, admin):
    cliente.post("/medicos", json=NUEVO, headers=admin)
    repetido = {**NUEVO, "correo": "CAMILA@example.com"}
    assert cliente.post("/medicos", json=repetido, headers=admin).status_code == 409


def test_crear_medico_datos_invalidos_responde_422(cliente, admin):
    respuesta = cliente.post(
        "/medicos", json={"nombre": "A", "especialidad": "", "correo": "x"}, headers=admin
    )
    assert respuesta.status_code == 422
    assert len(respuesta.json()["error"]["detalles"]) == 3


def test_modificar_medico_parcialmente(cliente, admin, medico):
    respuesta = cliente.patch(f"/medicos/{medico}", json={"activo": False}, headers=admin)
    assert respuesta.status_code == 200
    assert respuesta.json()["activo"] is False
    assert respuesta.json()["nombre"] == "Andrés Rojas"


def test_modificar_medico_sin_campos_responde_400(cliente, admin, medico):
    assert cliente.patch(f"/medicos/{medico}", json={}, headers=admin).status_code == 400


def test_modificar_medico_inexistente_responde_404(cliente, admin):
    assert cliente.patch("/medicos/999", json={"activo": False}, headers=admin).status_code == 404


def test_eliminar_medico_sin_citas_responde_204(cliente, admin, medico):
    assert cliente.delete(f"/medicos/{medico}", headers=admin).status_code == 204
    assert cliente.get(f"/medicos/{medico}").status_code == 404


def test_eliminar_medico_con_citas_responde_409(cliente, admin, paciente, medico, horario):
    cliente.post(
        "/citas",
        json={"medico_id": medico, "fecha_hora": horario, "motivo": "Control general"},
        headers=paciente,
    )
    assert cliente.delete(f"/medicos/{medico}", headers=admin).status_code == 409


def test_eliminar_medico_como_paciente_responde_403(cliente, paciente, medico):
    assert cliente.delete(f"/medicos/{medico}", headers=paciente).status_code == 403
