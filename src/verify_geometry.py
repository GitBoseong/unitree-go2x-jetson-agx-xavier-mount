"""Compare a release STEP (or a STEP re-exported by Fusion) with the author-supplied STL."""

import argparse
import tempfile
from pathlib import Path

import cadquery as cq
import numpy as np
import trimesh
import vtk
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray

from generate_mount import NAME, ROOT


def surface_locator(mesh):
    points = vtk.vtkPoints()
    points.SetData(numpy_to_vtk(np.asarray(mesh.vertices), deep=True))
    cells = vtk.vtkCellArray()
    cells.SetData(
        numpy_to_vtkIdTypeArray(
            np.arange(0, mesh.faces.size + 1, 3, dtype=np.int64), deep=True
        ),
        numpy_to_vtkIdTypeArray(
            np.asarray(mesh.faces, dtype=np.int64).ravel(), deep=True
        ),
    )
    poly = vtk.vtkPolyData()
    poly.SetPoints(points)
    poly.SetPolys(cells)
    locator = vtk.vtkStaticCellLocator()
    locator.SetDataSet(poly)
    locator.BuildLocator()
    return locator


def max_sampled_distance(source, target):
    # Include sharp edges and large, flat face interiors in both directions.
    random_points, _ = trimesh.sample.sample_surface(source, 50000, seed=21)
    midpoints = source.vertices[source.edges_unique].mean(axis=1)
    sample = np.vstack(
        [source.vertices, midpoints, source.triangles_center, random_points]
    )
    locator = surface_locator(target)
    closest = [0.0, 0.0, 0.0]
    cell, subcell, d2 = vtk.reference(0), vtk.reference(0), vtk.reference(0.0)
    maximum = 0.0
    for pt in sample:
        locator.FindClosestPoint(pt, closest, cell, subcell, d2)
        maximum = max(maximum, float(d2))
    return np.sqrt(maximum), len(sample)


def compare(step, reference):
    model = cq.importers.importStep(str(step)).val()
    if not model.isValid() or len(model.Solids()) != 1:
        raise ValueError("Expected a single valid STEP solid")
    mesh = trimesh.load_mesh(reference)
    with tempfile.TemporaryDirectory() as tmp:
        faceted = Path(tmp) / "comparison.stl"
        model.exportStl(str(faceted), tolerance=0.006, angularTolerance=0.055)
        fine = trimesh.load_mesh(faceted)
    for body in (mesh, fine):
        if not body.is_volume or len(body.split(only_watertight=False)) != 1:
            raise ValueError("Mesh must have one closed body")
    print(f"Volumes: STEP {model.Volume():.4f} mm3, STL {mesh.volume:.4f} mm3")
    runs = [max_sampled_distance(a, b) for a, b in [(mesh, fine), (fine, mesh)]]
    for label, (distance, count) in zip(("STL to CAD", "CAD to STL"), runs):
        print(f"{label}: {count} surface samples, max {distance:.5f} mm")
    if max(d for d, _ in runs) > 0.055 or abs(model.Volume() / mesh.volume - 1) > 0.001:
        raise ValueError("CAD and source STL disagree beyond mesh tolerance")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "step", type=Path, nargs="?", default=ROOT / "models" / (NAME + ".step")
    )
    parser.add_argument(
        "--reference", type=Path, default=ROOT / "models" / (NAME + ".stl")
    )
    args = parser.parse_args()
    compare(args.step, args.reference)
