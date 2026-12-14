"""Persistencia CSV de recorridos. Uso local con un solo escritor."""
import csv
import math
import os
from decimal import Decimal, InvalidOperation
from pathlib import Path
from tempfile import NamedTemporaryFile

COLUMNAS_RESUMEN = [
    "recorrido",
    "distancia_metros",
    "tiempo_minutos",
    "cantidad_pedidos",
]


def _metrica(valor, columna):
    try:
        numero = float(valor)
    except (ValueError, TypeError, OverflowError) as exc:
        raise ValueError(f"{columna} debe ser numérico.") from exc
    if not math.isfinite(numero) or numero < 0:
        raise ValueError(f"{columna} debe ser finito y no negativo.")
    return numero


def _pedidos(texto):
    # Un CSV anterior puede expresar dos pedidos como 2.0.
    try:
        cantidad = Decimal(texto)
    except InvalidOperation as exc:
        raise ValueError("cantidad_pedidos debe ser numérica.") from exc
    if (not cantidad.is_finite() or cantidad < 1
            or not math.isfinite(float(cantidad))
            or cantidad != cantidad.to_integral_value()):
        raise ValueError("cantidad_pedidos debe ser un entero positivo.")
    return int(cantidad)


def leer_historial(archivo):
    """Lee todas las filas y rechaza historiales ambiguos antes de modificarlos."""
    archivo = Path(archivo)
    if not archivo.exists():
        return []
    filas = []
    vistos = set()
    with archivo.open(encoding="utf-8-sig", newline="") as entrada:
        lector = csv.reader(entrada, strict=True)
        try:
            if next(lector, None) != COLUMNAS_RESUMEN:
                raise ValueError("Cabecera requerida: " + ", ".join(COLUMNAS_RESUMEN))
            for campos in lector:
                if len(campos) != len(COLUMNAS_RESUMEN):
                    raise ValueError("Se esperan cuatro campos.")
                recorrido, distancia, tiempo, pedidos = campos
                if not recorrido.strip() or recorrido in vistos:
                    raise ValueError("Recorrido vacío o duplicado.")
                vistos.add(recorrido)
                filas.append({
                    "recorrido": recorrido,
                    "distancia_metros": _metrica(distancia, "distancia_metros"),
                    "tiempo_minutos": _metrica(tiempo, "tiempo_minutos"),
                    "cantidad_pedidos": _pedidos(pedidos),
                })
        except (ValueError, csv.Error) as exc:
            raise ValueError(f"{archivo.name}, línea {lector.line_num}: {exc}") from exc
    return filas


def _guardar(archivo, filas):
    """Sustituye el archivo solo después de escribir y cerrar el temporal."""
    temporal = None
    try:
        with NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="", delete=False,
            dir=archivo.parent, suffix=".tmp",
        ) as salida:
            temporal = Path(salida.name)
            escritor = csv.DictWriter(salida, fieldnames=COLUMNAS_RESUMEN)
            escritor.writeheader()
            escritor.writerows(filas)
        os.replace(temporal, archivo)
    finally:
        if temporal is not None:
            temporal.unlink(missing_ok=True)


def guardar_pedido(archivo, recorrido, distancia, tiempo):
    """Valida el pedido, actualiza una fila en memoria y guarda el historial."""
    archivo = Path(archivo)
    if not recorrido.strip():
        raise ValueError("Recorrido vacío.")
    _metrica(distancia, "distancia_metros")
    _metrica(tiempo, "tiempo_minutos")
    filas = leer_historial(archivo)
    fila = next((f for f in filas if f["recorrido"] == recorrido), None)
    if fila is None:
        fila = dict(recorrido=recorrido, distancia_metros=distancia,
                    tiempo_minutos=tiempo, cantidad_pedidos=1)
        filas.append(fila)
    else:
        fila.update(distancia_metros=distancia, tiempo_minutos=tiempo)
        fila["cantidad_pedidos"] += 1
    _guardar(archivo, filas)
    return filas
