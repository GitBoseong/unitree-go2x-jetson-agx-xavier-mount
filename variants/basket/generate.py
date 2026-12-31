"""Build the one-piece Go2-X basket on its original V2.1 mount.

Run python variants/basket/generate.py with Python 3.12 and CadQuery 2.7.0.
All dimensions are in mm. +X points left, -Y forward and +Z up.
"""

from hashlib import sha256
from pathlib import Path

import cadquery as cq

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "build" / "basket"
V21 = ROOT / "models" / "go2x_agx_xavier_mount_v2_1.step"
V21_SHA = "48109ff96e5e67f9b21505030eceadf1427ec4efb5af466c821822e0ac84b3d8"

# The floor rests on the two stock rails. Its centre lies 30 mm forward.
WIDTH, LENGTH, HEIGHT = 180.0, 200.0, 100.0
FLOOR_T = 5.0
CY = -30.0
X = WIDTH / 2
FRONT, REAR = CY - LENGTH / 2, CY + LENGTH / 2
# B: corner L cross-section. C/D: straight rectangular cross-sections.
LEG = 20.0
WALL = 10.0
SPAN = 30.0
NC, ND = 4, 3
HOLE = 3.4
AF_SLOT, HT_SLOT = 5.9, 2.8
PILOTS = [(x, y) for x in (-46.0, 33.0) for y in (-46.0, 46.0)]
ROBOT_ACCESS = [(-36.0, -87.769137786), (36.020640416, -87.769137786)]


def load_base() -> cq.Solid:
    """Check the reference geometry before using its rail height and pilot holes."""
    if sha256(V21.read_bytes()).hexdigest() != V21_SHA:
        raise ValueError(f"Expected the unmodified V2.1 STEP at {V21}")
    return cq.importers.importStep(str(V21)).val().Solids()[0]


def stations(lo, hi, count):
    gap = (hi - lo - 2 * LEG - count * SPAN) / (count + 1)
    if gap < 3:
        raise ValueError("The side is too short for this post count.")
    return [lo + LEG + gap + SPAN / 2 + i * (SPAN + gap) for i in range(count)]


SIDE_Y = stations(FRONT, REAR, NC)
END_X = stations(-X, X, ND)


def one(o):
    clean = o.clean()
    if len(clean.Solids()) != 1 or not clean.isValid():
        raise ValueError("Expected one valid solid.")
    return clean.Solids()[0]


def cylinder(x, y, z, d, h):
    return cq.Solid.makeCylinder(d / 2, h, (x, y, z))


def plain(x, y, w, length, z, h):
    return cq.Solid.makeBox(w, length, h, (x - w / 2, y - length / 2, z))


def rect(x, y, w, length, z, h, r):
    return (
        cq.Workplane("XY", origin=(x, y, z))
        .rect(w, length)
        .extrude(h)
        .edges("|Z")
        .fillet(r)
    )


def finish_top(blank):
    return blank.faces(">Z").edges().chamfer(0.55).val()


def basket(rail_z: float) -> cq.Solid:
    top_z = rail_z + HEIGHT
    floor_z = rail_z + FLOOR_T
    post_height = HEIGHT - FLOOR_T
    # All posts merge into a single 5 mm floor.
    bottom = (
        rect(0, CY, WIDTH, LENGTH, rail_z, FLOOR_T, 1.5)
        .faces("<Z")
        .edges()
        .chamfer(0.45)
        .val()
    )
    ribs = []
    cuts = []
    for s in (-1, 1):
        for edge, dy in ((FRONT, 1), (REAR, -1)):
            pts = [
                (s * (X - u), edge + dy * v)
                for u, v in [
                    (0, 0),
                    (LEG, 0),
                    (LEG, WALL),
                    (WALL, WALL),
                    (WALL, LEG),
                    (0, LEG),
                ]
            ]
            corner = (
                cq.Workplane("XY", origin=(0, 0, floor_z))
                .polyline(pts)
                .close()
                .extrude(post_height)
                .edges("|Z")
                .fillet(1.5)
            )
            ribs.append(finish_top(corner))
            x, y = s * (X - WALL / 2), edge + dy * WALL / 2
            # M3 at all four top corners. Standard AF5.5 nut goes in from the side.
            cuts.append(cylinder(x, y, top_z - 14, HOLE, 15))
            cuts.append(
                plain(s * (X - 3.8), y, 9.4, AF_SLOT, top_z - 5.5 - HT_SLOT, HT_SLOT)
            )
        for y in SIDE_Y:
            post = rect(s * (X - WALL / 2), y, WALL, SPAN, floor_z, post_height, 1.5)
            ribs.append(finish_top(post))
        for x in END_X:
            post = rect(
                x, CY + s * (LENGTH - WALL) / 2, SPAN, WALL, floor_z, post_height, 1.5
            )
            ribs.append(finish_top(post))
    body = one(bottom.fuse(*ribs))
    # These four seats reuse the exact original Jetson axes. M3, 90 degree flat head.
    for x, y in PILOTS:
        cuts.append(cylinder(x, y, rail_z - 1, HOLE, FLOOR_T + 2))
        cuts.append(cq.Solid.makeCone(1.7, 3.4, 1.7, (x, y, rail_z + FLOOR_T - 1.6)))
    # Wide end is under the basket. Provide tool clearance from above. The narrow
    # pair at +87.769 already sits entirely behind the rear wall.
    for x, y in ROBOT_ACCESS:
        cuts.append(cylinder(x, y, rail_z - 1, 9, FLOOR_T + 2))
    return one(body.cut(*cuts))


def main() -> None:
    original = load_base()
    rail_z = original.BoundingBox().zmax
    for folder in ("cad/parts", "print"):
        (OUT / folder).mkdir(parents=True, exist_ok=True)

    part = basket(rail_z)
    assert original.intersect(part).Volume() < 1e-6
    assert original.distance(part) < 1e-6
    bb = part.BoundingBox()
    assert all(
        abs(x - y) < 0.0001
        for x, y in zip((bb.xlen, bb.ylen, bb.zlen), (WIDTH, LENGTH, HEIGHT))
    )
    cq.exporters.export(part, str(OUT / "cad/parts/Basket.step"))
    # Preserve the original datum in CAD and centre only the printable mesh.
    printable = part.translate((0, -CY, -rail_z))
    printable.copy(mesh=False).exportStl(
        str(OUT / "print/Go2X_Basket.stl"),
        tolerance=0.02,
        angularTolerance=0.14,
        relative=False,
    )
    assembly = cq.Assembly(name="Go2X_Open_Basket_02")
    assembly.add(original, name="Original_V2_1", color=cq.Color(0.21, 0.263, 0.31))
    assembly.add(part, name="Basket_180x200x100", color=cq.Color(0.06, 0.44, 0.43))
    path = OUT / "cad/Go2X_Basket.step"
    assembly.export(str(path), mode="default")
    reopened = cq.importers.importStep(str(path)).val()
    assert reopened.isValid() and len(reopened.Solids()) == 2
    assert abs(reopened.Volume() - part.Volume() - original.Volume()) < 0.01
    print(f"Verified the basket dimensions and rail contact in {OUT}")


if __name__ == "__main__":
    main()
