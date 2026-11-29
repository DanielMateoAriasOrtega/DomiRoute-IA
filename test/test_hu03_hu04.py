"""Regresiones de cálculo de rutas y agrupamiento revisadas por Stiven."""

import csv
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from busqueda import buscar_ruta, buscar_rutas_alternativas
from conocimiento import GRAFO
import main as aplicacion


def test_busqueda_minimiza_tramos_en_todo_el_mapa():
    for origen in GRAFO:
        for destino in GRAFO:
            ruta = buscar_ruta(GRAFO, origen, destino)
            if origen == destino:
                assert ruta == [origen]
                continue
            alternativas = buscar_rutas_alternativas(GRAFO, origen, destino)
            assert ruta in alternativas
            assert len(ruta) == min(map(len, alternativas))
            assert all(len(r) == len(set(r)) for r in alternativas)


@pytest.mark.parametrize("origen,destino", [
    ("Inexistente", "Inexistente"),
    ("Inexistente", "Cliente"),
    ("Restaurante", "Inexistente"),
])
def test_busqueda_rechaza_lugares_inexistentes(origen, destino):
    assert buscar_ruta(GRAFO, origen, destino) is None
    assert buscar_rutas_alternativas(GRAFO, origen, destino) == []


def test_busqueda_sin_conexion():
    grafo = {"Origen": [], "Destino": []}
    assert buscar_ruta(grafo, "Origen", "Destino") is None
    assert buscar_rutas_alternativas(grafo, "Origen", "Destino") == []


@pytest.mark.parametrize("sin_pandas", [False, True])
def test_aplicacion_guarda_la_ruta_mas_rapida(tmp_path, monkeypatch, capsys, sin_pandas):
    if sin_pandas:
        monkeypatch.setattr(aplicacion, "pd", None)
    archivo = tmp_path / "recorridos.csv"
    monkeypatch.setattr(aplicacion, "ARCHIVO_DATOS", archivo)
    monkeypatch.setattr(aplicacion, "ARCHIVO_GRAFICO", tmp_path / "analisis.svg")
    respuestas = iter(["1", "6"])
    monkeypatch.setattr("builtins.input", lambda _: next(respuestas))

    aplicacion.main()

    with archivo.open(encoding="utf-8", newline="") as entrada:
        fila = next(csv.DictReader(entrada))
    assert fila["recorrido"] == "Restaurante -> Calle 1 -> Calle 3 -> Calle 5 -> Cliente"
    assert float(fila["tiempo_minutos"]) == 18
    assert float(fila["distancia_metros"]) == 80
    salida = capsys.readouterr().out
    assert "Tiempo estimado: 18 minutos" in salida
    assert "Ahorro maximo estimado: 1 minutos" in salida


def registro(distancia=40, tiempo=8, pedidos=2):
    return dict(recorrido="Ruta de prueba", distancia_metros=distancia,
                tiempo_minutos=tiempo, cantidad_pedidos=pedidos)


@pytest.mark.parametrize("columna", ["distancia_metros", "tiempo_minutos", "cantidad_pedidos"])
@pytest.mark.parametrize("valor", [float("nan"), float("inf"), float("-inf")])
def test_analisis_rechaza_metricas_no_finitas_en_un_solo_recorrido(columna, valor):
    fila = registro()
    fila[columna] = valor
    with pytest.raises(ValueError, match="finitos"):
        aplicacion.analizar_recorridos([fila])


@pytest.mark.parametrize("datos", [[registro()], [registro(), registro()]])
def test_analisis_sin_variedad_no_inventa_grupos(datos):
    analisis, estadisticas = aplicacion.analizar_recorridos(datos)
    assert not estadisticas["kmeans_disponible"]
    assert all(fila["grupo_kmeans"] == "Sin grupo" for fila in analisis)
    assert estadisticas["tiempo_promedio"] == 8
    assert all("grupo_kmeans" not in fila for fila in datos)


def test_kmeans_separa_datos_y_es_reproducible_con_cambio_de_escala():
    puntos = [[1, 2, 5], [2, 3, 5], [90, 91, 5], [91, 92, 5]]
    etiquetas = aplicacion._agrupar_kmeans(puntos, 2)
    assert etiquetas[0] == etiquetas[1]
    assert etiquetas[2] == etiquetas[3]
    assert etiquetas[0] != etiquetas[2]
    assert aplicacion._agrupar_kmeans(puntos, 2) == etiquetas
    assert aplicacion._agrupar_kmeans([[x * 1000, y, z] for x, y, z in puntos], 2) == etiquetas


def test_kmeans_limita_grupos_a_puntos_distintos():
    etiquetas = aplicacion._agrupar_kmeans([[1, 2], [1, 2], [9, 10]], 3)
    assert etiquetas[0] == etiquetas[1]
    assert etiquetas[0] != etiquetas[2]
    assert len(set(etiquetas)) == 2


@pytest.mark.parametrize("puntos", [[[1, 2], [3]], [[1, 2], [3, float("nan")]]])
def test_kmeans_rechaza_matrices_invalidas(puntos):
    with pytest.raises(ValueError):
        aplicacion._agrupar_kmeans(puntos, 2)
