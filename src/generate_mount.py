"""Build an editable V2.1 CAD solid from its measured interfaces and flat-rail design.

The final, author-supplied STL is the reference and stays in assembly coordinates.
Lengths are millimetres. Run from any directory with Python 3.12 and CadQuery.
"""

import argparse
import hashlib
import json
import math
import shutil
import tempfile
from pathlib import Path

import cadquery as cq
import numpy as np
import trimesh
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.GeomAbs import GeomAbs_Cylinder
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
NAME = "go2x_agx_xavier_mount_v2_1"
REFERENCE_SHA256 = "6b3ee2aa069367841fff663e6442a927fe8f101b57fb4f9af36afa20c5c87ff2"
# Centers share the original assembly datum. The wide hole pair has an X offset.
ROBOT = [
    (-16.982750466, 87.769137786, 0.0),
    (16.982750466, 87.769137786, 0.0),
    (-36.0, -87.769137786, 8.950000763),
    (36.020640416, -87.769137786, 8.950000763),
]
JETSON = [(x, y) for x in (-46.0, 33.0) for y in (-46.0, 46.0)]
BOTTOM = ROBOT[2][2] + 5.5
TOP = BOTTOM + 5.7
PILOT = 2.8
HEAD = 7.6
EPS = 1e-5


def cylinder(x, y, low, high, diameter):
    return cq.Solid.makeCylinder(diameter / 2, high - low, cq.Vector(x, y, low))


def footprint(mesh, axis):
    """Recover a planar contact outline at the supplied mounting axis from the final STL."""
    x, y, z = axis
    tri = mesh.triangles
    selected = (np.max(abs(tri[:, :, 2] - z), axis=1) < 0.0003) & (
        mesh.face_normals[:, 2] < -0.99999
    )
    planar = unary_union([Polygon(t[:, :2]) for t in tri[selected]])
    regions = planar.geoms if planar.geom_type == "MultiPolygon" else [planar]
    (outer,) = [
        Polygon(r.exterior) for r in regions if Polygon(r.exterior).covers(Point(x, y))
    ]
    return list(outer.simplify(0.00004, preserve_topology=True).exterior.coords)[:-1]


def foot(mesh, axis, high):
    return (
        cq.Workplane("XY", origin=(0, 0, axis[2]))
        .polyline(footprint(mesh, axis))
        .close()
        .extrude(high - axis[2])
        .val()
    )


