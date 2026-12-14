"""Constantes de negocio compartidas entre modelos, formularios y vistas."""
from decimal import Decimal

MIN_LONGITUD_CONTRASENA = 8
MAX_LONGITUD_CONTRASENA = 128

MIN_VALOR_MONETARIO = Decimal("0.01")
MAX_VALOR_MONETARIO = Decimal("9999999999.99")

TIPOS_CATEGORIA = ("gasto", "ingreso", "ambos")
ETIQUETAS_TIPO_CATEGORIA = {
    "gasto": "Gastos",
    "ingreso": "Ingresos",
    "ambos": "Ambos",
}

CATEGORIAS_PREDETERMINADAS = [
    ("Salario", "Ingresos por trabajo o contrato", "ingreso"),
    ("Otros ingresos", "Ingresos ocasionales o extra", "ingreso"),
    ("Alimentación", "Mercado, restaurantes y domicilios", "gasto"),
    ("Transporte", "Bus, taxi, gasolina, mantenimiento", "gasto"),
    ("Vivienda", "Arriendo, servicios públicos, internet", "gasto"),
    ("Salud", "Medicinas, citas médicas, seguros", "gasto"),
    ("Educación", "Matrículas, libros, cursos", "gasto"),
    ("Entretenimiento", "Salidas, suscripciones, ocio", "gasto"),
    ("Otros gastos", "Gastos no clasificados", "gasto"),
]

TIPOS_REPORTE = ("periodo", "categoria")
ETIQUETAS_TIPO_REPORTE = {
    "periodo": "Por período",
    "categoria": "Por categoría",
}

FRECUENCIAS_META = ("diaria", "semanal", "mensual")
ETIQUETAS_FRECUENCIA_META = {
    "diaria": "Diaria",
    "semanal": "Semanal",
    "mensual": "Mensual",
}

FRECUENCIAS_RECURRENTE = ("semanal", "quincenal", "mensual")
ETIQUETAS_FRECUENCIA_RECURRENTE = {
    "semanal": "Semanal",
    "quincenal": "Quincenal",
    "mensual": "Mensual",
}
