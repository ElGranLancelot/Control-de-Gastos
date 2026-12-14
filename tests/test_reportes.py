from datetime import date

from app.extensions import db
from app.models import Categoria, Gasto, Ingreso, Reporte
from tests.test_auth import iniciar_sesion, registrar


def test_reportes_vista_previa_exportacion_csv_y_seguridad_formulas(client):
    registrar(client)
    iniciar_sesion(client)

    cat_sal = db.session.scalar(db.select(Categoria).filter_by(nombre="Salario"))
    cat_alim = db.session.scalar(
        db.select(Categoria).filter_by(nombre="Alimentación")
    )
    hoy = date.today()
    db.session.add_all(
        [
            Ingreso(
                id_usuario=cat_sal.id_usuario,
                id_categoria=cat_sal.id_categoria,
                valor=1000000,
                fecha=hoy,
                descripcion="Salario mensual",
            ),
            Gasto(
                id_usuario=cat_alim.id_usuario,
                id_categoria=cat_alim.id_categoria,
                valor=250000,
                fecha=hoy,
                descripcion="=SUM(A1:A2)",
            ),
        ]
    )
    db.session.commit()

    # Vista previa por categoría
    html_cat = client.get("/reportes/?tipo=categoria").get_data(as_text=True)
    assert "Detalle · Por categoría" in html_cat
    assert "$ 1.000.000" in html_cat
    assert "$ 250.000" in html_cat
    assert "100,0%" in html_cat

    # Exportación CSV por período registra en tabla Reporte y neutraliza fórmula
    csv_resp = client.post(
        "/reportes/exportar",
        data={"tipo": "periodo", "desde": hoy.isoformat(), "hasta": hoy.isoformat()},
    )
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["Content-Type"]
    assert "attachment;" in csv_resp.headers["Content-Disposition"]
    csv_texto = csv_resp.get_data(as_text=True)
    assert "'=SUM(A1:A2)" in csv_texto
    assert "Salario mensual" in csv_texto

    rep = db.session.scalar(db.select(Reporte))
    assert rep is not None and rep.tipo == "periodo"
    assert "Por período" in client.get("/reportes/").get_data(as_text=True)
