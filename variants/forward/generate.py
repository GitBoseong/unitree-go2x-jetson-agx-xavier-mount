"""Build the Go2-X forward platform and its optional plain deck.

Run python variants/forward/generate.py with Python 3.12 and CadQuery 2.7.0.
All dimensions are in mm. +X points left, -Y forward and +Z up.
"""

from hashlib import sha256
from pathlib import Path

import cadquery as cq

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "build" / "forward"
V21 = ROOT / "models" / "go2x_agx_xavier_mount_v2_1.step"
V21_SHA = "48109ff96e5e67f9b21505030eceadf1427ec4efb5af466c821822e0ac84b3d8"

RAIL_T = 5.7  # unmodified V2.1 rail thickness
# Dimensions of the additional module
WIDTH = 180.0
LENGTH = 200.0
RISE = 100.0
DECK_T = 5.0
CLEARANCE_HOLE = 4.5
EDGE = 10.0
POST_X = WIDTH / 2 - EDGE
REAR = 54.0
FRONT = REAR - LENGTH
TOP_Y = (FRONT + EDGE, REAR - EDGE)
BOTTOM_Y = (-47.0, 47.0)
FRAME_T = 16.0
FRAME_H = RISE - DECK_T
NUT_AF_GAP = 7.40  # slot width for M4 nut, 7.0 across flats
NUT_HIGH = 3.8
SEAT = 6.2
DEPTH = 13.5
assert 76 <= POST_X <= 88 and 90 <= RISE <= 125 and 185 <= LENGTH <= 220 and EDGE == 10
assert DECK_T == 5


def load_base() -> cq.Solid:
    """Check the reference geometry before using its rail height and pilot holes."""
    if sha256(V21.read_bytes()).hexdigest() != V21_SHA:
        raise ValueError(f"Expected the unmodified V2.1 STEP at {V21}")
    return cq.importers.importStep(str(V21)).val().Solids()[0]


def box(x, y, z, w, d, h):
    return cq.Solid.makeBox(w, d, h, (x - w / 2, y - d / 2, z))


def cyl(x, y, z, h, d=CLEARANCE_HOLE):
    return cq.Solid.makeCylinder(d / 2, h, (x, y, z))


def one(shape):
    s = shape.clean()
    if len(s.Solids()) != 1 or not s.isValid():
        raise RuntimeError("Open, invalid or disconnected solid")
    return s.Solids()[0]


def pad(x, y, w, d, z, h, r):
    return (
        cq.Workplane("XY", origin=(x, y, z))
        .rect(w, d)
        .extrude(h)
        .edges("|Z")
        .fillet(r)
        .val()
    )


def sides_chamfer(s, d):
    return cq.Workplane(obj=s).faces("<X or >X").edges().chamfer(d).val()


def base(original: cq.Solid, rail_z: float) -> cq.Solid:
    # Keep all original material, including the non-symmetric feet and pilots.
    # End extensions merge at the tangent of the R3 rail ends.
    outer = POST_X + FRAME_T / 2
    inner = POST_X - FRAME_T / 2
    wing = pad((outer + 42) / 2, 0, outer - 42, 109, rail_z - RAIL_T, RAIL_T, 4.5)
    wing = wing.cut(
        pad((inner + 29) / 2, 0, inner - 29, 79, rail_z - RAIL_T - 1, RAIL_T + 2, 6)
    )
    wing = wing.intersect(box(49.5 + 30, 0, rail_z - RAIL_T - 1, 60, 120, RAIL_T + 2))
    s = original.fuse(wing, wing.mirror("YZ")).clean()
    return one(
        s.cut(
            *[
                cyl(x, y, rail_z - RAIL_T - 1, RAIL_T + 2)
                for x in (-POST_X, POST_X)
                for y in BOTTOM_Y
            ]
        )
    )


