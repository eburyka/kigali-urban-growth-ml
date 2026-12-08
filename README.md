# Kigali Urban Growth | Geospatial ML

Individual coursework project, HSE University, 2026.

Satellite-based land cover classification as a foundation for urban growth monitoring and future expansion prediction in Kigali, Rwanda. The original research question was whether observed urban development could be compared with the compact-growth strategy of Kigali Master Plan 2050.

The project focuses on supervised classification, annotation quality, numerical stability and ensemble inference. Urban growth forecasting was the initial goal, but a validated multi-year dataset could not be completed within the coursework.

## Results at a glance

| 105 | 4 | 5 | 506.9 km² |
| --- | --- | --- | --- |
| Manually annotated polygons before filtering | Land cover classes | Classification runs in the ensemble | Classified area in 2020 |

![Land cover classification of Kigali, 2020](results/figures/land_cover_2020.jpg)

*Original coursework map. Unclassified areas remain white/light grey; they are not predictions of land cover.*

## Data and workflow

- Landsat Collection 2 Level-2 Surface Reflectance, 30 m, six bands (B2–B7).
- QGIS, Semi-Automatic Classification Plugin (SCP), Remotior Sensus, Python.
- Cloud and shadow masking using QA_PIXEL and spectral thresholds; clipping, band stacking and projection to EPSG:32736.
- Manual annotation: 26 built-up, 32 vegetation, 19 bare land and 28 wetland/water polygons before filtering.
- Spectral signature analysis, class scheme refinement, annotation filtering and NDVI experiments.
- Maximum Likelihood and Minimum Distance classifiers; five classification runs with varying training samples and methods combined by pixel-wise voting.

```mermaid
flowchart LR
    A[Landsat bands] --> B[Cloud mask and band stack]
    B --> C[Annotation and spectral QA]
    C --> D[Statistical classifiers]
    D --> E[Five classification maps]
    E --> F[Pixel-wise voting]
    F --> G[Land cover map]
```

## Error analysis and engineering decisions

![Spectral signatures of the annotated classes](results/figures/spectral_signatures.png)

*Original spectral signature plot from the coursework; overlapping profiles illustrate the ambiguity between built-up surfaces and bare land. Values are shown in the original tool's units.*

| Observation | Response |
| --- | --- |
| Water and wetlands were difficult to distinguish at 30 m resolution | Merged them into a single class |
| Mixed-surface polygons produced heterogeneous signatures | Filtered small and heterogeneous polygons; inspected spectral distances and recalculated signatures |
| Maximum Likelihood encountered covariance estimation failures | Cleaned problematic annotations and used Minimum Distance as an alternative |
| NDVI calculations encountered NaN/zero division and feature-scale issues | Adjusted masks, protected division and investigated scaling |
| Classification runs produced different class proportions | Combined five maps by plurality (most frequent valid class) |
| Transfer of 2020 annotations to 2025 produced shifted signatures and missing valid pixels | Identified the need for date-specific annotation QA and improved cloud coverage |

One mixed polygon had an SWIR-1 standard deviation of approximately 2,500 in the original tool's units, compared with typical values of 300–500. This was a useful diagnostic for annotation quality, not a measured improvement in test accuracy.

## Reported land cover (2020)

| Class | Area (km²) | Share of classified area |
| --- | ---: | ---: |
| Vegetation | 370.4 | 73.1% |
| Built-up | 113.1 | 22.3% |
| Wetlands and water | 13.1 | 2.6% |
| Bare land | 10.2 | 2.0% |

The coursework reports 506.9 km² of valid coverage (about 69% of the city's administrative area). The displayed class areas sum to 506.8 km² due to rounding or reporting differences. The percentages describe predicted land cover within the valid area, **not classification accuracy**. About 30% of the city was not classified due to clouds and related missing data. No independent quantitative accuracy assessment was completed.

## Code and reproducibility

This repository includes a **new Python reference implementation** of the raster voting step, reconstructed from the documented methodology for portfolio publication. It is not the original QGIS classifier or the historical script. The original tie-breaking rule was not documented; this implementation conservatively assigns ties to NoData. The output has not been compared pixel by pixel with the historical map.

The code processes raster windows, validates class codes and raster alignment, respects input NoData and reports class pixel counts and shares. It does not train a model or fill clouds without valid input votes.

Install (Python 3.10+ recommended):

```bash
python -m venv .venv
# Linux / macOS
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

After exporting your own aligned classification rasters (not included):

```bash
python src/ensemble.py --inputs data/run_1.tif data/run_2.tif data/run_3.tif data/run_4.tif data/run_5.tif --output data/ensemble_2020.tif
```

Class IDs: 1 = built-up, 2 = vegetation, 3 = bare land, 4 = wetlands/water. Output NoData is 0. If an input uses 0 as NoData without metadata, add `--input-nodata 0`. Rasters must already share the same CRS, transform, width and height. The script does not resample or reproject. Its statistics refer to the supplied raster grid; the unclassified count can include pixels outside the city boundary. Use inputs clipped/masked to the same study area.

Run tests with synthetic rasters (no satellite data required):

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

See [data notes](data/README.md) for what is and is not distributed. Original figures and the reported class statistics are in `results/`. The public repository reproduces the voting procedure given input maps, not the complete historical workflow.

## Limitations and next steps

The 2025 Landsat 9 scene had only about 57% cloud-free coverage. Transferred annotation polygons were affected by acquisition conditions, surface change and masking. A second comparable classification and the forecasting model were not completed.

Planned work:

1. Collect independent reference labels; evaluate with spatially separated train/test blocks, macro-F1 and per-class IoU.
2. Compare the statistical baselines against Random Forest or CatBoost; evaluate the ensemble on the same held-out data.
3. Build comparable multi-date composites, evaluate temporal transfer and construct land cover transition matrices on common valid coverage. Consider Sentinel-1 for cloud-prone areas.
4. Model the probability of conversion to built-up land using historical labels and spatial features, compare against a CA–Markov baseline, and backtest on a held-out historical period.

## References

- E. Buryka. *Spatial Modeling of Urban Development Dynamics*. HSE University, coursework, 2026. Source of the figures and reported statistics; full report not included.
- [USGS Landsat Collection 2](https://www.usgs.gov/landsat-missions/landsat-collection-2)
- Congedo, L. (2021). Semi-Automatic Classification Plugin: A Python tool for the download and processing of remote sensing images in QGIS. [JOSS](https://doi.org/10.21105/joss.03172).
