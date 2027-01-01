#!/usr/bin/env python3
"""Build Design_Calculations.pdf and Design_Parameters.csv (needs reportlab)."""
import os, re, csv, json, math
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C = os.path.join(ROOT, "calculations")

# parameters CSV: design values are read from the macro so they cannot drift
src = open(os.path.join(ROOT, "freecad", "NEMA17_Mounting_Bracket.FCMacro"), encoding="utf-8").read()
rows = re.findall(r'\("(\w+)", ([\d.]+), "([^"]+)", "([^"]+)"\)', src)
motor = [("holding_torque", 0.59, "N.m", "Motor drawing"), ("shaft_d", 5, "mm", "Motor drawing (0/-0.012)"),
         ("shaft_len", 24, "mm", "Motor drawing (+/-1)"), ("pilot_boss_d", 22, "mm", "Motor drawing (0/-0.05)"),
         ("pilot_boss_h", 2, "mm", "Motor drawing"), ("thread_depth_min", 4.5, "mm", "Motor drawing"),
         ("motor_mass", 0.39, "kg", "Distributor listing; not from drawing"),
         ("shaft_note_load", 21, "N", "Drawing note at 20 mm; meaning interpreted as radial limit")]
with open(os.path.join(C, "Design_Parameters.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["parameter", "value", "unit", "source", "description"])
    for a, v, s, d in rows: w.writerow([a, v, "mm", s, d])
    for a, v, u, s in motor: w.writerow([a, v, u, s, "Reference motor 17HS19-2004S1"])

FD = "/usr/share/fonts/truetype/dejavu/"
pdfmetrics.registerFont(TTFont("D", FD + "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DB", FD + "DejaVuSans-Bold.ttf"))
pdfmetrics.registerFontFamily("D", normal="D", bold="DB", italic="D", boldItalic="DB")
st = getSampleStyleSheet()
for s in st.byName.values():
    s.fontName = "DB" if s.name.startswith(("Head", "Title")) else "D"
story = []
def H(t): story.append(Paragraph(t, st["Heading2"]))
def p(*t):
    for x in t: story.append(Paragraph(x, st["BodyText"]))
def table(data, widths):
    cells = [[Paragraph(str(c), st["BodyText"]) for c in r] for r in data]
    t = Table(cells, colWidths=[w*mm for w in widths], repeatRows=1)
    t.setStyle(TableStyle([("GRID", (0,0), (-1,-1), 0.4, colors.grey), ("VALIGN", (0,0), (-1,-1), "TOP"),
                           ("BACKGROUND", (0,0), (-1,0), colors.lightgrey)]))
    story.extend([t, Spacer(1, 6)])

T, r = 0.59, 12.732/2/1000
F = T/r
rb = 15.5*math.sqrt(2)
story.append(Paragraph("NEMA 17 Bracket – Design Calculations (preliminary)", st["Title"]))
p("Reference motor: STEPPERONLINE 17HS19-2004S1. These are simplified estimates, not a complete structural analysis. Nothing has been physically tested.")

H("1. Mounting geometry")
table([["Item", "Calculation", "Result"],
 ["Screw circle radius", "15.5 × √2", "%.2f mm" % rb],
 ["Screw hole radial clearance", "(3.6 − 3.0)/2", "0.30 mm"],
 ["Ligament, pilot bore to screw hole", "%.2f − 11.1 − 1.8" % rb, "%.2f mm" % (rb-12.9)],
 ["Screw centre to face side / top edge", "26 − 15.5 / 52 − 45.5", "10.5 / 6.5 mm (≥ 2d)"],
 ["Slot centre to base side edge", "38 − 32", "6 mm (1.5d, M4)"],
 ["Material beside slot", "38 − 32 − 2.25", "3.75 mm"],
 ["Material at slot ends, front / rear", "(8 − 5 + 4) / (46 − 39)", "7 / 7 mm"],
 ["Motor to gusset gap", "22 − 42.3/2", "0.85 mm per side"],
 ["Motor underside to base / fillet top", "30 − 21.15 − 5 ; −3", "3.85 / 0.85 mm"],
 ["M3 × 8 thread engagement", "8 − 4 − 0.5", "3.5 mm (depth ≥ 4.5)"]], [65, 55, 50])
p("<b>Tolerance check.</b> Motor spacing ±0.2 gives up to 0.14 mm radial position error per hole and bracket spacing ±0.1 up to 0.07 mm. The pilot fit (21.95–22.00 in 22.20–22.25) allows up to 0.15 mm offset. The arithmetic worst case, 0.36 mm, slightly exceeds the 0.30 mm clearance; the root-sum-square value, 0.22 mm, is within it. Check the fit on the real parts.")

H("2. Loads")
p("Tangential force from holding torque, F = T / r, using a GT2 20-tooth pulley (pitch radius 6.366 mm) as the severe case: F = 0.59 / 0.006366 = <b>%.1f N</b>." % F,
  "With a load factor of 2: radial force %.0f N at 15 mm ahead of the mounting face, torque 1.18 N·m, weight 2 × 0.39 × 9.81 = 7.7 N at 24 mm behind the face." % (2*F),
  "<b>Shaft limit.</b> The motor drawing notes 21 N at 20 mm, read here as the radial limit (similar NEMA 17 motors quote 28 N at 20 mm). A directly mounted pulley at full torque would exceed it. The intended drive is a flexible coupler to a separately supported leadscrew. The 185 N case is kept only as a conservative bracket load.")

H("3. Screwed joints (preloads are assumptions)")
table([["Joint", "Estimate", "Conclusion"],
 ["Torque reaction per motor screw", "0.59 / (4 × %.5f) = %.1f N" % (rb/1000, T/(4*rb/1000)), "Small"],
 ["Motor face friction, 4 × M3", "800 N preload each, μ 0.2: 640 N", "Exceeds 185 N; about 0.5 N·m tightening torque"],
 ["Base friction, 4 × M4", "1500 N preload each, μ 0.2: 1200 N", "Exceeds 185 N"],
 ["Base uplift, sideways load", "(185×0.030 + 1.18)/0.064 = 105 N per side", "≈ 53 N per screw"],
 ["Base uplift, vertical load", "185 × 0.036 / 0.026 = 256 N per row", "≈ 128 N per screw"]], [55, 70, 45])

H("4. Face plate hand estimate (gussets ignored)")
I = 52*4**3/12.0; M = 2*F*13; th = M*25/(68900*I)
p("Moment about the inner corner M = F × 13 mm = %.2f N·m." % (M/1000),
  "Bending stress σ = 6M/(b t²) = 6 × %.0f / (52 × 4²) = <b>%.1f MPa</b>." % (M, 6*M/(52*16)),
  "I = b t³/12 = %.0f mm⁴; rotation θ = M L/(E I), L = 25 mm: %.4f rad; displacement at the load ≈ θ × 13 = <b>%.3f mm</b>." % (I, th, th*13),
  "Typical 6061-T6 yield strength is 276 MPa. Stress concentration and fatigue are not included.")

H("5. Finite element analysis (CalculiX, linear static)")
d = json.load(open(os.path.join(C, "fea", "fea_results.json")))
p("Quadratic tetrahedra (C3D10) meshed with Gmsh from the STEP file. E = 68 900 MPa, ν = 0.33. Bottom-face nodes within 4.5 mm of each slot centre are fully fixed (no contact or preload). Loads are spread over the four motor-hole surfaces with the same resultant force and moment as the loads above. LC1: force +X; LC2: +Z; LC3: −Z; each with torque and weight.")
data = [["Mesh / nodes", "Case", "Disp. at load point (mm)", "σvM away from supports (MPa)", "σvM peak (MPa)"]]
for run in d["runs"]:
    for n, c in run["cases"].items():
        data.append(["%g mm / %d" % (run["mesh_size_mm"], run["nodes"]), n.split("_")[0], "%.4f" % c["pulley_point_disp_mm"],
                     "%.1f" % c["max_vm_away_from_supports_MPa"], "%.0f" % c["max_vm_all_MPa"]])
table(data, [40, 18, 37, 45, 30])
p("Displacement changes little with refinement. Peak stress sits at the edge of the clamped patches and grows as the mesh is refined: it is a modelling singularity, not a design stress. The value 'away from supports' (more than 7 mm from a slot centre) is at the sharp gusset-to-face-plate corner and also creeps upward, so treat it as indicative.")

H("6. Mass, thermal expansion and vibration")
p("Mass = 29 621 mm³ × 2.70 g/cm³ ≈ <b>80 g</b>.",
  "Expansion over 31 mm for a 50 K rise: 23.6×10⁻⁶ × 50 × 31 ≈ 0.037 mm.",
  "First natural frequency: a single-mass estimate with stiffness of roughly 4×10⁶ N/m and 0.39 kg gives a few hundred hertz (about 500 Hz). No modal analysis was done, and the frame's flexibility will lower it. Step rates or their harmonics may excite it.")
SimpleDocTemplate(os.path.join(C, "Design_Calculations.pdf"), title="NEMA17 bracket calculations").build(story)
print("ok")