def frame(rail_z: float) -> cq.Solid:
    # YZ profile of one side. Print on the large flat outward face.
    h = FRAME_H
    tip = FRONT + 1

    def profile(points, r, extra=0):
        w = (
            cq.Workplane("YZ", origin=(POST_X - FRAME_T / 2 - extra, 0, rail_z))
            .polyline(points)
            .close()
            .extrude(FRAME_T + 2 * extra)
        )
        return (w.edges("|X").fillet(r) if r else w).val()

    main = profile([(-54.5, 0), (54.5, 0), (54.5, h), (tip, h), (tip, h - 22)], 3.25)
    win = profile([(-36, 11), (35, 11), (35, h - 11), (-36, h - 11)], 8, 1)
    front = profile(
        [(-57, 15), (-57, h - 11), (tip + 17, h - 11), (tip + 17, h - 23)], 4, 1
    )
    s = sides_chamfer(one(main.cut(win, front)), 0.85)
    tools = []
    for lower, rows in [(True, BOTTOM_Y), (False, TOP_Y)]:
        for y in rows:
            z0 = rail_z if lower else rail_z + h
            b = z0 - 1 if lower else z0 - DEPTH
            nut = z0 + SEAT if lower else z0 - SEAT - NUT_HIGH
            tools.extend(
                [
                    cyl(POST_X, y, b, DEPTH + 1),
                    box(POST_X, y, nut, FRAME_T + 2, NUT_AF_GAP, NUT_HIGH),
                ]
            )
    return one(s.cut(*tools))


def deck(rail_z: float, *, vents: bool) -> cq.Solid:
    z = rail_z + FRAME_H
    s = pad(0, (FRONT + REAR) / 2, WIDTH, LENGTH, z, DECK_T, 9)
    s = cq.Workplane(obj=s).faces(">Z or <Z").edges().chamfer(0.75).val()
    holes = [cyl(x, y, z - 1, DECK_T + 2) for x in (-POST_X, POST_X) for y in TOP_Y]
    if vents:
        # Openings above the Jetson. Small forward chevron recessed into the top.
        for i in range(-3, 4):
            holes.append(
                cq.Workplane("XY", origin=(i * 12, 0, z - 1))
                .slot2D(70 - abs(i) * 4, 6, 90)
                .extrude(DECK_T + 2)
                .val()
            )
        mark = (
            cq.Workplane("XY", origin=(0, FRONT + 16, z + DECK_T - 0.8))
            .polyline([(0, -5.5), (10, 2.5), (10, 6), (0, -2.0), (-10, 6), (-10, 2.5)])
            .close()
            .extrude(1.8)
            .val()
        )
        holes.append(mark)
    return one(s.cut(*holes))


def print_pose(name: str, s: cq.Solid) -> cq.Solid:
    if name == "Base":
        s = s.rotate((0, 0, 0), (1, 0, 0), 180)
    elif name in ("Left", "Right"):
        s = s.rotate((0, 0, 0), (0, 1, 0), 90 if name == "Left" else -90)
    s = s.copy(mesh=False)
    b = s.BoundingBox()
    return s.translate((-(b.xmin + b.xmax) / 2, -(b.ymin + b.ymax) / 2, -b.zmin))


def stl(s: cq.Solid, p: Path) -> None:
    s.exportStl(str(p), tolerance=0.015, angularTolerance=0.10, relative=False)


def main() -> None:
    original = load_base()
    rail_z = original.BoundingBox().zmax
    for folder in ("cad/parts", "print", "optional"):
        (OUT / folder).mkdir(parents=True, exist_ok=True)

    left = frame(rail_z)
    parts = {
        "Base": base(original, rail_z),
        "Left": left,
        "Right": one(left.mirror("YZ")),
        "Deck": deck(rail_z, vents=True),
    }
    colors = {
        "Base": "#374250",
        "Left": "#17645f",
        "Right": "#17645f",
        "Deck": "#bec9d2",
    }
    assembly = cq.Assembly(name="Go2X_Forward_180x200x100")
    for name, solid in parts.items():
        cq.exporters.export(solid, str(OUT / "cad/parts" / f"{name}.step"))
        stl(print_pose(name, solid), OUT / "print" / f"{name}.stl")
        rgb = bytes.fromhex(colors[name][1:])
        assembly.add(
            solid, name=name, color=cq.Color(*[channel / 255 for channel in rgb])
        )

    path = OUT / "cad/Go2X_Forward.step"
    assembly.export(str(path), mode="default")
    # The plain deck replaces the vented deck in the same assembly.
    plain = deck(rail_z, vents=False)
    cq.exporters.export(plain, str(OUT / "optional/Deck_Plain.step"))
    stl(print_pose("Deck", plain), OUT / "optional/Deck_Plain.stl")

    for panel in (parts["Base"], parts["Deck"]):
        for side in (parts["Left"], parts["Right"]):
            assert panel.intersect(side).Volume() < 0.0001
            assert panel.distance(side) < 0.00001
    reopened = cq.importers.importStep(str(path)).val()
    assert reopened.isValid() and len(reopened.Solids()) == 4
    assert original.cut(parts["Base"]).Volume() < 0.0001
    print(f"Verified the forward platform and mating surfaces in {OUT}")


if __name__ == "__main__":
    main()
