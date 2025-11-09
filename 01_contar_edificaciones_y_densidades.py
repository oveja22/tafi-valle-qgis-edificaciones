# -*- coding: utf-8 -*-
# Script completo: cuenta puntos por radio, calcula áreas, densidades y crecimientos

from qgis.core import (
    QgsProject,
    QgsVectorLayer,
    QgsField
)
from PyQt5.QtCore import QVariant
import processing

# ========= 1. Rutas de archivos =========

# Capa de radios censales
path_radios = r"C:\Users\eduar\Desktop\Tesina\datos censos\2022\Shape_censo_22 corte tafi\Shape_censo_22 corte tafi.shp"

# Capas de puntos de edificaciones por año
# Ajustá los nombres .shp si es necesario
path_pts_1987 = r"C:\Users\eduar\Desktop\Tesina\Cartografia\edificaciones\1987\1987.shp"
path_pts_2015 = r"C:\Users\eduar\Desktop\Tesina\Cartografia\edificaciones\2015\2015.shp"
path_pts_2024 = r"C:\Users\eduar\Desktop\Tesina\Cartografia\edificaciones\2024\2024.shp"
path_pts_2000 = r"C:\Users\eduar\Desktop\Tesina\Cartografia\2002 edificios\2002 edificios.shp"  # año real 2000

# Diccionario año -> ruta de puntos
points_layers = {
    1987: path_pts_1987,
    2000: path_pts_2000,   # aunque el archivo diga 2002, el campo será cnt_2000
    2015: path_pts_2015,
    2024: path_pts_2024,
}

# ========= 2. Cargar capa de radios =========

radios = QgsVectorLayer(path_radios, "radios_tafi", "ogr")
if not radios.isValid():
    raise Exception("❌ No se pudo cargar la capa de radios. Verificá la ruta.")

# La vamos a ir reemplazando a medida que hagamos los conteos
current_polygons = radios

# ========= 3. Contar puntos por polígono para cada año =========
# Usamos 'native:countpointsinpolygon' y vamos encadenando resultados

for year, pts_path in points_layers.items():
    pts_layer = QgsVectorLayer(pts_path, f"edif_{year}", "ogr")
    if not pts_layer.isValid():
        raise Exception(f"❌ No se pudo cargar la capa de puntos para el año {year}. Verificá la ruta:\n{pts_path}")

    field_name = f"cnt_{year}"
    print(f"➡️ Contando puntos del año {year} en los radios... (campo {field_name})")

    result = processing.run(
        "native:countpointsinpolygon",
        {
            'POLYGONS': current_polygons,
            'POINTS': pts_layer,
            'FIELD': field_name,   # nombre del campo de conteo
            'WEIGHT': None,
            'CLASSFIELD': None,
            'OUTPUT': 'memory:'
        }
    )

    current_polygons = result['OUTPUT']

# ========= 4. Agregar capa resultante al proyecto =========

current_polygons.setName("radios_tafi_edif_conteos")
QgsProject.instance().addMapLayer(current_polygons)

print("✅ Conteos por año agregados a la capa 'radios_tafi_edif_conteos'.")

# ========= 5. Calcular áreas (km2 y ha) =========

layer = current_polygons
layer.startEditing()

field_names = [f.name() for f in layer.fields()]

if 'area_km2' not in field_names:
    layer.dataProvider().addAttributes([
        QgsField('area_km2', QVariant.Double),
        QgsField('area_ha', QVariant.Double)
    ])
    layer.updateFields()
    field_names = [f.name() for f in layer.fields()]

idx_area_km2 = layer.fields().indexOf('area_km2')
idx_area_ha = layer.fields().indexOf('area_ha')

for feat in layer.getFeatures():
    geom = feat.geometry()
    area_m2 = geom.area()
    area_km2 = area_m2 / 1e6
    area_ha = area_m2 / 10000.0

    layer.changeAttributeValue(feat.id(), idx_area_km2, area_km2)
    layer.changeAttributeValue(feat.id(), idx_area_ha, area_ha)

layer.commitChanges()
print("✅ Áreas calculadas (area_km2, area_ha).")

# ========= 6. Densidades por km2 para cada año =========

def add_density_field(year):
    field_names = [f.name() for f in layer.fields()]
    cnt_field = f"cnt_{year}"
    dens_field = f"dens_km2_{year}"

    if cnt_field not in field_names:
        print(f"⚠️ No existe el campo {cnt_field}, se salta el año {year}.")
        return

    layer.startEditing()

    if dens_field not in field_names:
        layer.dataProvider().addAttributes([QgsField(dens_field, QVariant.Double)])
        layer.updateFields()
        field_names = [f.name() for f in layer.fields()]

    idx_dens = layer.fields().indexOf(dens_field)
    idx_area = layer.fields().indexOf('area_km2')
    idx_cnt = layer.fields().indexOf(cnt_field)

    for feat in layer.getFeatures():
        area_km2 = feat[idx_area]
        cnt = feat[idx_cnt]

        if area_km2 and area_km2 != 0 and cnt is not None:
            dens = float(cnt) / float(area_km2)
        else:
            dens = None

        layer.changeAttributeValue(feat.id(), idx_dens, dens)

    layer.commitChanges()
    print(f"✅ Densidad calculada para {year} en {dens_field}.")

for y in [1987, 2000, 2015, 2024]:
    add_density_field(y)

# ========= 7. Deltas y % de crecimiento =========

def add_growth_fields(y1, y2):
    """
    Calcula delta_y1_y2 y pct_y1_y2 usando cnt_y1 y cnt_y2.
    """
    field_names = [f.name() for f in layer.fields()]

    base1 = f"cnt_{y1}"
    base2 = f"cnt_{y2}"
    delta_field = f"delta_{y1}_{y2}"
    pct_field   = f"pct_{y1}_{y2}"

    if base1 not in field_names or base2 not in field_names:
        print(f"⚠️ Faltan campos {base1} o {base2}, no se calcula {delta_field}/{pct_field}.")
        return

    layer.startEditing()

    if delta_field not in field_names:
        layer.dataProvider().addAttributes([QgsField(delta_field, QVariant.Double)])
    if pct_field not in field_names:
        layer.dataProvider().addAttributes([QgsField(pct_field, QVariant.Double)])
    layer.updateFields()

    idx_delta = layer.fields().indexOf(delta_field)
    idx_pct   = layer.fields().indexOf(pct_field)
    idx_1     = layer.fields().indexOf(base1)
    idx_2     = layer.fields().indexOf(base2)

    for feat in layer.getFeatures():
        v1 = feat[idx_1]
        v2 = feat[idx_2]

        if v1 is None or v2 is None:
            delta = None
            pct = None
        else:
            delta = float(v2) - float(v1)
            if v1 != 0:
                pct = (delta / float(v1)) * 100.0
            else:
                pct = None

        layer.changeAttributeValue(feat.id(), idx_delta, delta)
        layer.changeAttributeValue(feat.id(), idx_pct, pct)

    layer.commitChanges()
    print(f"✅ Delta y % calculados para {y1}-{y2}.")

# Pares de años a analizar
for (a1, a2) in [
    (1987, 2000),
    (2000, 2015),
    (2015, 2024),
    (1987, 2024)
]:
    add_growth_fields(a1, a2)

print("🎉 Proceso completo: conteos, áreas, densidades y crecimientos.")

Commit: “Carga inicial de scripts QGIS para conteo y exportación de edificaciones por radio censal”
# Análisis de Edificaciones en el Valle de Tafí (Tucumán)

Este repositorio contiene scripts de Python para QGIS desarrollados por **Joaquin Manuel Benedicto**  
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
