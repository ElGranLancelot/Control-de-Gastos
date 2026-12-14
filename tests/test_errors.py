from tests.test_auth import iniciar_sesion, registrar


def test_ruta_inexistente_devuelve_404_estilizado(client):
    resp = client.get("/ruta-inexistente")
    assert resp.status_code == 404
    html = resp.get_data(as_text=True)
    assert "Página no encontrada" in html
    assert "Ir a iniciar sesión" in html


def test_ruta_api_inexistente_devuelve_404_json(client):
    resp = client.get("/api/no-existe")
    assert resp.status_code == 404
    assert resp.get_json() == {"codigo": 404, "error": "Página no encontrada"}


def test_404_autenticado_enlaza_al_panel(client):
    registrar(client)
    iniciar_sesion(client)
    resp = client.get("/ruta-inexistente")
    assert resp.status_code == 404
    assert "Volver al panel" in resp.get_data(as_text=True)