def capsule(a, b, width, base, top):
    dx, dy = b[0] - a[0], b[1] - a[1]
    wp = cq.Workplane("XY", origin=((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, base))
    return (
        wp.slot2D(math.hypot(dx, dy) + width, width, math.degrees(math.atan2(dy, dx)))
        .extrude(top - base)
        .val()
    )


def block(x, y, w, l, base, top, r):
    prism = cq.Workplane("XY", origin=(x, y, base)).rect(w, l).extrude(top - base)
    return prism.edges("|Z").fillet(r).val()


def rounded_frame(parts, base, top, radius):
    """Blend the re-entrant corners of the planar rib network before machining holes."""
    frame = parts[0].fuse(*parts[1:]).clean().Solids()[0]
    corners = []
    for edge in cq.Workplane(obj=frame).edges("|Z").vals():
        c = edge.Center()
        if abs(edge.Length() - (top - base)) > EPS:
            continue
        probes = [
            cq.Vector(c.x + 0.08 * math.cos(a), c.y + 0.08 * math.sin(a), c.z)
            for a in np.arange(20) * math.pi / 10
        ]
        if sum(frame.isInside(pt) for pt in probes) >= 12:
            corners.append(edge)
    if corners:
        frame = frame.fillet(radius, corners).clean()
    return frame


def build(mesh):
    """Create the undrilled frame and the finished mount. Flat rails are 106 × 15 mm."""
    spans = [block(0, sign * 47, 106, 15, BOTTOM, TOP, 3.0) for sign in (-1, 1)]
    for i, sign in enumerate((-1, 1)):
        a, b = (sign * 41, 47), (sign * 41, -47)
        for start, end in [(ROBOT[i], a), (a, b), (b, ROBOT[i + 2])]:
            spans.append(capsule(start, end, 8.0, BOTTOM, TOP))
        spans.append(capsule(a, (-sign * 41, -47), 5.44, BOTTOM, TOP))
    frame = rounded_frame(spans, BOTTOM, TOP, 1.6)
    pads = [foot(mesh, ROBOT[0], TOP)]
    recesses = []
    shafts = []
    for i, (x, y, z) in enumerate(ROBOT):
        if i < 2:
            start, shoulder, radius, head_seat = 5.1, 8.2, 3.0, 9.0
        else:
            start, shoulder, radius, head_seat = z + 2.0, BOTTOM, 2.96, z + 7.5
            pads.append(foot(mesh, ROBOT[i], start))
        pads.extend(
            [
                cq.Solid.makeCone(
                    radius, 5.8, shoulder - start, cq.Vector(x, y, start)
                ),
                cylinder(x, y, shoulder, TOP, 11.6),
            ]
        )
        recesses.append(cylinder(x, y, head_seat, TOP + 1, HEAD))
        shafts.append((x, y, z, head_seat))
    shafts.extend((x, y, BOTTOM, TOP) for x, y in JETSON)
    blank = frame.fuse(*pads).clean().cut(*recesses).clean()
    mount = blank.cut(
        *[cylinder(x, y, lo - 0.05, hi + 0.05, PILOT) for x, y, lo, hi in shafts]
    ).clean()
    for obj in (blank, mount):
        if len(obj.Solids()) != 1 or not obj.isValid():
            raise ValueError("Disconnected or invalid B-rep")
    return blank.Solids()[0], mount.Solids()[0], shafts


def verify_holes(shape, shafts):
    """Check diameter, axis, and both ends of the eight bores and four counterbores."""
    tests = [(x, y, lo, hi, PILOT) for x, y, lo, hi in shafts]
    tests.extend((x, y, hi, TOP, HEAD) for x, y, lo, hi in shafts[:4])
    walls = []
    for face in shape.Faces():
        surf = BRepAdaptor_Surface(face.wrapped)
        if surf.GetType() == GeomAbs_Cylinder:
            cyl = surf.Cylinder()
            if abs(cyl.Axis().Direction().Z()) > 0.999999:
                b = face.BoundingBox()
                walls.append(
                    [
                        cyl.Location().X(),
                        cyl.Location().Y(),
                        b.zmin,
                        b.zmax,
                        2 * cyl.Radius(),
                    ]
                )
    for t in tests:
        if sum(np.allclose(t, s, atol=0.001, rtol=0) for s in walls) != 1:
            raise ValueError(f"Missing or changed cylindrical bore: {t}")
    if not shape.isValid() or len(shape.Solids()) != 1:
        raise ValueError("STEP does not contain one valid solid")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "--reference", type=Path, default=ROOT / "models" / (NAME + ".stl")
    )
    cli.add_argument("--out", type=Path, default=ROOT / "build")
    cli.add_argument(
        "--fusion-job",
        type=Path,
        help="Stage the local Fusion export script and its inputs",
    )
    args = cli.parse_args()
    if hashlib.sha256(args.reference.read_bytes()).hexdigest() != REFERENCE_SHA256:
        raise ValueError("Expected the original, final V2.1 STL")
    mesh = trimesh.load_mesh(args.reference)
    if not mesh.is_volume or len(mesh.split(only_watertight=False)) != 1:
        raise ValueError("Invalid source mesh")
    blank, mount, shafts = build(mesh)
    with tempfile.TemporaryDirectory() as tmp:
        step = Path(tmp) / (NAME + ".step")
        cq.exporters.export(mount, str(step))
        reopened = cq.importers.importStep(str(step)).val()
        verify_holes(reopened, shafts)
        if args.fusion_job:
            directory = args.fusion_job
            directory.mkdir(parents=True, exist_ok=True)
            cq.exporters.export(blank, str(directory / "blank.step"))
            job = {
                "name": NAME,
                "holes": shafts,
                "pilot": PILOT,
                "top": TOP,
                "volume": reopened.Volume(),
            }
            (directory / "job.json").write_text(
                json.dumps(job, indent=2), encoding="utf8"
            )
            shutil.copy2(
                Path(__file__).with_name("export_fusion.py"),
                directory / "export_fusion.py",
            )
        args.out.mkdir(parents=True, exist_ok=True)
        shutil.copy2(step, args.out / step.name)
        print(
            f"STEP: {reopened.Volume():.3f} mm³; reference mesh: {mesh.volume:.3f} mm³"
        )


if __name__ == "__main__":
    main()
