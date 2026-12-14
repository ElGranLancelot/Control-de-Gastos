from app.extensions import db
from app.models import Categoria, Gasto
from tests.test_auth import iniciar_sesion, registrar


def test_crud_categorias_y_proteccion_con_gastos(client):
    registrar(client)
    iniciar_sesion(client)

    # Crear categoría nueva de tipo ingreso
    resp = client.post(
        "/categorias/nueva",
        data={
            "nombre": "Mascotas",
            "tipo": "gasto",
            "descripcion": "Veterinario y comida",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert "Categoría creada." in resp.get_data(as_text=True)

    # Rechazar duplicado (sin distinguir mayúsculas)
    dup = client.post(
        "/categorias/nueva",
        data={"nombre": "mascotas", "tipo": "gasto", "descripcion": ""},
    )
    assert dup.status_code == 200
    assert "Ya tienes una categoría con ese nombre." in dup.get_data(as_text=True)

    cat = db.session.scalar(db.select(Categoria).filter_by(nombre="Mascotas"))
    assert cat is not None
    assert cat.tipo == "gasto"

    # Editar categoría a tipo ambos
    edit = client.post(
        f"/categorias/{cat.id_categoria}/editar",
        data={
            "nombre": "Mascotas y Hogar",
            "tipo": "ambos",
            "descripcion": "Actualizada",
        },
        follow_redirects=True,
    )
    assert "Categoría actualizada." in edit.get_data(as_text=True)

    # Eliminar categoría sin gastos funciona
    delete_ok = client.post(
        f"/categorias/{cat.id_categoria}/eliminar", follow_redirects=True
    )
    assert "Categoría eliminada." in delete_ok.get_data(as_text=True)

    # Categoría con gasto queda protegida contra borrado
    cat_alim = db.session.scalar(
        db.select(Categoria).filter_by(nombre="Alimentación")
    )
    db.session.add(
        Gasto(
            id_usuario=cat_alim.id_usuario,
            id_categoria=cat_alim.id_categoria,
            valor=25000,
            descripcion="Mercado",
        )
    )
    db.session.commit()

    delete_blocked = client.post(
        f"/categorias/{cat_alim.id_categoria}/eliminar", follow_redirects=True
    )
    assert "tiene gastos registrados" in delete_blocked.get_data(as_text=True)
    assert db.session.get(Categoria, cat_alim.id_categoria) is not None


def test_aislamiento_categorias_entre_usuarios(client):
    registrar(client, correo="u1@correo.com")
    iniciar_sesion(client, correo="u1@correo.com")
    cat_u1 = db.session.scalar(db.select(Categoria))
    client.post("/logout")

    registrar(client, correo="u2@correo.com")
    iniciar_sesion(client, correo="u2@correo.com")

    assert client.get(f"/categorias/{cat_u1.id_categoria}/editar").status_code == 404
    assert client.post(f"/categorias/{cat_u1.id_categoria}/eliminar").status_code == 404
