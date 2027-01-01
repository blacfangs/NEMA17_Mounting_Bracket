"""Verify the FCStd, STEP and STL. Run: freecadcmd tools/verify_model.py"""
import os, FreeCAD as App, Part, Mesh
V = App.Vector
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
N = "NEMA17_Mounting_Bracket"
doc = App.openDocument(os.path.join(ROOT, "freecad", N + ".FCStd"))
body = doc.getObject("Bracket"); sh = body.Shape
print("native opens; valid", sh.isValid(), "solids", len(sh.Solids), "volume %.1f" % sh.Volume)
bb = sh.BoundBox
print("bbox", round(bb.XLength,3), round(bb.YLength,3), round(bb.ZLength,3))
for o in body.Group:
    if o.TypeId.startswith("Sketcher"):
        print(" sketch", o.Name, "fully constrained:", o.FullyConstrained)
    else:
        print(" feature", o.Name, "state", o.State)
cyl = set()
for f in sh.Faces:
    s = f.Surface
    if isinstance(s, Part.Cylinder):
        a, c = s.Axis, s.Center
        ax = "XYZ"[max(range(3), key=lambda i: abs(a[i]))]
        cc = [round(c[i], 3) if "XYZ"[i] != ax else "-" for i in range(3)]
        cyl.add((ax, round(2*s.Radius, 3), str(cc)))
for c in sorted(cyl): print(" cyl", c)
# STEP
st = Part.read(os.path.join(ROOT, "exports", N + ".step"))
print("STEP valid", st.isValid(), "solids", len(st.Solids), "dV %.6f" % (st.Volume - sh.Volume))
m = Mesh.Mesh(os.path.join(ROOT, "exports", N + ".stl"))
print("STL facets", m.CountFacets, "watertight", m.isSolid(), "non-manifold", m.hasNonManifolds(),
      "self-int", m.hasSelfIntersections(), "volume %.1f" % m.Volume)
# motor envelope interference (max frame 42.3, length 48, pilot 22x2, shaft 5x24)
body_env = Part.makeBox(42.3, 48, 42.3, V(-21.15, 0, 30-21.15))
pilot = Part.makeCylinder(11.0, 2, V(0, -2, 30), V(0, 1, 0))
shaft = Part.makeCylinder(2.5, 24, V(0, -24, 30), V(0, 1, 0))
for nm, e in (("body", body_env), ("pilot", pilot), ("shaft", shaft)):
    print("interference", nm, "%.4f mm^3" % sh.common(e).Volume, "min gap %.3f" % sh.distToShape(e)[0])
# parametric regeneration test (not saved)
ps = doc.getObject("Params")
for alias, val in (("face_t", 5), ("shaft_h", 33), ("base_w", 80), ("hole_pitch", 31.5)):
    cell = ps.getCellFromAlias(alias); old = ps.getContents(cell)
    ps.set(cell, "=%g mm" % val); doc.recompute()
    s2 = body.Shape
    bad = [o.Name for o in doc.Objects if "Invalid" in o.State or "Error" in o.State]
    print("param", alias, val, "valid", s2.isValid(), len(s2.Solids), "vol %.1f" % s2.Volume, bad)
    ps.set(cell, old); doc.recompute()
