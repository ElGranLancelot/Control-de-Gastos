"""Servicios de generación, historial y exportación CSV de reportes."""
import csv
from datetime import date
from decimal import Decimal
import io

from app.constants import ETIQUETAS_TIPO_REPORTE, TIPOS_REPORTE
from app.extensions import db
from app.models.reporte import Reporte
from app.services.movimientos_service import listar_movimientos_filtrados

_PREFIJOS_FORMULA_CSV = ("=", "+", "-", "@", "\t", "\r")


def _celda_segura_csv(valor: str) -> str:
    """Neutraliza inyección de fórmulas en hojas de cálculo."""
    texto = str(valor or "")
    if texto.startswith(_PREFIJOS_FORMULA_CSV):
        return f"'{texto}"
    return texto


def normalizar_rango_reporte(
    desde: date | None, hasta: date | None
) -> tuple[date, date]:
    """Devuelve rango válido [desde, hasta] por defecto del mes actual."""
    hoy = date.today()
    inicio = desde or hoy.replace(day=1)
    fin = hasta or hoy
    if inicio > fin:
        return fin, inicio
    return inicio, fin


def generar_datos_reporte(
    id_usuario: int,
    tipo: str = "periodo",
    desde: date | None = None,
    hasta: date | None = None,
) -> dict:
    """Genera los datos de vista previa del reporte por período o por categoría."""
    tipo_final = tipo if tipo in TIPOS_REPORTE else "periodo"
    inicio, fin = normalizar_rango_reporte(desde, hasta)

    resultado = listar_movimientos_filtrados(
        id_usuario=id_usuario, desde=inicio, hasta=fin
    )
    movimientos = resultado["movimientos"]
    total_ingresos = resultado["total_ingresos_filtrado"]
    total_gastos = resultado["total_gastos_filtrado"]

    resumen_categorias = []
    if tipo_final == "categoria":
        acumulado: dict[tuple[str, str], Decimal] = {}
        for mov in movimientos:
            clave = (mov["categoria"], mov["tipo"])
            acumulado[clave] = acumulado.get(clave, Decimal("0")) + mov["valor"]

        for (cat_nombre, mov_tipo), total in sorted(
            acumulado.items(), key=lambda par: par[1], reverse=True
        ):
            base = total_ingresos if mov_tipo == "ingreso" else total_gastos
            pct = (total / base) * Decimal("100") if base > 0 else Decimal("0")
            resumen_categorias.append(
                {
                    "categoria": cat_nombre,
                    "tipo": mov_tipo,
                    "total": total,
                    "porcentaje": pct,
                }
            )

    return {
        "tipo": tipo_final,
        "tipo_etiqueta": ETIQUETAS_TIPO_REPORTE.get(tipo_final, tipo_final),
        "desde": inicio,
        "hasta": fin,
        "total_ingresos": total_ingresos,
        "total_gastos": total_gastos,
        "saldo_periodo": total_ingresos - total_gastos,
        "movimientos": movimientos,
        "resumen_categorias": resumen_categorias,
    }


def registrar_y_exportar_csv(
    id_usuario: int,
    tipo: str = "periodo",
    desde: date | None = None,
    hasta: date | None = None,
) -> tuple[str, str]:
    """Registra la generación en la tabla REPORTE y retorna (csv_texto, nombre_archivo)."""
    datos = generar_datos_reporte(id_usuario, tipo=tipo, desde=desde, hasta=hasta)

    registro = Reporte(id_usuario=id_usuario, tipo=datos["tipo"])
    db.session.add(registro)
    db.session.commit()

    buffer = io.StringIO()
    buffer.write("\ufeff")  # BOM UTF-8 para compatibilidad directa con Excel
    writer = csv.writer(buffer, delimiter=";")

    if datos["tipo"] == "categoria":
        writer.writerow(["Categoría", "Tipo", "Total (COP)", "Participación (%)"])
        for item in datos["resumen_categorias"]:
            writer.writerow(
                [
                    _celda_segura_csv(item["categoria"]),
                    "Ingreso" if item["tipo"] == "ingreso" else "Gasto",
                    f"{item['total']:.2f}",
                    f"{item['porcentaje']:.1f}".replace(".", ","),
                ]
            )
    else:
        writer.writerow(["Fecha", "Tipo", "Categoría", "Descripción", "Valor (COP)"])
        for mov in datos["movimientos"]:
            writer.writerow(
                [
                    mov["fecha"].isoformat(),
                    "Ingreso" if mov["tipo"] == "ingreso" else "Gasto",
                    _celda_segura_csv(mov["categoria"]),
                    _celda_segura_csv(mov["descripcion"]),
                    f"{mov['valor']:.2f}",
                ]
            )

    nombre_archivo = (
        f"reporte_{datos['tipo']}_{datos['desde'].isoformat()}_{datos['hasta'].isoformat()}.csv"
    )
    return buffer.getvalue(), nombre_archivo


def listar_historial_reportes(id_usuario: int, limite: int = 10) -> list[dict]:
    """Lista los últimos reportes exportados por el usuario."""
    filas = list(
        db.session.scalars(
            db.select(Reporte)
            .filter_by(id_usuario=id_usuario)
            .order_by(Reporte.fecha.desc(), Reporte.id_reporte.desc())
            .limit(limite)
        )
    )
    return [
        {
            "reporte": r,
            "etiqueta": ETIQUETAS_TIPO_REPORTE.get(r.tipo, r.tipo),
        }
        for r in filas
    ]
