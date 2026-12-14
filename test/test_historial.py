"""Contrato del historial CSV y pruebas de reingeniería de la tarea 6."""
import csv
import os
import sys
from pathlib import Path
import xml.etree.ElementTree as ET

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import main as app

CAB = "recorrido,distancia_metros,tiempo_minutos,cantidad_pedidos\n"
RUTA = ["Restaurante", "Calle 1"]


def test_no_reescribe_antes_del_analisis(tmp_path):
    archivo = tmp_path / "h.csv"
    archivo.write_text(CAB + "Calle 4 -> Cliente,20,inf,1\n", encoding="utf-8")
    original = archivo.read_bytes()
    with pytest.raises(ValueError):
        datos = app.registrar_pedido(RUTA, 3, archivo)
        app.analizar_recorridos(app.crear_tabla_resumen(datos))
    assert archivo.read_bytes() == original, "El CSV cambió pese al rechazo"


def test_menu_informa_error_sin_crear_grafico(tmp_path, monkeypatch, capsys):
    f = tmp_path / "h.csv"
    svg = tmp_path / "salida.svg"
    f.write_text(CAB + "Calle 4 -> Cliente,20,inf,1\n", encoding="utf-8")
    antes = f.read_bytes()
    monkeypatch.setattr(app, "ARCHIVO_DATOS", f)
    monkeypatch.setattr(app, "ARCHIVO_GRAFICO", svg)
    entradas = iter(["1", "1"])
    monkeypatch.setattr("builtins.input", lambda _: next(entradas))
    app.main()
    mensaje = capsys.readouterr().out
    assert "No se registró el pedido" in mensaje and "línea 2" in mensaje
    assert f.read_bytes() == antes and not svg.exists()


@pytest.mark.parametrize("fila", [
    "A,nan,5,1", "A,20,-inf,1", "A,20,5,inf", "A,20,-5,1", "A,-20,5,1",
    "A,20,5,0", "A,20,5,1.5", "A,20,5,1.0000000000000001", " ,20,5,1",
    "A,20,5", "A,20,5,1,otro", "A,20,5,1\nA,40,8,1", '"A,20,5,1'
])
def test_rechaza_fila_sin_alterar_csv(tmp_path, fila):
    f = tmp_path / "h.csv"
    f.write_text(CAB + fila + "\n", encoding="utf-8-sig")
    antes = f.read_bytes()
    with pytest.raises(ValueError):
        app.registrar_pedido(RUTA, 3, f)
    assert f.read_bytes() == antes


@pytest.mark.parametrize("cabecera", ["", "recorrido,tiempo_minutos\n"])
def test_rechaza_esquema_incompatible(tmp_path, cabecera):
    f = tmp_path / "h.csv"
    f.write_text(cabecera, encoding="utf-8")
    antes = f.read_bytes()
    with pytest.raises(ValueError):
        app.registrar_pedido(RUTA, 3, f)
    assert f.read_bytes() == antes


@pytest.mark.parametrize("tiempo", [float("nan"), float("inf"), -1])
def test_rechaza_nuevo_pedido(tmp_path, tiempo):
    f = tmp_path / "h.csv"
    with pytest.raises(ValueError):
        app.registrar_pedido(RUTA, tiempo, f)
    assert not f.exists()


def test_lee_historial_anterior(tmp_path):
    f = tmp_path / "h.csv"
    f.write_text(CAB + '"Café, Norte",80.0,18.0,2.0\n', encoding="utf-8-sig")
    datos = app.registrar_pedido(RUTA, 3, f)
    assert datos[0]["recorrido"] == "Café, Norte"
    assert datos[0]["cantidad_pedidos"] == 2
    assert len(datos) == 2


def test_cabecera_sin_filas_y_actualizacion(tmp_path):
    f = tmp_path / "h.csv"
    f.write_text(CAB, encoding="utf-8")
    app.registrar_pedido(RUTA, 4, f)
    fila, = app.registrar_pedido(RUTA, 3, f)
    assert fila["tiempo_minutos"] == 3 and fila["cantidad_pedidos"] == 2


@pytest.mark.parametrize("destino", ["writerows", "replace"])
def test_fallo_conserva_original_y_limpia_temporal(tmp_path, monkeypatch, destino):
    f = tmp_path / "h.csv"
    app.registrar_pedido(RUTA, 3, f)
    antes = f.read_bytes()

    def fallar(*args, **kwargs):
        raise OSError("fallo simulado")

    objeto = csv.DictWriter if destino == "writerows" else os
    monkeypatch.setattr(objeto, destino, fallar)
    with pytest.raises(OSError, match="fallo simulado"):
        app.registrar_pedido(RUTA, 3, f)
    assert f.read_bytes() == antes
    assert list(tmp_path.iterdir()) == [f]


@pytest.mark.parametrize("sin_pandas", [False, True])
def test_integracion_menu_csv_svg(tmp_path, monkeypatch, sin_pandas):
    f = tmp_path / "h.csv"
    svg = tmp_path / "salida.svg"
    if sin_pandas:
        monkeypatch.setattr(app, "pd", None)
    monkeypatch.setattr(app, "ARCHIVO_DATOS", f)
    monkeypatch.setattr(app, "ARCHIVO_GRAFICO", svg)
    entradas = iter(["1", "6", "1", "6", "1", "1"])
    monkeypatch.setattr("builtins.input", lambda _: next(entradas))
    for _ in range(3):
        app.main()
    with f.open(encoding="utf-8", newline="") as entrada:
        rapida, corta = list(csv.DictReader(entrada))
    assert rapida["cantidad_pedidos"] == "2"
    assert float(rapida["distancia_metros"]) == 80
    assert float(rapida["tiempo_minutos"]) == 18
    assert corta["recorrido"] == "Restaurante -> Calle 1"
    textos = list(ET.parse(svg).getroot().itertext())
    assert all(t in textos for t in ("Grupo 1", "Grupo 2", rapida["recorrido"], corta["recorrido"]))
