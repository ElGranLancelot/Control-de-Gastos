"""Helpers de seguridad para validación de redirecciones."""
from urllib.parse import urlparse


def destino_seguro(destino: str | None) -> str | None:
    """Acepta solo rutas internas (evita redirecciones abiertas a sitios externos)."""
    if not destino or "\\" in destino:
        return None
    partes = urlparse(destino)
    if partes.scheme or partes.netloc:
        return None
    if not destino.startswith("/") or destino.startswith("//"):
        return None
    return destino
