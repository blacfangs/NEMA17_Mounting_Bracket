"""Generate the A2 drawing SVG from the native model (third angle, 2:1).
Run: freecadcmd tools/make_drawing.py   then convert SVG->PDF with cairosvg."""
import os, math
import FreeCAD as App, Part, TechDraw
V = App.Vector
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
N = "NEMA17_Mounting_Bracket"
doc = App.openDocument(os.path.join(ROOT, "freecad", N + ".FCStd"))
shape = doc.getObject("Bracket").Shape
ps = doc.getObject("Params")
P = {a: ps.get(a).Value for a in ("face_t base_t face_w base_w base_d face_top shaft_h hole_pitch hole_d "
     "pilot_d gusset_t gusset_run gusset_rise fillet_r slot_w slot_len slot_px slot_y1 slot_py cham_base cham_top").split()}

# ---- check that the values to be dimensioned match the solid ----
def cyls(axis, d):
    out = set()
    for f in shape.Faces:
        s = f.Surface
        if isinstance(s, Part.Cylinder) and abs(2*s.Radius-d) < 1e-6 and abs(s.Axis[axis]) > 0.99:
            out.add(tuple(round(s.Center[i], 3) for i in range(3) if i != axis))
    return out
bb = shape.BoundBox
H, a = P["shaft_h"], P["hole_pitch"]/2
assert max(abs(bb.XLength-P["base_w"]), abs(bb.YLength-P["base_d"]), abs(bb.ZLength-H-P["face_top"])) < 1e-6
assert cyls(1, P["hole_d"]) == {(x, z) for x in (-a, a) for z in (H-a, H+a)}
assert cyls(1, P["pilot_d"]) == {(0, H)}
c = (P["slot_len"]-P["slot_w"])/2
assert cyls(2, P["slot_w"]) == {(round(x, 3), round(P["slot_y1"]+n*P["slot_py"]+k*c, 3))
    for x in (-P["slot_px"]/2, P["slot_px"]/2) for n in (0, 1) for k in (-1, 1)}
print("drawing values match CAD geometry")

W, HT, S = 594, 420, 2.0
o = ['<svg xmlns="http://www.w3.org/2000/svg" width="%dmm" height="%dmm" viewBox="0 0 %d %d" '
     'font-family="DejaVu Sans, Arial, sans-serif">' % (W, HT, W, HT),
     '<rect width="100%" height="100%" fill="white"/>']

def line(x1, y1, x2, y2, w=0.18, dash=None):
    o.append('<line x1="%.3f" y1="%.3f" x2="%.3f" y2="%.3f" stroke="black" stroke-width="%g"%s/>' %
             (x1, y1, x2, y2, w, ' stroke-dasharray="%s"' % dash if dash else ""))
def text(x, y, s, size=3.5, anchor="middle", rot=0, bold=False):
    s = s.replace("&", "&amp;").replace("<", "&lt;")
    o.append('<text x="%.2f" y="%.2f" font-size="%g" text-anchor="%s"%s%s>%s</text>' %
             (x, y, size, anchor, ' transform="rotate(%g %.2f %.2f)"' % (rot, x, y) if rot else "",
              ' font-weight="bold"' if bold else "", s))
def arrow(x, y, dx, dy):
    n = math.hypot(dx, dy); dx, dy = dx/n, dy/n
    p = [(x, y), (x-3*dx+0.6*dy, y-3*dy-0.6*dx), (x-3*dx-0.6*dy, y-3*dy+0.6*dx)]
    o.append('<polygon points="%s" fill="black"/>' % " ".join("%.3f,%.3f" % q for q in p))

