"""Ejecutar desde el repositorio: python InformeEvidencia/Stiven/generar_evidencias.py."""

from contextlib import redirect_stdout
import io
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
import main as aplicacion


def generar():
    salida = Path(__file__).resolve().parent
    # El historial de demostración se descarta sin tocar el historial del usuario.
    with TemporaryDirectory() as temporal:
        with patch.object(aplicacion, "ARCHIVO_DATOS", Path(temporal) / "recorridos.csv"):
            for nombre, respuestas in [
                ("01_ruta_mas_rapida", ["1", "6"]),
                ("02_kmeans_dos_rutas", ["1", "2"]),
                ("03_kmeans_tres_rutas", ["1", "1"]),
            ]:
                registro = io.StringIO()
                with patch.object(aplicacion, "ARCHIVO_GRAFICO", salida / f"{nombre}.svg"):
                    with patch("builtins.input", side_effect=respuestas), redirect_stdout(registro):
                        aplicacion.main()
                texto = registro.getvalue()
                if nombre.startswith("01"):
                    assert "Tiempo estimado: 18 minutos" in texto
                else:
                    assert "Clasificación K-Means:" in texto
                (salida / f"{nombre}.txt").write_text(texto, encoding="utf-8")
                print(f"Evidencia generada: {nombre}")


if __name__ == "__main__":
    generar()
