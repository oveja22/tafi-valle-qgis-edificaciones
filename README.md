# Análisis de Edificaciones en el Valle de Tafí (Tucumán)

Este repositorio contiene scripts de Python para QGIS desarrollados por **Joaquin Benedicto**  
en el marco de la tesina sobre transformaciones territoriales en el Valle de Tafí.

## Scripts

- **01_contar_edificaciones_y_densidades.py**  
  Ejecuta el conteo de puntos de edificaciones por radio censal, calcula áreas, densidades y tasas de crecimiento.

- **02_exportar_tabla_excel.py**  
  Exporta la tabla resultante a formato `.xlsx` listo para análisis estadístico o visualización.

## Requisitos
- QGIS 3.34 o superior
- Librería `processing` activada
- Capas:
  - Radios censales (`Shape_censo_22_corte_tafi.shp`)
  - Edificaciones 1987, 2000, 2015, 2024

## Salida
Un archivo Excel con una fila por radio censal y columnas de conteos y densidades por año.