class View:
    def __init__(self, rows, cx, cy, hidden=True, scale=S):
        m = App.Matrix()
        (m.A11, m.A12, m.A13), (m.A21, m.A22, m.A23), (m.A31, m.A32, m.A33) = [tuple(V(*r).normalize()) for r in rows]
        self.m, self.cx, self.cy, self.s = m, cx, cy, scale
        sh = shape.copy(); sh.transformShape(m)
        b = sh.BoundBox
        self.u0, self.v0 = b.Center.x, b.Center.y
        res = TechDraw.projectEx(sh, V(0, 0, 1))
        # projectEx returns V,V1,VN,VO,VI,H,H1,HN,HO,HI
        probe = Part.Compound([r for r in res[:5] if not r.isNull()]).BoundBox
        self.flip = -1 if abs(probe.Center.y + self.v0) < abs(probe.Center.y - self.v0) and abs(self.v0) > 1e-6 else 1
        assert abs(probe.XLength-b.XLength) < 0.05 and abs(probe.YLength-b.YLength) < 0.05
        assert abs(probe.Center.x-self.u0) < 0.05 and abs(self.flip*probe.Center.y-self.v0) < 0.05, (probe.Center, b.Center)
        if hidden:
            for idx in (5, 8):
                self.edges(res[idx], 0.25, "2,1")
        for idx in (0, 1, 3):
            self.edges(res[idx], 0.5 if idx != 1 else 0.25, None)
    def edges(self, comp, w, dash):
        if comp.isNull(): return
        for e in comp.Edges:
            pts = e.discretize(Deflection=0.02)
            d = " ".join("%.3f,%.3f" % self.xy(p.x, self.flip*p.y) for p in pts)
            o.append('<polyline points="%s" fill="none" stroke="black" stroke-width="%g" stroke-linecap="round"%s/>' %
                     (d, w, ' stroke-dasharray="%s"' % dash if dash else ""))
    def xy(self, u, v):
        return (self.cx + self.s*(u-self.u0), self.cy - self.s*(v-self.v0))
    def centre(self, u1, v1, u2, v2):
        line(*self.xy(u1, v1), *self.xy(u2, v2), 0.18, "7,1.2,1.2,1.2")
    def cross(self, u, v, r):
        self.centre(u-r, v, u+r, v); self.centre(u, v-r, u, v+r)
    def hdim(self, p1, p2, y, label):
        (x1, y1), (x2, y2) = self.xy(*p1), self.xy(*p2)
        for x, yy in ((x1, y1), (x2, y2)):
            line(x, yy + (1 if y > yy else -1), x, y + (2 if y > yy else -2))
        line(x1, y, x2, y)
        lo, hi = min(x1, x2), max(x1, x2)
        arrow(lo, y, -1, 0); arrow(hi, y, 1, 0)
        if hi-lo < 14: line(hi, y, hi+12, y); text(hi+7, y-1.2, label)
        else: text((lo+hi)/2, y-1.2, label)
    def vdim(self, p1, p2, x, label):
        (x1, y1), (x2, y2) = self.xy(*p1), self.xy(*p2)
        for xx, y in ((x1, y1), (x2, y2)):
            line(xx + (1 if x > xx else -1), y, x + (2 if x > xx else -2), y)
        line(x, y1, x, y2)
        lo, hi = min(y1, y2), max(y1, y2)
        arrow(x, lo, 0, -1); arrow(x, hi, 0, 1)
        if hi-lo < 14: line(x, lo, x, lo-12); text(x-1.2, lo-7, label, rot=-90)
        else: text(x-1.2, (lo+hi)/2, label, rot=-90)
    def leader(self, u, v, tx, ty, *labels):
        x, y = self.xy(u, v)
        right = tx >= x
        arrow(x, y, x-tx, y-ty)
        line(x, y, tx, ty); line(tx, ty, tx+(3 if right else -3), ty)
        for i, s in enumerate(labels):
            text(tx+(4 if right else -4), ty+1+4.5*i, s, anchor="start" if right else "end")

f = lambda x: "%g" % round(x, 3)
o.append('<rect x="10" y="10" width="574" height="400" fill="none" stroke="black" stroke-width="0.7"/>')
hw, fw = P["base_w"]/2, P["face_w"]/2
Ht = H+P["face_top"]; t, tb, D = P["face_t"], P["base_t"], P["base_d"]; y0, y1 = -t, D-t
px, sy1, sy2 = P["slot_px"]/2, P["slot_y1"], P["slot_y1"]+P["slot_py"]

# ---- FRONT (from -Y) ----
fr = View([(1,0,0), (0,0,1), (0,-1,0)], 170, 268)
for sx in (-a, a):
    for sz in (H-a, H+a): fr.cross(sx, sz, 3.5)
