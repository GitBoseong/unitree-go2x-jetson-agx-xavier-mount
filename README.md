# Jetson AGX Xavier mount for the Unitree Go2-X

**English** · [한국어](README.ko.md)

V2.1 is the final 3D-printable mount for attaching an NVIDIA Jetson AGX Xavier Developer Kit (P2972) to the back of a Unitree Go2-X. The kit sits on its stock feet across two flat rails. The STEP and Fusion files reproduce the builder’s final STL.

![Jetson AGX Xavier installed on the back of a Unitree Go2-X](photos/go2x-jetson-xavier-installed.jpg)

## Model files

| Use | File | Notes |
|---|---|---|
| 3D printing | [Original V2.1 STL](models/go2x_agx_xavier_mount_v2_1.stl) | Import in millimetres at 100% scale. The file is in assembly orientation. In the slicer, place the **flat tops of both rails on the print bed**. |
| CAD assembly and measurement | [V2.1 STEP](models/go2x_agx_xavier_mount_v2_1.step) | One solid in assembly orientation. |
| Editing in Autodesk Fusion | [V2.1 Fusion archive](models/go2x_agx_xavier_mount_v2_1.f3d) | Under **Change Parameters**, `Go2Pilot` and `JetsonPilot` each control the diameter of four holes. |

## Mounting screws

| Connection | Screw | Quantity | Insertion |
|---|---|---:|---|
| Mount to Go2-X | **M3 × 20 mm** | 4 | From above, through the counterbores into the robot |
| Mount to Jetson AGX Xavier | **M3 × 0.5 × 40 mm** | 4 | From below, through the rails and the kit’s stock feet |

These are the screw sizes used in the pictured assembly. Lengths are measured from the underside of the head to the tip. All eight passages are printed as **Ø2.80 mm pilot holes** for drilling after printing. Enlarge only the passage for the screw shank. Preserve the flat bearing surfaces in the Ø7.60 mm Go2-X counterbores.

## Installation

| Go2-X mounting surface | Underside of the mount attached to the Xavier |
|---|---|
| ![Back of the Go2-X before installation](photos/go2x-back-before-installation.jpg) | ![Four screw heads visible on the underside of the Xavier mount](photos/jetson-xavier-mount-underside.jpg) |

1. After printing and drilling the holes, test-fit the empty mount on the robot. At the narrow end, the two holes share one flat contact surface. At the wide end, each hole has its own circular contact surface.
2. Disconnect power from the Xavier and align its stock feet with the rails. The rubber pads touch the flat rails first. Insert **four M3 × 40 mm screws** from below to attach the kit to the mount.
3. Place the assembly on the Go2-X and fasten it from above with **four M3 × 20 mm screws**. Before connecting power, check that all three contact surfaces sit flat and that the ports and cables have clearance.

## Dimensions and verification

| Feature | V2.1 nominal dimension |
|---|---|
| Mount envelope (width × length × height) | 106.00 × 187.14 × 20.15 mm |
| Go2-X trapezoidal hole pattern | 33.9655 mm across the narrow end, 72.0206 mm across the wide end, 175.5383 mm between rows |
| Go2-X contact surfaces | Wide end sits 8.95 mm higher than the narrow end |
| Go2-X counterbores | Ø7.60 mm, depth 11.15 mm at the narrow end and 3.70 mm at the wide end |
| Xavier mounting pattern | 79.00 × 92.00 mm, rail thickness 5.70 mm |

The STEP contains one valid solid. Sampling the CAD and original STL surfaces in both directions gave a maximum observed deviation of approximately **0.034 mm**. The photographs document the physical installation. Load capacity at the Go2-X attachment points and fatigue life under walking vibration have yet to be tested.

## Rebuilding the CAD files

Run the following commands from the repository root with Python 3.12. The generator reads the lower contact outlines from the supplied V2.1 STL and builds the frame and holes in CadQuery. It writes the generated STEP to `build/`. [CadQuery generator](src/generate_mount.py) · [Geometry verification](src/verify_geometry.py)

```shell
python -m pip install -r requirements.txt
python src/generate_mount.py
python src/verify_geometry.py build/go2x_agx_xavier_mount_v2_1.step
```

To rebuild the Fusion archive, run `python src/generate_mount.py --fusion-job build/fusion`. In Autodesk Fusion, open **Scripts and Add-Ins** and run `build/fusion/export_fusion.py`. The script writes an F3D with two editable hole groups to the same folder. [Fusion export script](src/export_fusion.py)

## Go2-X prototypes

Choose one configuration. Both include printable STL files, assembly and part STEP files, a full-scale A4 template, an offline 3D viewer and a CadQuery generator. The original V2.1 files above are unchanged.

| Design | What to print | Mounting interface |
|---|---|---|
| [Forward platform](variants/forward/) · [Drawing](variants/forward/docs/Go2X_Fit.pdf) | Widened base, left and right supports, one deck | Provides a 180 × 200 mm platform above the Xavier rails with 95 mm clearance. Requires the new base. |
| [Open basket](variants/basket/) · [Drawing](variants/basket/docs/Go2X_Basket_Fit.pdf) | One 180 × 200 × 100 mm basket | Uses the four Xavier mounting holes on the existing V2.1 rails. The Xavier cannot share these holes in this configuration. |

The installation photos show the original mount. Both prototypes still need physical fit, cooling, payload and vibration checks. Each design directory includes a Korean assembly guide. Use a separate Python 3.12 environment with CadQuery 2.7.0 to regenerate the prototypes.
