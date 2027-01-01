#!/usr/bin/env python3
"""Linear static FEA of the bracket with Gmsh + CalculiX.
Usage: GMSH=/path/gmsh CCX=/path/ccx python3 run_fea.py   (needs numpy)
"""
import os, subprocess, json, tempfile, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
STEP = os.path.join(HERE, "..", "..", "exports", "NEMA17_Mounting_Bracket.step")
GMSH, CCX = os.environ.get("GMSH", "gmsh"), os.environ.get("CCX", "ccx")
E, NU = 68900.0, 0.33                      # MPa, 6061-T6
TORQUE, PULLEY_R, FACTOR = 590.0, 12.732/2, 2.0   # N.mm, mm (GT2 20T), load factor
BELT = FACTOR*TORQUE/PULLEY_R              # N
WEIGHT = FACTOR*0.39*9.81                  # N
PULLEY_PT, CG_PT = np.array([0., -15, 30]), np.array([0., 24, 30])
CASES = {"LC1_belt_+X": (1,0,0), "LC2_belt_+Z": (0,0,1), "LC3_belt_-Z": (0,0,-1)}
SLOTS = [(x, y) for x in (-32, 32) for y in (8, 34)]
WASHER_R = 4.5

def mesh(h, work):
    geo, msh = os.path.join(work, "m.geo"), os.path.join(work, "m.msh")
    open(geo, "w").write('SetFactory("OpenCASCADE");\nMerge "%s";\n'
        'Mesh.MeshSizeMax=%g; Mesh.MeshSizeFromCurvature=24; Mesh.MeshSizeMin=%g;\n'
        'Mesh.ElementOrder=2; Mesh.HighOrderOptimize=2; Mesh.MshFileVersion=2.2;\n'
        % (os.path.abspath(STEP), h, h/3))
    subprocess.run([GMSH, geo, "-3", "-o", msh], check=True, stdout=subprocess.DEVNULL)
    L = open(msh).read().split("\n")
    i = L.index("$Nodes"); n = int(L[i+1])
    nodes = {int(p[0]): np.array(p[1:], float) for p in (l.split() for l in L[i+2:i+2+n])}
    i = L.index("$Elements"); ne = int(L[i+1]); tets = []
    for l in L[i+2:i+2+ne]:
        p = l.split()
        if p[1] == "11":
            c = [int(v) for v in p[3+int(p[2]):]]
            tets.append(c[:8] + [c[9], c[8]])     # Gmsh -> Abaqus/CalculiX order
    used = sorted({v for t in tets for v in t})
    return {k: nodes[k] for k in used}, tets

def distribute(pts, F, M, rc):
    """Least-norm nodal forces with resultant F and moment M about rc (RBE3-like)."""
    r = pts - rc
    r0 = r - r.mean(0)
    I = sum(np.dot(v, v)*np.eye(3) - np.outer(v, v) for v in r0)
    M0 = M - np.cross(r.mean(0), F)
    w = np.linalg.solve(I, M0)
    return F/len(pts) + np.cross(w, r0)

