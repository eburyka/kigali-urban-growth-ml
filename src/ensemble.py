"""Combine aligned categorical land-cover rasters by pixel-wise voting."""

import argparse
import json
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import rasterio

CLASSES = (1, 2, 3, 4)
NODATA = 0


def vote(layers):
    """Return the most frequent valid class; ties and empty votes become NoData."""
    if not layers:
        raise ValueError("No classification layers provided")
    shape = layers[0].shape
    counts = np.zeros((len(CLASSES), *shape), dtype=np.uint32)
    for layer in layers:
        if layer.shape != shape:
            raise ValueError("Classification arrays have different shapes")
        values = np.ma.getdata(layer)
        valid = ~np.ma.getmaskarray(layer)
        if np.any(valid & ~np.isin(values, CLASSES)):
            raise ValueError("Unexpected class code in valid pixels; expected 1–4")
        for i, code in enumerate(CLASSES):
            counts[i] += valid & (values == code)

    maximum = counts.max(axis=0)
    unique = (counts == maximum).sum(axis=0) == 1
    result = np.zeros(shape, dtype=np.uint8)
    selected = (maximum > 0) & unique
    result[selected] = np.asarray(CLASSES, dtype=np.uint8)[counts.argmax(axis=0)[selected]]
    return result


def combine(inputs, output, input_nodata=None):
    paths = [Path(p).resolve() for p in inputs]
    output = Path(output).resolve()
    if len(paths) < 2 or len(set(paths)) != len(paths):
        raise ValueError("Provide at least two distinct input rasters")
    if output in paths or output.exists():
        raise FileExistsError(f"Output already exists or is an input: {output}")
    if input_nodata in CLASSES:
        raise ValueError("NoData cannot be a valid class code")
    output.parent.mkdir(parents=True, exist_ok=True)
    totals = np.zeros(5, dtype=np.int64)

    with ExitStack() as stack:
        sources = [stack.enter_context(rasterio.open(p)) for p in paths]
        ref = sources[0]
        for src in sources:
            if src.count != 1 or src.crs is None:
                raise ValueError(f"Expected a single-band georeferenced raster: {src.name}")
            if src.nodata in CLASSES:
                raise ValueError(f"NoData overlaps a valid class in {src.name}")
            if (src.crs, src.transform, src.width, src.height) != (
                ref.crs, ref.transform, ref.width, ref.height
            ):
                raise ValueError(f"Raster grid mismatch: {src.name}")

        profile = dict(driver="GTiff", width=ref.width, height=ref.height,
                       count=1, dtype="uint8", crs=ref.crs, transform=ref.transform,
                       nodata=NODATA, compress="deflate", tiled=True,
                       blockxsize=256, blockysize=256)
        with TemporaryDirectory(dir=output.parent) as tmp:
            temporary = Path(tmp) / "ensemble.tif"
            with rasterio.open(temporary, "w", **profile) as dst:
                # Process windows to avoid loading all source rasters into memory.
                for _, window in dst.block_windows(1):
                    layers = [src.read(1, window=window, masked=True) for src in sources]
                    if input_nodata is not None:
                        layers = [np.ma.masked_equal(a, input_nodata) for a in layers]
                    result = vote(layers)
                    dst.write(result, 1, window=window)
                    totals += np.bincount(result.ravel(), minlength=5)
            temporary.replace(output)

    valid = int(totals[1:].sum())
    return {
        "input_count": len(paths),
        "valid_pixels": valid,
        "unclassified_pixels": int(totals[0]),
        "class_pixels": {str(c): int(totals[c]) for c in CLASSES},
        "class_share_valid_pct": {
            str(c): round(100 * int(totals[c]) / valid, 4) if valid else None
            for c in CLASSES
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", nargs="+", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--input-nodata", type=int, default=None,
                        help="Additional missing-value code, if not stored in metadata")
    args = parser.parse_args()
    summary = combine(args.inputs, args.output, args.input_nodata)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
