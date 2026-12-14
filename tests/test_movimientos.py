from app.extensions import db
from app.models import Categoria, Gasto, Ingreso
from tests.test_auth import iniciar_sesion, registrar


def test_crud_movimientos_filtros_y_resumen(client):
    registrar(client)
    iniciar_sesion(client)

    cat_salario = db.session.scalar(db.select(Categoria).filter_by(nombre="Salario"))
    cat_comida = db.session.scalar(
        db.select(Categoria).filter_by(nombre="Alimentación")
    )

    # Registrar ingreso y gasto
    resp_ing = client.post(
        "/movimientos/nuevo/ingreso",
        data={
            "valor": "2500000.00",
            "fecha": "2026-12-01",
            "id_categoria": str(cat_salario.id_categoria),
            "descripcion": "Nómina <b>QA</b>",
        },
        follow_redirects=True,
    )
    assert "Ingreso registrado." in resp_ing.get_data(as_text=True)

    resp_gasto = client.post(
        "/movimientos/nuevo/gasto",
        data={
            "valor": "45500.75",
            "fecha": "2026-12-05",
            "id_categoria": str(cat_comida.id_categoria),
            "descripcion": "Mercado",
        },
        follow_redirects=True,
    )
    html_list = resp_gasto.get_data(as_text=True)
    assert "Gasto registrado." in html_list
    assert "$ 2.500.000" in html_list
    assert "$ 45.500,75" in html_list
    assert "$ 2.454.499,25" in html_list
    # Escape HTML seguro
    assert "Nómina &lt;b&gt;QA&lt;/b&gt;" in html_list

    # Validación de límite máximo (diferenciada de <= 0)
    exceso = client.post(
        "/movimientos/nuevo/ingreso",
        data={
            "valor": "100000000000",
            "fecha": "2026-12-05",
            "id_categoria": "0",
        },
    )
    assert "supera el límite máximo" in exceso.get_data(as_text=True)

    # Filtros (incluyendo fechas invertidas)
    filtrado = client.get(
        "/movimientos/?tipo=gasto&desde=2026-12-10&hasta=2026-12-01"
    ).get_data(as_text=True)
    assert "Mercado" in filtrado
    assert "Nómina" not in filtrado

    # Editar y eliminar gasto
    gasto = db.session.scalar(db.select(Gasto))
    edit = client.post(
        f"/movimientos/gasto/{gasto.id_gasto}/editar",
        data={
            "valor": "50000.00",
            "fecha": "2026-12-05",
            "id_categoria": str(cat_comida.id_categoria),
            "descripcion": "Mercado ajustado",
        },
        follow_redirects=True,
    )
    assert "Gasto actualizado." in edit.get_data(as_text=True)
    assert "$ 2.450.000" in edit.get_data(as_text=True)

    delete = client.post(
        f"/movimientos/gasto/{gasto.id_gasto}/eliminar", follow_redirects=True
    )
    assert "Gasto eliminado." in delete.get_data(as_text=True)
    assert db.session.scalar(db.select(Gasto)) is None
    assert db.session.scalar(db.select(Ingreso)) is not None


def test_gasto_requiere_categoria_y_tipo_invalido_da_404(client):
    registrar(client)
    iniciar_sesion(client)

    resp = client.post(
        "/movimientos/nuevo/gasto",
        data={"valor": "10000", "fecha": "2026-12-05", "id_categoria": "0"},
    )
    assert resp.status_code == 200
    assert "Elige una categoría." in resp.get_data(as_text=True)
    assert client.get("/movimientos/nuevo/otro").status_code == 404


def test_selectores_movimientos_filtran_categorias_por_tipo(client):
    registrar(client)
    iniciar_sesion(client)

    html_ingreso = client.get("/movimientos/nuevo/ingreso").get_data(as_text=True)
    assert "Salario" in html_ingreso
    assert "Alimentación" not in html_ingreso

    html_gasto = client.get("/movimientos/nuevo/gasto").get_data(as_text=True)
    assert "Alimentación" in html_gasto
    assert "Salario" not in html_gasto
