"""El navegador solo deja que el frontend lea las respuestas si la API
devuelve el encabezado Access-Control-Allow-Origin para su origen."""


def test_cors_permite_el_origen_del_frontend(cliente):
    respuesta = cliente.options(
        "/medicos",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert respuesta.status_code == 200
    assert respuesta.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_cors_no_autoriza_un_origen_desconocido(cliente):
    respuesta = cliente.get("/medicos", headers={"Origin": "https://sitio-ajeno.example"})
    assert "access-control-allow-origin" not in respuesta.headers
