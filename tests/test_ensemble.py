import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin

from src.ensemble import combine, vote


def test_vote_handles_missing_values_and_ties():
    a = np.ma.masked_equal([[1, 2, 0, 0, 1]], 0)
    b = np.ma.masked_equal([[1, 3, 2, 0, 2]], 0)
    c = np.ma.masked_equal([[2, 0, 2, 0, 3]], 0)
    np.testing.assert_array_equal(vote([a, b, c]), [[1, 0, 2, 0, 0]])


def test_plurality_without_absolute_majority():
    layers = [np.array([[c]]) for c in [1, 1, 2, 3, 4]]
    np.testing.assert_array_equal(vote(layers), [[1]])


def test_unknown_class():
    with pytest.raises(ValueError, match="Unexpected class code"):
        vote([np.array([[5]])])


def write_raster(path, values, x=500000):
    with rasterio.open(path, "w", driver="GTiff", width=3, height=2,
                       count=1, dtype="uint8", nodata=0, crs="EPSG:32736",
                       transform=from_origin(x, 9800000, 30, 30)) as dst:
        dst.write(np.array(values, dtype=np.uint8), 1)


def test_geotiff_output(tmp_path):
    a, b, out = [tmp_path / name for name in ("a.tif", "b.tif", "out.tif")]
    write_raster(a, [[1, 2, 0], [3, 4, 0]])
    write_raster(b, [[1, 3, 2], [3, 4, 0]])
    summary = combine([a, b], out)
    with rasterio.open(out) as src:
        np.testing.assert_array_equal(src.read(1), [[1, 0, 2], [3, 4, 0]])
        assert src.nodata == 0
        assert src.crs.to_epsg() == 32736
    assert summary["valid_pixels"] == 4
    assert summary["unclassified_pixels"] == 2
    assert summary["class_share_valid_pct"]["1"] == 25.0


def test_rejects_misaligned_grid(tmp_path):
    a, b, out = [tmp_path / name for name in ("a.tif", "b.tif", "out.tif")]
    write_raster(a, [[1, 2, 3], [3, 4, 1]])
    write_raster(b, [[1, 2, 3], [3, 4, 1]], x=500030)
    with pytest.raises(ValueError, match="grid mismatch"):
        combine([a, b], out)
    assert not out.exists()
