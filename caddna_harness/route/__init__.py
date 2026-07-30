"""caddna_harness.route — clean-room native routing engine for the DNA-origami WIREFRAME family.

ORIGINAL implementation of the published methodology (Veneziano et al., DAEDALUS, Science 2016; Jun
et al., PERDIX/TALOS, Sci. Adv. 2019) — NOT derived from the GPL-2.0 pyDAEDALUS / PERDIX / TALOS
source. Those tools are used ONLY as black-box validation oracles (run them, compare our numbers);
their code is never copied, so this engine carries no copyleft and the harness stays distributable.

Goal: replace the native-binary backends (Fortran PERDIX/TALOS, py2/GPL pyDAEDALUS) with one pure-
Python routing core parameterized by edge cross-section, boundary (closed / 2D-open), and geometry —
so `pip install cadnagentic` needs no Rosetta, PyQt, MATLAB, or Fortran.
"""
from .atrail import edges_of_faces, route_atrail, validate_against  # noqa: F401
from .emit import route_ply  # noqa: F401  (native mesh -> oxDNA, no external tool)
