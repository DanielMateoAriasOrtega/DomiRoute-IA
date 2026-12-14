# Tarea 6 · Reingeniería del historial CSV

Al comparar el mismo historial en dos versiones, el resultado depende de cuándo se validan las métricas. En la base, una fila con tiempo infinito provoca un error después de que se guarde un pedido nuevo. En la versión mantenida, el programa rechaza la fila antes de modificar el archivo. La escritura usa un temporal en la misma carpeta, que se cierra antes de llamar a `os.replace()`. Se conserva el formato de cuatro columnas.

## Ejecución y evidencia

| Versión | Resultado en Windows, con Python 3.12.10 |
| --- | --- |
| [50861fc](https://github.com/DanielMateoAriasOrtega/DomiRoute-IA/commit/50861fc8d0c5a3d78a73b9f16cbb6b2c568756b3) | 22 pruebas aprobadas. El archivo de pruebas de rutas estaba vacío. |
| 3989e1c | 32 pruebas aprobadas tras recuperar las 10 de `644097e`. |
| 9b57305 | 58 pruebas aprobadas con los 26 casos nuevos. |

[Registro completo](registro.json) · [Comparación del CSV](figura1.png) · [Implementación](figura2.png) · [Pruebas](figura3.png) · [Consultas válidas](figura4.png)

Las capturas proceden de un visor de resultados. Las huellas completas y los mensajes aparecen en el registro. La prueba de integridad falla en la base y pasa después del cambio. El archivo de una fila permanece idéntico byte a byte en la versión mantenida. Con tres consultas válidas, la ruta de 80 m y 18 min acumula dos pedidos y la ruta de 20 m y 3 min acumula uno.

## Repetir las pruebas

En una copia nueva de la rama, desde la raíz y con un entorno virtual activo, ejecutar lo siguiente.

```text
python -m pip install -r requirements.txt
python -m pytest -q
```

Para comparar ambas versiones, el anexo técnico de la tarea incluye el programa `verificar.py` y copias del código previo y mantenido. En esta rama se pueden verificar las tres áreas de revisión con los siguientes comandos.

```text
python -m pytest test/test_historial.py -v -k integracion
python -m pytest test/test_historial.py -v -k "no_reescribe or informa_error"
python -m pytest test/test_historial.py -v -k fallo_conserva
```

En cada selección se ejecutan dos pruebas. Registrar el resultado individual y una evidencia verificable en el apéndice del informe. Evitar publicar datos personales en el repositorio.

## Límites y autoría

La aplicación presupone un solo escritor. No se ha probado el acceso simultáneo ni la recuperación tras una interrupción eléctrica. El SVG queda fuera de la operación que reemplaza el CSV.

Los dos primeros cambios registran a Codex como autor. La documentación y los registros se incorporan desde la cuenta demondcn con asistencia de Codex. Las pruebas automatizadas no acreditan por sí solas una revisión individual del grupo.
