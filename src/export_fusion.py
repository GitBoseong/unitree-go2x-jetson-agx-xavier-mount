"""Fusion script. Run the staged copy next to job.json and blank.step.

The CadQuery generator's --fusion-job option prepares these files. Run this
script with Autodesk Fusion's Scripts and Add-Ins command or --script.
It never saves to a cloud project. The local F3D has an imported frame and
two named, editable, four-circle through-cut features.
"""

import json
import math
import traceback
from pathlib import Path

import adsk.core
import adsk.fusion


def body_component(design):
    bodies = [
        (c, c.bRepBodies.item(i))
        for c in design.allComponents
        for i in range(c.bRepBodies.count)
    ]
    if len(bodies) != 1:
        raise RuntimeError(f"Expected one frame body, found {len(bodies)}")
    return bodies[0]


def body_volume(body):
    accuracy = adsk.fusion.CalculationAccuracy.HighCalculationAccuracy
    return 1000 * body.getPhysicalProperties(accuracy).volume


def add_holes(component, design, plane, axes, name, diameter):
    value = adsk.core.ValueInput.createByString
    design.userParameters.add(
        name, value(f"{diameter} mm"), "mm", "Drill pilot diameter"
    )
    sketch = component.sketches.add(plane)
    sketch.name = name + " positions"
    for x, y, _low, _high in axes:
        center = adsk.core.Point3D.create(x / 10, y / 10, 0)
        circle = sketch.sketchCurves.sketchCircles.addByCenterRadius(
            center, diameter / 20
        )
        circle.centerSketchPoint.isFixed = True
        label = adsk.core.Point3D.create(center.x + 0.4, center.y + 0.4, 0)
        sketch.sketchDimensions.addDiameterDimension(
            circle, label
        ).parameter.expression = name
    profiles = adsk.core.ObjectCollection.create()
    for profile in sketch.profiles:
        profiles.add(profile)
    if profiles.count != 4:
        raise ValueError("Expected four pilot circles in the sketch")
    extrudes = component.features.extrudeFeatures
    cut = extrudes.createInput(
        profiles, adsk.fusion.FeatureOperations.CutFeatureOperation
    )
    cut.participantBodies = [component.bRepBodies.item(0)]
    cut.setOneSideExtent(
        adsk.fusion.ThroughAllExtentDefinition.create(),
        adsk.fusion.ExtentDirections.NegativeExtentDirection,
    )
    feature = extrudes.add(cut)
    feature.name = name + " - 4 through holes"
    sketch.isLightBulbOn = False


def verify_volume(design, target):
    component, body = body_component(design)
    actual = body_volume(body)
    if abs(actual - target) > 0.45:
        raise RuntimeError(f"Fusion volume {actual:.4f}, expected {target:.4f} mm3")
    if component.features.extrudeFeatures.count < 2:
        raise RuntimeError("Missing the two editable hole features")
    return actual


def run(context):
    folder = Path(__file__).resolve().parent
    status = folder / "fusion_result.txt"
    documents = []
    try:
        app = adsk.core.Application.get()
        job = json.loads((folder / "job.json").read_text(encoding="utf8"))
        manager = app.importManager
        doc = manager.importToNewDocument(
            manager.createSTEPImportOptions(str(folder / "blank.step"))
        )
        documents.append(doc)
        design = adsk.fusion.Design.cast(app.activeProduct)
        design.designType = adsk.fusion.DesignTypes.ParametricDesignType
        comp, body = body_component(design)
        bb = body.boundingBox
        (folder / "coordinates.txt").write_text(
            str([bb.minPoint.asArray(), bb.maxPoint.asArray(), comp.name]),
            encoding="utf8",
        )
        body.name = "Go2-X - P2972 V2.1"
        planes = comp.constructionPlanes
        definition = planes.createInput()
        definition.setByOffset(
            comp.xYConstructionPlane,
            adsk.core.ValueInput.createByString(f"{job['top']} mm"),
        )
        plane = planes.add(definition)
        plane.name = "Upper seating plane"
        plane.isLightBulbOn = False
        groups = [("Go2Pilot", job["holes"][:4]), ("JetsonPilot", job["holes"][4:])]
        for name, axes in groups:
            add_holes(comp, design, plane, axes, name, job["pilot"])
        verify_volume(design, job["volume"])
        archive = folder / (job["name"] + ".f3d")
        if not design.exportManager.execute(
            design.exportManager.createFusionArchiveExportOptions(str(archive))
        ):
            raise RuntimeError("Local F3D export failed")
        reopened = manager.importToNewDocument(
            manager.createFusionArchiveImportOptions(str(archive))
        )
        documents.append(reopened)
        imported = adsk.fusion.Design.cast(app.activeProduct)
        actual = verify_volume(imported, job["volume"])
        # Portable B-rep of the reopened archive for external, axis-by-axis QA.
        check_step = imported.exportManager.createSTEPExportOptions(
            str(folder / "fusion_roundtrip_check.step")
        )
        if not imported.exportManager.execute(check_step):
            raise RuntimeError("Could not export the reopened archive for validation")
        # Prove that each diameter actually controls its four cuts after reopening.
        for name, axes in groups:
            param = imported.userParameters.itemByName(name)
            param.expression = "3.0 mm"
            imported.computeAll()
            delta = (
                math.pi
                * (3.0**2 - job["pilot"] ** 2)
                / 4
                * sum(high - low for x, y, low, high in axes)
            )
            verify_volume(imported, actual - delta)
            param.expression = f"{job['pilot']} mm"
            imported.computeAll()
        verify_volume(imported, actual)
        status.write_text(
            f"OK: reopened F3D; two editable hole groups; {actual:.4f} mm3",
            encoding="utf8",
        )
    except Exception:  # noqa: BLE001 - report native API failures from the Fusion host
        status.write_text(traceback.format_exc(), encoding="utf8")
    finally:
        for doc in reversed(documents):
            doc.close(False)
