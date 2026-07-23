#!/usr/bin/env python3
"""Schematic of the TARGET shape for the shape-fidelity A/B run (Fable, sor_vase).

Target: "a vase, about 60 nm tall" -- a genus-0, curved surface of revolution with the
classic vase silhouette (flared foot, bulbous belly, pinched neck, flared rim). The DNA
realization is routing-limited to ~13 DNAxiS rings (~32 nm), so this schematic shows the
IDEAL 60 nm target and annotates the routable build height.

Profile (matches emit_hemisphere_dnaxis.vase_profile): r(z)=R*(1+amp*cos(2*pi*(z/H-0.25))).
Renders schematic.png (3D surface-of-revolution wireframe + dimensioned side silhouette)
and writes the target surface to target.ply. Pure numpy/matplotlib -- no design deps.
"""
import argparse, math, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def vase_r(z, R, H, amp):
    """Vase radius profile (same law as the emitter)."""
    return R * (1.0 + amp * np.cos(2.0 * math.pi * (z / H - 0.25)))


def vase_mesh(R, H, amp, n_theta=64, n_z=48):
    """Closed-bottom vase surface of revolution mesh. Returns (verts, faces).
    Includes a foot disk (bottom cap) so the vase is a genus-0 container; the rim stays open."""
    thetas = np.linspace(0, 2 * math.pi, n_theta, endpoint=False)
    zs = np.linspace(0.0, H, n_z)
    verts = []
    for z in zs:
        r = vase_r(z, R, H, amp)
        for th in thetas:
            verts.append([r * math.cos(th), r * math.sin(th), z])
    verts = list(verts)
    faces = []
    for i in range(n_z - 1):
        for j in range(n_theta):
            a = i * n_theta + j
            b = i * n_theta + (j + 1) % n_theta
            c = (i + 1) * n_theta + (j + 1) % n_theta
            d = (i + 1) * n_theta + j
            faces.append([a, b, c])
            faces.append([a, c, d])
    # bottom cap (foot): fan from center vertex
    center_idx = len(verts)
    verts.append([0.0, 0.0, 0.0])
    for j in range(n_theta):
        a = j
        b = (j + 1) % n_theta
        faces.append([center_idx, b, a])
    return np.array(verts), faces


def write_ply(path, verts, faces):
    with open(path, "w") as f:
        f.write("ply\nformat ascii 1.0\n")
        f.write(f"element vertex {len(verts)}\n")
        f.write("property float x\nproperty float y\nproperty float z\n")
        f.write(f"element face {len(faces)}\n")
        f.write("property list uchar int vertex_indices\n")
        f.write("end_header\n")
        for v in verts:
            f.write(f"{v[0]:.4f} {v[1]:.4f} {v[2]:.4f}\n")
        for tri in faces:
            f.write(f"3 {tri[0]} {tri[1]} {tri[2]}\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--height", type=float, default=60.0, help="target vase height (nm)")
    ap.add_argument("--aspect", type=float, default=3.2, help="H/R (sets belly/neck scale)")
    ap.add_argument("--amp", type=float, default=0.4, help="belly/neck bulge amplitude")
    ap.add_argument("--build-height", type=float, default=32.0,
                    help="routable DNA build height (nm) to annotate")
    ap.add_argument("--out", type=str, required=True)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    H = args.height
    R = H / args.aspect
    amp = args.amp

    verts, faces = vase_mesh(R, H, amp)
    write_ply(os.path.join(args.out, "target.ply"), verts, faces)

    belly = R * (1 + amp)
    neck = R * (1 - amp)

    fig = plt.figure(figsize=(11, 6.0))
    fig.suptitle("TARGET: vase  ·  ~60 nm tall  ·  genus 0  ·  curved surface of revolution",
                 fontsize=14, weight="bold")

    # --- 3D surface-of-revolution wireframe ---
    ax = fig.add_subplot(1, 2, 1, projection="3d")
    thetas = np.linspace(0, 2 * math.pi, 60)
    for z in np.linspace(0, H, 13):                     # rings (matches ~13 DNAxiS rings)
        r = vase_r(z, R, H, amp)
        ax.plot(r * np.cos(thetas), r * np.sin(thetas), z, color="#7a4fbf", lw=1.0, alpha=0.85)
    zc = np.linspace(0, H, 40)
    rc = vase_r(zc, R, H, amp)
    for th in np.linspace(0, 2 * math.pi, 16, endpoint=False):  # meridians
        ax.plot(rc * math.cos(th), rc * math.sin(th), zc, color="#b49ad6", lw=0.6, alpha=0.6)
    ax.set_box_aspect((1, 1, H / (2 * belly)))
    ax.set_title("3D surface of revolution (foot / belly / neck / rim)", fontsize=10)
    ax.set_xlabel("x (nm)"); ax.set_ylabel("y (nm)"); ax.set_zlabel("z (nm)")
    ax.view_init(elev=16, azim=35)

    # --- Dimensioned side silhouette (the fidelity target outline) ---
    ax2 = fig.add_subplot(1, 2, 2)
    zc = np.linspace(0, H, 200)
    rc = vase_r(zc, R, H, amp)
    ax2.fill_betweenx(zc, -rc, rc, color="#e5dcf5", edgecolor="#4b2e83", lw=2.2)
    # inner-wall hint (hollow container)
    ax2.plot(-rc + 1.3, zc, "--", color="#4b2e83", lw=0.8, alpha=0.6)
    ax2.plot(rc - 1.3, zc, "--", color="#4b2e83", lw=0.8, alpha=0.6)
    # height dimension
    ax2.annotate("", xy=(belly + 6, 0), xytext=(belly + 6, H),
                 arrowprops=dict(arrowstyle="<->", color="#c0392b", lw=1.6))
    ax2.text(belly + 8.5, H / 2, "~60 nm (target)", va="center", rotation=90,
             color="#c0392b", fontsize=10, weight="bold")
    # feature callouts
    for zz, rr, lbl in [(H * 0.25, belly, "belly %.0f nm dia" % (2 * belly)),
                        (H * 0.75, neck, "neck %.0f nm dia" % (2 * neck))]:
        ax2.annotate(lbl, xy=(rr, zz), xytext=(rr + 10, zz),
                     arrowprops=dict(arrowstyle="->", color="#12335c", lw=1.0),
                     fontsize=8, color="#12335c", va="center")
    # routable-build annotation
    ax2.axhline(args.build_height, color="#1e8449", lw=1.2, ls=":")
    ax2.text(-belly - 2, args.build_height + 1.5,
             "DNA build ceiling ~%.0f nm\n(~13 DNAxiS rings; routing-limited)" % args.build_height,
             fontsize=8, color="#1e8449", weight="bold", ha="left", va="bottom")
    ax2.set_xlim(-belly - 16, belly + 22); ax2.set_ylim(-6, H + 8)
    ax2.set_aspect("equal"); ax2.set_title("Side silhouette (= fidelity target outline)", fontsize=10)
    ax2.set_xlabel("radial (nm)"); ax2.set_ylabel("axial (nm)")
    ax2.grid(alpha=0.25)

    fig.tight_layout(rect=[0, 0, 1, 0.95])
    out_png = os.path.join(args.out, "schematic.png")
    fig.savefig(out_png, dpi=140)
    print("wrote", out_png)
    print("wrote", os.path.join(args.out, "target.ply"),
          f"({len(verts)} verts, {len(faces)} faces)")
    print(f"target: H={H:.0f}nm R={R:.1f}nm belly_dia={2*belly:.0f}nm neck_dia={2*neck:.0f}nm")


if __name__ == "__main__":
    main()
