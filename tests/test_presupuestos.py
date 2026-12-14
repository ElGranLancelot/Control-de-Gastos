from datetime import date

from app.extensions import db
from app.models import Categoria, Gasto, Presupuesto
from tests.test_auth import iniciar_sesion, registrar


def test_presupuestos_alerta_exceso_y_panel(client):
    registrar(client)
    iniciar_sesion(client)

    cat_alim = db.session.scalar(
        db.select(Categoria).filter_by(nombre="Alimentación")
    )
    resp = client.post(
        "/presupuestos/",
        data={"id_categoria": str(cat_alim.id_categoria), "limite_mensual": "100000"},
        follow_redirects=True,
    )
    assert "Presupuesto mensual guardado." in resp.get_data(as_text=True)

    # Gasto de 85.000 -> alerta >= 80%
    db.session.add(
        Gasto(
            id_usuario=cat_alim.id_usuario,
            id_categoria=cat_alim.id_categoria,
            valor=85000,
            fecha=date.today(),
        )
    )
    db.session.commit()

    html_pres = client.get("/presupuestos/").get_data(as_text=True)
    assert "Cerca del límite (85,0%)" in html_pres
    assert "Presupuesto de Alimentación:" in client.get("/").get_data(as_text=True)

    # Actualizar tope a 50.000 -> excedido por 35.000
    client.post(
        "/presupuestos/",
        data={"id_categoria": str(cat_alim.id_categoria), "limite_mensual": "50000"},
    )
    html_exc = client.get("/presupuestos/").get_data(as_text=True)
    assert "Excedido por $ 35.000" in html_exc

    presupuesto = db.session.scalar(db.select(Presupuesto))
    client.post(f"/presupuestos/{presupuesto.id_presupuesto}/eliminar")
    assert db.session.scalar(db.select(Presupuesto)) is None


def test_aislamiento_presupuestos_entre_usuarios(client):
    registrar(client, correo="p1@correo.com")
    iniciar_sesion(client, correo="p1@correo.com")
    cat = db.session.scalar(db.select(Categoria).filter_by(nombre="Alimentación"))
    client.post(
        "/presupuestos/",
        data={"id_categoria": str(cat.id_categoria), "limite_mensual": "100000"},
    )
    pres = db.session.scalar(db.select(Presupuesto))
    client.post("/logout")

    registrar(client, correo="p2@correo.com")
    iniciar_sesion(client, correo="p2@correo.com")
    assert client.post(f"/presupuestos/{pres.id_presupuesto}/eliminar").status_code == 404
