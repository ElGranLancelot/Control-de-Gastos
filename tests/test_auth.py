from app.extensions import db
from app.models import Categoria, Usuario

DATOS = {
    "nombre": "Camilo",
    "apellido": "Garay",
    "correo": "Camilo@Correo.com",
    "contrasena": "Clave1234",
    "confirmar_contrasena": "Clave1234",
}


def registrar(client, **cambios):
    return client.post("/registro", data={**DATOS, **cambios})


def iniciar_sesion(client, correo="camilo@correo.com", contrasena="Clave1234", url="/login"):
    return client.post(url, data={"correo": correo, "contrasena": contrasena})


def test_registro_guarda_hash_y_crea_categorias(client):
    resp = registrar(client)
    assert resp.status_code == 302 and "/login" in resp.headers["Location"]

    usuario = db.session.scalar(db.select(Usuario))
    assert usuario.correo == "camilo@correo.com"  # normalizado a minúsculas
    assert usuario.contrasena != "Clave1234"       # nunca texto plano
    assert usuario.check_password("Clave1234")
    assert db.session.query(Categoria).filter_by(id_usuario=usuario.id_usuario).count() == 9


def test_registro_rechaza_correo_duplicado(client):
    registrar(client)
    resp = registrar(client)
    assert resp.status_code == 200
    assert "ya tiene una cuenta" in resp.get_data(as_text=True)
    assert db.session.query(Usuario).count() == 1


def test_registro_rechaza_contrasena_debil_o_distinta(client):
    assert "al menos una letra y un número" in registrar(
        client, contrasena="sololetras", confirmar_contrasena="sololetras"
    ).get_data(as_text=True)
    assert "no coinciden" in registrar(
        client, confirmar_contrasena="Otra12345"
    ).get_data(as_text=True)
    assert db.session.query(Usuario).count() == 0


def test_login_correcto_permite_ver_el_panel(client):
    registrar(client)
    resp = iniciar_sesion(client)
    assert resp.status_code == 302 and resp.headers["Location"] == "/"
    panel = client.get("/")
    assert panel.status_code == 200
    assert "Hola, Camilo" in panel.get_data(as_text=True)


def test_login_incorrecto_muestra_mensaje_generico(client):
    registrar(client)
    resp = iniciar_sesion(client, contrasena="Incorrecta1")
    assert resp.status_code == 200
    assert "no coinciden" in resp.get_data(as_text=True)
    assert client.get("/").status_code == 302  # sigue sin sesión


def test_panel_requiere_sesion(client):
    resp = client.get("/")
    assert resp.status_code == 302 and "/login" in resp.headers["Location"]


def test_logout_cierra_la_sesion(client):
    registrar(client)
    iniciar_sesion(client)
    resp = client.post("/logout")
    assert resp.status_code == 302 and "/login" in resp.headers["Location"]
    assert client.get("/").status_code == 302


def test_login_ignora_redireccion_a_sitio_externo(client):
    registrar(client)
    resp = iniciar_sesion(client, url="/login?next=https://sitio-malo.com")
    assert resp.headers["Location"] == "/"


def test_formularios_auth_renderizan_email_y_toggle_contrasena(client):
    login_html = client.get("/login").get_data(as_text=True)
    assert 'type="email"' in login_html
    assert 'data-toggle-clave="contrasena"' in login_html

    registro_html = client.get("/registro").get_data(as_text=True)
    assert 'type="email"' in registro_html
    assert 'data-toggle-clave="contrasena"' in registro_html
    assert 'data-toggle-clave="confirmar_contrasena"' in registro_html
    assert 'aria-describedby="contrasena-ayuda"' in registro_html
    assert 'id="contrasena-ayuda"' in registro_html


def test_login_valida_formato_de_correo(client):
    resp = client.post("/login", data={"correo": "correo-invalido", "contrasena": ""})
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    assert "Escribe un correo válido" in html
    assert "Escribe tu contraseña." in html
