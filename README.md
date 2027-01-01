<picture>
  <source media="(max-width: 600px)" srcset="assets/readme/hero-narrow.svg">
  <img src="assets/readme/hero-wide.svg" width="100%" alt="NEMA 17 motor mounting bracket: parametric CAD, drawing, calculations and FEA. Preliminary, not manufactured.">
</picture>

# NEMA 17 Stepper Motor Mounting Bracket

> [!WARNING]
> A mechanical design exercise for a proposed compact motion-control assembly. It was **not manufactured or deployed**, and has had no physical load or vibration testing.

<img src="https://img.shields.io/badge/CAD-FreeCAD%2026.3-173A63?style=flat-square&logo=freecad&logoColor=white" alt="CAD: FreeCAD 26.3"> <img src="https://img.shields.io/badge/material-6061--T6-5C6B80?style=flat-square" alt="material: 6061-T6"> <img src="https://img.shields.io/badge/analysis-CalculiX%20FEA-B5402A?style=flat-square" alt="analysis: CalculiX FEA"> <img src="https://img.shields.io/badge/stage-preliminary%20design-8A6D3B?style=flat-square" alt="stage: preliminary design">

<table>
<tr>
<td width="55%"><img src="docs/render_isometric.png" width="100%" alt="Isometric render of the L-shaped gusseted bracket"></td>
<td width="45%" valign="top">

**An L-shaped, gusseted aluminium bracket**, modelled parametrically, to practise taking a real electromechanical part from its datasheet to a documented mechanical interface.

**Deliverables**

- [Drawing (PDF)](drawings/NEMA17_Mounting_Bracket_Drawing.pdf)
- [STEP](exports/NEMA17_Mounting_Bracket.step) and [STL](exports/NEMA17_Mounting_Bracket.stl)
- [FreeCAD model](freecad/NEMA17_Mounting_Bracket.FCStd)
- [Calculations](calculations/Design_Calculations.pdf)
- [Manufacturing notes](docs/Manufacturing_Notes.md)

</td>
</tr>
</table>

## Design brief

**Intended application:** a compact linear positioning stage in a laboratory fixture.

```mermaid
flowchart LR
    M["NEMA 17 motor"] --> C["Flexible coupler"] --> L["Separately supported<br/>leadscrew"]
    B["This bracket"] -. holds .-> M
```

**Requirements:** locate the motor on its pilot, hold it with four M3 screws, fix to a frame with four M4 screws with adjustment, keep screws accessible with the motor fitted, and be millable from aluminium.

**Reference motor:** STEPPERONLINE 17HS19-2004S1 ([manufacturer drawing](https://files.omc-stepperonline.com/17HS19-2004S1_Full_Datasheet.pdf)). Sourced values and interpretations are in [reference/SOURCES.md](reference/SOURCES.md).

> [!CAUTION]
> **Do not mount a belt pulley directly and drive it at full torque.** The drawing's 21 N note (read as the radial limit) is well below the roughly 93 N belt force possible with a 20-tooth GT2 pulley.

## Dimensions

Design choices, in millimetres.

| Feature | Value |
|:--|:--|
| Base W × D × T | 76 × 50 × 5 |
| Motor plate W × H × T (H from base underside) | 52 × 52 × 4 |
| Shaft axis height | 30 |
| Motor holes | 4 × Ø3.6 on 31 × 31 |
| Pilot bore | Ø22.2 |
| Base slots | 4 × 4.5 × 10 on 64 × 26, front pair 8 from motor face |
| Gussets | 4 thick, 28 run, 30 rise |
| Radius and chamfers | R3, C2, C3 |

### Mounting interface

The motor face bears on datum A with its body over the base. The Ø22 pilot enters the Ø22.2 bore. M3 × 8 screws pass from the shaft side into the motor (3.5 mm engagement). The slots allow ±2.75 mm of travel along the motor axis.

<a href="drawings/NEMA17_Mounting_Bracket_Drawing.pdf"><img src="drawings/NEMA17_Mounting_Bracket_Drawing.svg" width="100%" alt="Engineering drawing of the NEMA 17 bracket"></a>

## Analysis

With a load factor of 2 (185 N, 1.18 N·m), the CalculiX model on the finest mesh (2 mm) gives about **0.022 mm** displacement at the load point and about **30 MPa** von Mises stress away from the supports.

<p align="center"><img src="assets/readme/mesh-study.svg" width="720" alt="Mesh study: peak stress 68.9, 125.8 and 129.6 MPa; away from supports 26.4, 28.5 and 30.3 MPa for 3.5, 2.5 and 2 mm meshes"></p>

Peak stresses at the idealised clamps depend on the mesh. **These results are not physical validation.** Data: [fea_results.json](calculations/fea/fea_results.json).

## Material and manufacture

**6061-T6:** good strength-to-weight, machines and anodises well, reasonable corrosion resistance. 6082-T6 is a suitable alternative where easier to buy. The proposed route is CNC milling: see the [manufacturing notes](docs/Manufacturing_Notes.md).

## Working with the model

Open `freecad/NEMA17_Mounting_Bracket.FCStd`, edit values in the `Params` spreadsheet and recompute.

To rebuild, run `freecad/NEMA17_Mounting_Bracket.FCMacro` from Macro → Macros. **It overwrites the FCStd, STEP and STL**, so keep a copy of manual edits. Values typed in the macro take priority.

Spreadsheet changes do not update exports, drawing, calculations or FEA. Rerun:

```sh
freecadcmd tools/verify_model.py
freecadcmd tools/make_drawing.py      # SVG; convert to PDF, e.g. with cairosvg
python3 calculations/fea/run_fea.py   # needs gmsh, ccx, numpy
python3 tools/make_calcs.py           # needs reportlab
```

The verification script assumes the default shaft height, and some calculation text is written for default dimensions. Review both after changes.

```text
freecad/        model and macro
exports/        STEP, STL
drawings/       PDF, SVG
calculations/   PDF, CSV, FEA
reference/      sources
docs/           manufacturing notes, render
tools/          scripts
```

## Open items

| Area | Limitation |
|:--|:--|
| Deflection | Idealised clamps; frame, screws and contact ignored |
| Vibration | No modal or vibration test; resonance with step rates is possible |
| Heating | Motor may run hot (datasheet rise up to 80 °C); effect on alignment untested |
| Screw loosening | Preloads are assumed; consider thread locking |
| Tolerances | Arithmetic worst-case hole stack slightly exceeds screw clearance |
| Machining | Gusset corners are sharp in CAD and need a tool radius |
| Testing | Fit, load and vibration testing are all still to be done |

**Next:** gusset corner radii · modal analysis · contact and preload FEA · dial-indicator deflection test · matching leadscrew bearing block · open the holes to slots if fit trials show a need.
