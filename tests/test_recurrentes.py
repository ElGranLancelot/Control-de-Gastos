from datetime import date, timedelta

from app.extensions import db
from app.models import Categoria, Gasto, Recurrente
from tests.test_auth import iniciar_sesion, registrar


def test_recurrentes_crear_aplicar_y_eliminar(client):
    registrar(client)
    iniciar_sesion(client)

    cat_viv = db.session.scalar(db.select(Categoria).filter_by(nombre="Vivienda"))
    hoy = date.today()
    resp = client.post(
        "/recurrentes/nuevo",
        data={
            "tipo": "gasto",
            "id_categoria": str(cat_viv.id_categoria),
            "valor": "800000",
            "frecuencia": "semanal",
            "proxima_fecha": hoy.isoformat(),
            "descripcion": "Arriendo semanal",
        },
        follow_redirects=True,
    )
    html = resp.get_data(as_text=True)
    assert "Movimiento recurrente creado." in html
    assert "Pendiente por registrar" in html

    rec = db.session.scalar(db.select(Recurrente))
    aplicado = client.post(
        f"/recurrentes/{rec.id_recurrente}/aplicar", follow_redirects=True
    ).get_data(as_text=True)
    assert "registrado" in aplicado
    db.session.refresh(rec)
    assert rec.proxima_fecha == hoy + timedelta(days=7)

    gasto = db.session.scalar(db.select(Gasto))
    assert gasto is not None and gasto.descripcion == "Arriendo semanal"

    client.post(f"/recurrentes/{rec.id_recurrente}/eliminar")
    assert db.session.scalar(db.select(Recurrente)) is None


def test_recurrente_valida_tipo_categoria_y_aislamiento(client):
    registrar(client, correo="r1@correo.com")
    iniciar_sesion(client, correo="r1@correo.com")

    cat_sal = db.session.scalar(db.select(Categoria).filter_by(nombre="Salario"))
    invalido = client.post(
        "/recurrentes/nuevo",
        data={
            "tipo": "gasto",
            "id_categoria": str(cat_sal.id_categoria),
            "valor": "50000",
            "frecuencia": "mensual",
            "proxima_fecha": date.today().isoformat(),
            "descripcion": "Inválido",
        },
    )
    assert "no coincide con el tipo" in invalido.get_data(as_text=True)

    cat_viv = db.session.scalar(db.select(Categoria).filter_by(nombre="Vivienda"))
    client.post(
        "/recurrentes/nuevo",
        data={
            "tipo": "gasto",
            "id_categoria": str(cat_viv.id_categoria),
            "valor": "50000",
            "frecuencia": "mensual",
            "proxima_fecha": date.today().isoformat(),
            "descripcion": "Internet",
        },
    )
    rec = db.session.scalar(db.select(Recurrente))
    client.post("/logout")

    registrar(client, correo="r2@correo.com")
    iniciar_sesion(client, correo="r2@correo.com")
    assert client.post(f"/recurrentes/{rec.id_recurrente}/aplicar").status_code == 404
    assert client.post(f"/recurrentes/{rec.id_recurrente}/eliminar").status_code == 404
