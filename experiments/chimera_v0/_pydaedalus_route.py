#!/usr/bin/env python2
# -*- coding: utf-8 -*-
"""_pydaedalus_route.py - route a PLY mesh to a pyDAEDALUS .cndo. RUN UNDER THE py2.7 ENV.

pyDAEDALUS is a Python-2 codebase (networkx 1.11). The clean home is the conda env `pydaed27`
(python 2.7.18 + networkx==1.11 + numpy/scipy/matplotlib + mpmath). This is the py2 half of
emit_mesh_pydaedalus.py; it prints `CNDO:<path>` for the py3 orchestrator to pick up.

Usage (called by emit_mesh_pydaedalus.py):
  <pydaed27 python> _pydaedalus_route.py <ply> <outdir> <min_edge_bp> <aform:0|1>
"""
import matplotlib                       # noqa
matplotlib.use("Agg")                   # headless: pyDAEDALUS draws diagnostic figures
import os
import sys

# Repo-relative: this script lives at <repo>/experiments/chimera_v0/, the pkg at
# <repo>/.repos/pyDAEDALUS/pyDAEDALUS. Override with $CADDNA_PYD_PKG. (Was hardcoded to /home/dan.)
PKG = os.environ.get("CADDNA_PYD_PKG") or os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    ".repos", "pyDAEDALUS", "pyDAEDALUS")
sys.path.insert(0, PKG)
# pyDAEDALUS is py2: modules import siblings by BARE name (`from gen_schlegel import ...`), which
# py3 rejects as implicit-relative. Putting Automated_Design itself on the path makes every such
# bare sibling import resolve — one fix for the whole py2 codebase, no per-file rewrite.
sys.path.insert(0, os.path.join(PKG, "Automated_Design"))
from Automated_Design.ply_to_input import ply_to_input          # noqa: E402
from Automated_Design.DX_cage_design import DX_cage_design       # noqa: E402

ply, outdir, min_edge, aform = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4] == "1"
if not os.path.exists(outdir):
    os.makedirs(outdir)

coords, edges, faces, elv, fname, staple_name, singleXOs = ply_to_input(ply, outdir, min_edge, aform)
DX_cage_design(coords, edges, faces, elv, fname, staple_name, singleXOs,
               [], [], aform, outdir, 1, print_to_console=False)

cndo = [f for f in sorted(os.listdir(outdir)) if f.endswith(".cndo")]
print("CNDO:" + (os.path.join(outdir, cndo[0]) if cndo else "NONE"))
