from datetime import date
from decimal import Decimal

import pytest
from wtforms import DecimalField, Form

from app.constants import MAX_VALOR_MONETARIO
from app.extensions import db
from app.forms.validators import validar_rango_monetario
from app.models import Categoria, Gasto, Ingreso
from app.services.auth_service import (
    CorreoDuplicadoError,
    autenticar_usuario,
    registrar_usuario,
)
from app.services.categorias_service import categoria_tiene_gastos
from app.utils.formato import formatear_moneda, formatear_porcentaje
from app.utils.seguridad import destino_seguro


class _MontoForm(Form):
    valor = DecimalField(validators=[validar_rango_monetario()])


def test_destino_seguro_filtra_rutas_externas():
    assert destino_seguro("/movimientos/") == "/movimientos/"
    assert destino_seguro("/login?next=/") == "/login?next=/"
    assert destino_seguro(None) is None
    assert destino_seguro("https://evil.com") is None
    assert destino_seguro("//evil.com") is None
    assert destino_seguro("\\evil") is None


def test_formato_moneda_y_porcentaje(app):
    assert formatear_moneda(2500000) == "$ 2.500.000"
    assert formatear_moneda(Decimal("45500.75")) == "$ 45.500,75"
    assert formatear_moneda(-50000) == "- $ 50.000"
    assert formatear_porcentaje(70.6) == "70,6%"
    assert formatear_porcentaje(100) == "100,0%"

    assert app.jinja_env.filters["moneda"](120000) == "$ 120.000"
    assert app.jinja_env.filters["porcentaje"](29.4) == "29,4%"


def test_validar_rango_monetario_diferencia_minimo_y_maximo():
    form_cero = _MontoForm(data={"valor": Decimal("0")})
    assert not form_cero.validate()
    assert "mayor a cero" in form_cero.valor.errors[0]

    form_exceso = _MontoForm(data={"valor": MAX_VALOR_MONETARIO + Decimal("1")})
    assert not form_exceso.validate()
    assert "límite máximo" in form_exceso.valor.errors[0]

    form_ok = _MontoForm(data={"valor": Decimal("150000.50")})
    assert form_ok.validate()


def test_servicios_auth_categorias_y_mixin_movimientos(app):
    usuario = registrar_usuario("Ana", "Pérez", "ana@correo.com", "Clave1234")
    assert autenticar_usuario("ana@correo.com", "Clave1234") == usuario
    assert autenticar_usuario("ana@correo.com", "Incorrecta") is None

    with pytest.raises(CorreoDuplicadoError):
        registrar_usuario("Ana", "Pérez", "ana@correo.com", "Clave1234")

    cat = db.session.scalar(
        db.select(Categoria).filter_by(id_usuario=usuario.id_usuario, nombre="Alimentación")
    )
    assert not categoria_tiene_gastos(cat.id_categoria)

    gasto = Gasto(
        id_usuario=usuario.id_usuario,
        id_categoria=cat.id_categoria,
        valor=Decimal("25000.00"),
        fecha=date.today(),
        descripcion="Almuerzo",
    )
    ingreso = Ingreso(
        id_usuario=usuario.id_usuario,
        valor=Decimal("100000.00"),
        fecha=date.today(),
        descripcion="Pago",
    )
    db.session.add_all([gasto, ingreso])
    db.session.commit()

    assert categoria_tiene_gastos(cat.id_categoria)
    assert cat.tiene_gastos
