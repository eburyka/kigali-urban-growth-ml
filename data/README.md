# Local data

The original QGIS projects, annotation polygons, satellite rasters and intermediate classifications are not distributed in this repository. The public Landsat archive is available through [USGS EarthExplorer](https://earthexplorer.usgs.gov/).

The coursework used Landsat Collection 2 Level-2 Surface Reflectance, six optical bands (B2–B7), a 2020 scene, and WGS 84 / UTM zone 36S (EPSG:32736). A Landsat 9 scene from 2025 was examined for a follow-up experiment. Exact scene identifiers are not documented in the available report.

For local ensemble inference, export each intermediate classification as a single-band categorical GeoTIFF with class codes 1–4, a common pixel grid and correctly defined NoData. Keep these rasters in this directory (ignored by Git). The original classification workflow cannot be reproduced end to end from the public repository alone.
