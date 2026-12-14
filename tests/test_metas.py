from datetime import date, timedelta

from app.extensions import db
from app.models import Aporte, Categoria, Gasto, Meta
from tests.test_auth import iniciar_sesion, registrar


def test_validaciones_meta_sin_duplicados_y_tope_maximo(client):
    registrar(client)
    iniciar_sesion(client)

    # Cuota > valor objetivo debe aparecer una sola vez
    resp = client.post(
        "/metas/nueva",
        data={
            "nombre": "Meta QA",
            "valor_objetivo": "100000",
            "frecuencia": "mensual",
            "valor_cuota": "200000",
            "fecha_inicio": date.today().isoformat(),
        },
    )
    html = resp.get_data(as_text=True)
    assert html.count("La cuota no puede ser mayor que el valor de la meta.") == 1

    # Valor por encima del máximo permitido
    resp_max = client.post(
        "/metas/nueva",
        data={
            "nombre": "Meta Exceso",
            "valor_objetivo": "100000000000",
            "frecuencia": "mensual",
            "valor_cuota": "50000",
            "fecha_inicio": date.today().isoformat(),
        },
    )
    assert "supera el límite máximo" in resp_max.get_data(as_text=True)


def test_flujo_meta_aportes_completada_recordatorios_y_panel(client):
    registrar(client)
    iniciar_sesion(client)

    hace_dos_semanas = (date.today() - timedelta(days=14)).isoformat()
    resp = client.post(
        "/metas/nueva",
        data={
            "nombre": "Meta Atrasada QA",
            "valor_objetivo": "200000",
            "frecuencia": "semanal",
            "valor_cuota": "50000",
            "fecha_inicio": hace_dos_semanas,
        },
        follow_redirects=True,
    )
    assert "Meta de ahorro creada." in resp.get_data(as_text=True)
    meta = db.session.scalar(db.select(Meta))

    # Aporte parcial -> sigue atrasada (3 cuotas = 150.000 esperadas vs 50.000)
    client.post(
        f"/metas/{meta.id_meta}",
        data={"valor": "50000", "fecha": date.today().isoformat(), "descripcion": "Cuota 1"},
    )
    api = client.get("/api/recordatorios")
    assert api.status_code == 200
    datos_api = api.get_json()
    assert datos_api["total_atrasadas"] == 1
    assert datos_api["recordatorios"][0]["monto_atrasado"] == 100000.0

    # Aporte que completa o supera 100% -> marca Completada y oculta el formulario
    detalle = client.post(
        f"/metas/{meta.id_meta}",
        data={"valor": "180000", "fecha": date.today().isoformat(), "descripcion": "Cierre"},
        follow_redirects=True,
    ).get_data(as_text=True)
    assert "Completada (100,0%)" in detalle
    assert "Registrar aporte" not in detalle
    assert client.get("/api/recordatorios").get_json()["total_atrasadas"] == 0

    # Eliminar el último aporte revierte estado
    ultimo_aporte = db.session.scalar(
        db.select(Aporte).order_by(Aporte.id_aporte.desc())
    )
    revertido = client.post(
        f"/metas/{meta.id_meta}/aportes/{ultimo_aporte.id_aporte}/eliminar",
        follow_redirects=True,
    ).get_data(as_text=True)
    assert "Aporte eliminado." in revertido
    assert "Registrar aporte" in revertido

    # Panel muestra porcentajes con coma decimal
    cat = db.session.scalar(db.select(Categoria).filter_by(nombre="Alimentación"))
    db.session.add(
        Gasto(
            id_usuario=meta.id_usuario,
            id_categoria=cat.id_categoria,
            valor=70600,
            fecha=date.today(),
        )
    )
    cat2 = db.session.scalar(db.select(Categoria).filter_by(nombre="Transporte"))
    db.session.add(
        Gasto(
            id_usuario=meta.id_usuario,
            id_categoria=cat2.id_categoria,
            valor=29400,
            fecha=date.today(),
        )
    )
    db.session.commit()

    panel_html = client.get("/").get_data(as_text=True)
    assert "70,6%" in panel_html
    assert "29,4%" in panel_html
    assert "$ 70.600" in panel_html


def test_aporte_con_descuento_de_saldo_y_reversion(client):
    registrar(client)
    iniciar_sesion(client)

    # Ingreso base de 500.000
    cat_sal = db.session.scalar(db.select(Categoria).filter_by(nombre="Salario"))
    client.post(
        "/movimientos/nuevo/ingreso",
        data={
            "valor": "500000",
            "fecha": date.today().isoformat(),
            "id_categoria": str(cat_sal.id_categoria),
        },
    )

    client.post(
        "/metas/nueva",
        data={
            "nombre": "Fondo Viaje",
            "valor_objetivo": "400000",
            "frecuencia": "mensual",
            "valor_cuota": "100000",
            "fecha_inicio": date.today().isoformat(),
        },
    )
    meta = db.session.scalar(db.select(Meta))

    # Aporte descontando del saldo disponible
    client.post(
        f"/metas/{meta.id_meta}",
        data={
            "valor": "100000",
            "fecha": date.today().isoformat(),
            "descripcion": "Primera cuota",
            "descontar_saldo": "y",
        },
    )
    aporte = db.session.scalar(db.select(Aporte))
    assert aporte.id_gasto is not None
    assert "$ 400.000" in client.get("/").get_data(as_text=True)

    # Al eliminar el aporte se elimina el gasto asociado y vuelve el saldo a 500.000
    client.post(f"/metas/{meta.id_meta}/aportes/{aporte.id_aporte}/eliminar")
    assert db.session.scalar(db.select(Gasto)) is None
    assert "$ 500.000" in client.get("/").get_data(as_text=True)
