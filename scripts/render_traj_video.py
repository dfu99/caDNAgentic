#!/usr/bin/env python3
"""Render an oxDNA relaxation trajectory to an mp4 in the report's bunny-backbone style.

Frame 0 = the ideal design (design.oxdna), then each MD frame from traj_relax.dat, so the clip
shows the as-designed shape settling under molecular dynamics. Reuses collage_bunny.backbone for a
consistent look with the report's static renders.

Usage: python scripts/render_traj_video.py <design_dir> [out.mp4] [--fps N]
"""
import os, sys, subprocess, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import collage_bunny as cb


def n_nt(top):
    with open(top) as f:
        return int(f.readline().split()[0])


def split_frames(traj, n):
    """Yield each frame's full text (3 header lines + n nucleotide lines)."""
    lines = open(traj).read().splitlines()
    i, out = 0, []
    while i < len(lines):
        if lines[i].startswith("t ="):
            frame = lines[i:i + 3 + n]
            if len(frame) >= 3 + n:
                out.append("\n".join(frame) + "\n")
            i += 3 + n
        else:
            i += 1
    return out


def main():
    d = sys.argv[1]
    out = None
    fps = 3
    rest = sys.argv[2:]
    for j, a in enumerate(rest):
        if a == "--fps":
            fps = int(rest[j + 1])
        elif not a.startswith("--") and (j == 0 or rest[j - 1] != "--fps"):
            out = a
    top = os.path.join(d, "design.top")
    traj = os.path.join(d, "traj_relax.dat")
    design = os.path.join(d, "design.oxdna")
    if not (os.path.isfile(top) and os.path.isfile(traj)):
        print("missing top/traj in", d); sys.exit(1)
    n = n_nt(top)
    frames = ([open(design).read()] if os.path.isfile(design) else []) + split_frames(traj, n)
    print("frames:", len(frames), " nt:", n)
    if not out:
        tag = d.rstrip("/").replace("experiments/ab_test_fidelity/", "").replace("/", "_")
        out = os.path.join(cb.ROOT, "figures", "traj_%s.mp4" % tag)
    tmp = tempfile.mkdtemp()
    pngs = []
    for k, ftxt in enumerate(frames):
        cf = os.path.join(tmp, "f%03d.conf" % k)
        open(cf, "w").write(ftxt)
        png = os.path.join(tmp, "f%03d.png" % k)
        if cb.backbone(top, cf, png, big=True):
            pngs.append(png)
    if not pngs:
        print("no frames rendered"); sys.exit(1)
    # hold the first (ideal) and last (relaxed) frames a beat longer for readability
    seq = [pngs[0]] * 2 + pngs + [pngs[-1]] * 3
    listf = os.path.join(tmp, "list.txt")
    with open(listf, "w") as fh:
        for p in seq:
            fh.write("file '%s'\nduration %.3f\n" % (p, 1.0 / fps))
        fh.write("file '%s'\n" % seq[-1])
    cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", listf,
           "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", "-pix_fmt", "yuv420p", "-r", "24", out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print("ffmpeg failed:\n", r.stderr[-800:]); sys.exit(1)
    print("wrote", out, "(%d KB)" % (os.path.getsize(out) // 1024))


if __name__ == "__main__":
    main()
