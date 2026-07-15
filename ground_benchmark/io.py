from __future__ import annotations

from pathlib import Path

import numpy as np


PCD_TYPE_MAP = {
    ("F", 4): np.float32,
    ("F", 8): np.float64,
    ("I", 1): np.int8,
    ("I", 2): np.int16,
    ("I", 4): np.int32,
    ("I", 8): np.int64,
    ("U", 1): np.uint8,
    ("U", 2): np.uint16,
    ("U", 4): np.uint32,
    ("U", 8): np.uint64,
}


def parse_pcd_header(path: str | Path) -> tuple[dict[str, object], int]:
    path = Path(path)
    metadata: dict[str, object] = {}
    offset = 0
    with path.open("rb") as handle:
        while True:
            line = handle.readline()
            if not line:
                break
            offset += len(line)
            text = line.decode("utf-8", errors="ignore").strip()
            if not text or text.startswith("#"):
                continue
            parts = text.split()
            keyword = parts[0].upper()
            values = parts[1:]
            if keyword == "FIELDS":
                metadata["fields"] = values
            elif keyword == "SIZE":
                metadata["size"] = [int(v) for v in values]
            elif keyword == "TYPE":
                metadata["type"] = values
            elif keyword == "COUNT":
                metadata["count"] = [int(v) for v in values]
            elif keyword == "WIDTH":
                metadata["width"] = int(values[0])
            elif keyword == "HEIGHT":
                metadata["height"] = int(values[0])
            elif keyword == "POINTS":
                metadata["points"] = int(values[0])
            elif keyword == "DATA":
                metadata["data"] = values[0].lower()
                break
    required = ["fields", "size", "type", "count", "points", "data"]
    missing = [key for key in required if key not in metadata]
    if missing:
        raise ValueError(f"Missing PCD header keys {missing} in {path}")
    return metadata, offset


def build_pcd_dtype(metadata: dict[str, object]) -> np.dtype:
    fields = metadata["fields"]
    sizes = metadata["size"]
    types = metadata["type"]
    counts = metadata["count"]
    dtype_fields = []
    for name, size, type_code, count in zip(fields, sizes, types, counts):
        key = (type_code, size)
        if key not in PCD_TYPE_MAP:
            raise NotImplementedError(f"Unsupported PCD field type: {key}")
        base_dtype = PCD_TYPE_MAP[key]
        if count == 1:
            dtype_fields.append((name, base_dtype))
        else:
            dtype_fields.append((name, base_dtype, (count,)))
    return np.dtype(dtype_fields)


def read_pcd_xyz(path: str | Path) -> np.ndarray:
    path = Path(path)
    metadata, data_offset = parse_pcd_header(path)
    fields = metadata["fields"]
    points = int(metadata["points"])
    data_type = metadata["data"]
    if data_type == "ascii":
        with path.open("rb") as handle:
            handle.seek(data_offset)
            xyz_indices = [fields.index(axis) for axis in ("x", "y", "z")]
            rows: list[list[float]] = []
            for raw_line in handle:
                text = raw_line.decode("utf-8", errors="ignore").strip()
                if not text:
                    continue
                values = text.split()
                rows.append([float(values[idx]) for idx in xyz_indices])
        cloud = np.asarray(rows, dtype=np.float32)
    elif data_type == "binary":
        dtype = build_pcd_dtype(metadata)
        raw = np.memmap(path, dtype=dtype, mode="r", offset=data_offset, shape=(points,))
        cloud = np.column_stack([raw["x"], raw["y"], raw["z"]]).astype(np.float32, copy=False)
    else:
        raise NotImplementedError(f"Unsupported PCD DATA mode '{data_type}' for {path}")
    if cloud.shape[0] != points:
        raise ValueError(f"PCD point count mismatch: header={points}, actual={cloud.shape[0]}")
    return cloud


def write_pcd_xyz(path: str | Path, points: np.ndarray) -> None:
    path = Path(path)
    pts = np.asarray(points, dtype=np.float64)
    with path.open("w", encoding="utf-8") as handle:
        handle.write("# .PCD v0.7 - Point Cloud Data file format\n")
        handle.write("VERSION 0.7\n")
        handle.write("FIELDS x y z\n")
        handle.write("SIZE 4 4 4\n")
        handle.write("TYPE F F F\n")
        handle.write("COUNT 1 1 1\n")
        handle.write(f"WIDTH {pts.shape[0]}\n")
        handle.write("HEIGHT 1\n")
        handle.write("VIEWPOINT 0 0 0 1 0 0 0\n")
        handle.write(f"POINTS {pts.shape[0]}\n")
        handle.write("DATA ascii\n")
        for x, y, z in pts:
            handle.write(f"{x:.6f} {y:.6f} {z:.6f}\n")