def solve(h):
    work = tempfile.mkdtemp()
    nodes, tets = mesh(h, work)
    ids = np.array(list(nodes)); X = np.array([nodes[i] for i in ids])
    fixed = np.zeros(len(ids), bool)
    for sx, sy in SLOTS:
        fixed |= (abs(X[:,2]) < 1e-5) & (np.hypot(X[:,0]-sx, X[:,1]-sy) <= WASHER_R)
    load = np.zeros(len(ids), bool)
    for hx in (-15.5, 15.5):
        for hz in (14.5, 45.5):
            load |= abs(np.hypot(X[:,0]-hx, X[:,2]-hz) - 1.8) < 1e-3
    load &= (X[:,1] < 1e-5) & (X[:,1] > -4-1e-5)
    rc = np.array([0., -2, 30])
    with open(os.path.join(work, "job.inp"), "w") as f:
        f.write("*NODE, NSET=ALL\n")
        for i, x in zip(ids, X): f.write("%d,%.8f,%.8f,%.8f\n" % (i, *x))
        f.write("*ELEMENT, TYPE=C3D10, ELSET=EALL\n")
        for k, t in enumerate(tets, 1): f.write("%d,%s\n" % (k, ",".join(map(str, t))))
        f.write("*NSET, NSET=FIX\n" + "".join("%d,\n" % i for i in ids[fixed]))
        f.write("*MATERIAL, NAME=AL\n*ELASTIC\n%g,%g\n*SOLID SECTION, ELSET=EALL, MATERIAL=AL\n" % (E, NU))
        f.write("*BOUNDARY\nFIX,1,3\n")
        for name, d in CASES.items():
            Fb = BELT*np.array(d, float); Fw = np.array([0, 0, -WEIGHT])
            F = Fb + Fw
            M = (np.cross(PULLEY_PT-rc, Fb) + np.cross(CG_PT-rc, Fw) + np.array([0, FACTOR*TORQUE, 0]))
            q = distribute(X[load], F, M, rc)
            assert np.allclose(q.sum(0), F) and np.allclose(np.cross(X[load]-rc, q).sum(0), M)
            f.write("*STEP\n*STATIC\n*CLOAD, OP=NEW\n")
            for i, v in zip(ids[load], q):
                for c in range(3): f.write("%d,%d,%.8g\n" % (i, c+1, v[c]))
            f.write("*NODE FILE\nU\n*EL FILE\nS\n*END STEP\n")
    subprocess.run([CCX, "job"], cwd=work, check=True, stdout=subprocess.DEVNULL)
    # parse .frd
    res, cur = {"DISP": [], "STRESS": []}, None
    for line in open(os.path.join(work, "job.frd")):
        if line.startswith(" -4"):
            key = line.split()[1]; cur = None
            if key in res: cur = {}; res[key].append(cur)
        elif line.startswith(" -1") and cur is not None:
            cur[int(line[3:13])] = [float(line[13+12*j:25+12*j]) for j in range((len(line.rstrip("\n"))-13)//12)]
        elif line.startswith(" -3"):
            cur = None
    far = np.ones(len(ids), bool)
    for sx, sy in SLOTS: far &= np.hypot(X[:,0]-sx, X[:,1]-sy) > 7.0
    out = {"mesh_size_mm": h, "nodes": len(ids), "elements": len(tets), "cases": {}}
    for k, name in enumerate(CASES):
        U = np.array([res["DISP"][k][i] for i in ids])
        S = np.array([res["STRESS"][k][i] for i in ids])     # xx yy zz xy yz zx
        xx,yy,zz,xy,yz,zx = S.T
        vm = np.sqrt(0.5*((xx-yy)**2+(yy-zz)**2+(zz-xx)**2)+3*(xy**2+yz**2+zx**2))
        r = X[load]-rc
        A = np.zeros((3*len(r), 6))
        for j, v in enumerate(r):
            A[3*j:3*j+3,:3] = np.eye(3)
            A[3*j:3*j+3,3:] = -np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]])
        q = np.linalg.lstsq(A, U[load].ravel(), rcond=None)[0]
        up = q[:3] + np.cross(q[3:], PULLEY_PT-rc)
        jm = np.where(far)[0][vm[far].argmax()]
        ja = vm.argmax()
        out["cases"][name] = {"peak_location_xyz_mm": [round(float(v),1) for v in X[ja]],
            "max_disp_mm": float(np.linalg.norm(U,axis=1).max()),
            "pulley_point_disp_mm": float(np.linalg.norm(up)),
            "max_vm_all_MPa": float(vm.max()), "max_vm_away_from_supports_MPa": float(vm[jm]),
            "away_location_xyz_mm": [round(float(v),1) for v in X[jm]]}
    return out

if __name__ == "__main__":
    import sys
    sizes = [float(a) for a in sys.argv[1:]] or [3.5, 2.5, 2.0]
    runs = [solve(h) for h in sizes]
    data = {"E_MPa": E, "nu": NU, "belt_force_N": BELT, "torque_Nmm": FACTOR*TORQUE,
            "weight_N": WEIGHT, "runs": runs}
    json.dump(data, open(os.path.join(HERE, "fea_results.json"), "w"), indent=2)
    print(json.dumps(data, indent=1))