fr.cross(0, H, 14)
L, R = fr.xy(-hw, 0)[0], fr.xy(hw, 0)[0]; top, bot = fr.xy(0, Ht)[1], fr.xy(0, 0)[1]
fr.hdim((-a, H+a), (a, H+a), top-7, f(2*a) + " ±0.1")
fr.hdim((-fw, Ht-P["cham_top"]), (fw, Ht-P["cham_top"]), bot+9, f(2*fw))
fr.hdim((-hw, 0), (hw, 0), bot+17, f(2*hw))
fr.vdim((-a, H-a), (-a, H+a), L-6, f(2*a) + " ±0.1")
fr.vdim((-hw, 0), (-hw, tb), L-15, f(tb))
fr.vdim((hw, 0), (0, H), R+7, f(H) + " ±0.1")
fr.vdim((hw, 0), (fw-P["cham_top"], Ht), R+17, f(Ht))
fr.leader(a+1.27, H+a+1.27, R+24, top-4, "4× Ø%s +0.1/0 THRU" % f(P["hole_d"]), "(M3 clearance)")
fr.leader(P["pilot_d"]/2*0.94, H-P["pilot_d"]/2*0.34, R+24, fr.xy(0, H)[1]+12, "Ø%s +0.05/0 THRU" % f(P["pilot_d"]), "(motor pilot)")
fr.leader(-fw+P["cham_top"]/2, Ht-P["cham_top"]/2, L-10, top-12, "2× C%s" % f(P["cham_top"]))
text(170, bot+28, "FRONT VIEW (motor mounting face, from -Y)", 4, bold=True)

# ---- TOP ----
tv = View([(1,0,0), (0,1,0), (0,0,1)], 170, 118)
for sx in (-px, px):
    for sy in (sy1, sy2):
        tv.centre(sx-4, sy, sx+4, sy); tv.centre(sx, sy-7, sx, sy+7)
tv.centre(0, y0-3, 0, y1+3)
L, R = tv.xy(-hw, 0)[0], tv.xy(hw, 0)[0]; top, bot = tv.xy(0, y1)[1], tv.xy(0, y0)[1]
tv.hdim((-px, sy2), (px, sy2), top-7, f(2*px) + " ±0.2")
gi = fw-P["gusset_t"]
tv.hdim((-gi, 20), (gi, 20), tv.xy(0, 32)[1], f(2*gi))
tv.hdim((gi, 25), (fw, 25), tv.xy(0, 37)[1], f(P["gusset_t"]))
tv.vdim((-hw, y0), (-hw+P["cham_base"], y1), L-15, f(D))
tv.vdim((-hw+P["cham_base"], y0), (-fw, 0), L-6, f(t))
tv.vdim((px, sy1), (px, sy2), R+7, f(P["slot_py"]) + " ±0.2")
tv.vdim((hw, 0), (px, sy1), R+17, f(sy1) + " (FROM A)")
tv.leader(px+1.6, sy2+P["slot_len"]/2-0.7, R+24, top+2, "4× SLOT %s × %s THRU" % (f(P["slot_w"]), f(P["slot_len"])), "(M4)")
tv.leader(hw-P["cham_base"]/2, y0+P["cham_base"]/2, R+24, bot+6, "4× C%s" % f(P["cham_base"]))
text(170, bot+12, "TOP VIEW", 4, bold=True)

# ---- RIGHT (from +X) ----
rv = View([(0,1,0), (0,0,1), (1,0,0)], 395, 268)
rv.centre(y0-3, H, 6, H)
for z in (H-a, H+a): rv.centre(y0-2, z, 2, z)
for sy in (sy1, sy2): rv.centre(sy, -3, sy, tb+3)
L, R = rv.xy(y0, 0)[0], rv.xy(y1, 0)[0]; top, bot = rv.xy(0, Ht)[1], rv.xy(0, 0)[1]
rv.hdim((y0, Ht), (0, Ht), top-7, f(t))
rv.hdim((0, tb+P["gusset_rise"]), (P["gusset_run"], tb), rv.xy(0, 43)[1], f(P["gusset_run"]))
rv.hdim((y0, 0), (y1, 0), bot+9, f(D))
rv.vdim((P["gusset_run"], tb), (0, tb+P["gusset_rise"]), rv.xy(33, 0)[0], f(P["gusset_rise"]))
r = P["fillet_r"]
rv.leader(r*(1-0.707), tb+r*(1-0.707), rv.xy(36, 0)[0], rv.xy(0, 17)[1], "R%s (inner corner," % f(r), "between gussets; hidden)")
x, y = rv.xy(0, Ht-6); text(x+14, y+1, "A", 5, bold=True); line(x, y, x+10, y)
o.append('<rect x="%.2f" y="%.2f" width="8" height="8" fill="none" stroke="black" stroke-width="0.3"/>' % (x+10, y-4))
x, y = rv.xy(y1, 0); line(x, y, x+14, y); text(x+18, y+1.8, "B", 5, bold=True)
o.append('<rect x="%.2f" y="%.2f" width="8" height="8" fill="none" stroke="black" stroke-width="0.3"/>' % (x+14, y-4))
text(395, bot+18, "RIGHT SIDE VIEW (from +X)", 4, bold=True)

# ---- ISOMETRIC ----
View([(1,1,0), (-1,1,2), (1,-1,1)], 460, 112, hidden=False)
text(460, 210, "ISOMETRIC VIEW (2:1, reference only)", 4, bold=True)

notes = ["NOTES",
 "1. All dimensions in millimetres. Do not scale.",
 "2. General tolerances ISO 2768-mK unless stated.",
 "3. Material: aluminium 6061-T6 (alternative 6082-T6).",
 "4. Finish: Ra 1.6 µm on datum faces A and B; Ra 3.2 µm elsewhere.",
 "5. Flatness of A and B 0.1; A perpendicular to B within 0.1.",
 "6. Break unspecified sharp edges 0.2–0.5. Deburr.",
 "7. Optional clear anodise; keep datum faces free of build-up in bores.",
 "8. Motor: STEPPERONLINE 17HS19-2004S1. Screws M3 × 8 + 0.5 washer.",
 "9. Hidden lines omitted from isometric view."]
for i, s in enumerate(notes):
    text(22, 355+5.6*i, s, 3.4, "start", bold=(i == 0))
# title block
x0, ty = 379, 342
o.append('<rect x="%d" y="%d" width="205" height="68" fill="white" stroke="black" stroke-width="0.5"/>' % (x0, ty))
for k in (14, 26, 38, 50): line(x0, ty+k, 584, ty+k, 0.3)
line(x0+102, ty+14, x0+102, ty+50, 0.3)
text(x0+102, ty+9.5, "PRELIMINARY – NOT FOR MANUFACTURING RELEASE", 5, bold=True)
cells = [("TITLE: NEMA 17 MOTOR MOUNTING BRACKET", "DRG NO: NM17-BRK-001", 14),
         ("MATERIAL: AL 6061-T6", "REV: A    DATE: 2026-12-30", 26),
         ("UNITS: mm    SCALE: 2:1", "SHEET: 1 OF 1    SIZE: A2", 38)]
for l, rr, k in cells:
    text(x0+3, ty+k+8, l, 3.4, "start"); text(x0+105, ty+k+8, rr, 3.4, "start")
text(x0+3, ty+61, "THIRD ANGLE PROJECTION", 3.4, "start")
# symbol: end view (circles) left, truncated cone narrow end left
cx, cy = x0+75, ty+59
for rr in (3, 6):
    o.append('<circle cx="%d" cy="%d" r="%d" fill="none" stroke="black" stroke-width="0.35"/>' % (cx, cy, rr))
o.append('<polygon points="%d,%d %d,%d %d,%d %d,%d" fill="none" stroke="black" stroke-width="0.35"/>' %
         (cx+12, cy-3, cx+26, cy-6, cx+26, cy+6, cx+12, cy+3))
line(cx-8, cy, cx+29, cy, 0.18, "5,1,1,1")
o.append("</svg>")
open(os.path.join(ROOT, "drawings", N + "_Drawing.svg"), "w", encoding="utf-8").write("\n".join(o))
print("SVG written")
