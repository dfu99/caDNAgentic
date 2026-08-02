"""Write correct oxDNA MD input files from pure Python (stdlib only).

We do NOT ship the oxDNA engine (GPL). This module only knows how to WRITE the
key=value input files that engine consumes, so caDNAgentic can produce its own
minimization / relaxation inputs without depending on the repo's shell scripts or
on a committed template directory being copied around.

The values encode the proven min -> relax protocol documented in CLAUDE.md
("oxDNA Simulation Reference") and observed in the committed real inputs
(experiments/.../md_pi/input_min, input_relax):

  * staged ``max_backbone_force_far`` 0.1 -> 1.0 (NOT 10.0) for relaxation
  * John/Langevin thermostat, ``diff_coeff=2.5``, ``newtonian_steps=103``
  * ``dt=0.003``, ``verlet_skin=0.5``, ``salt=1.0``
  * required keys ``time_scale=linear``, ``refresh_vel=true``, ``trajectory_file``

Two writers are exposed:

  write_min_input(design_dir, ...)   -> writes ``<design_dir>/input_min``
  write_relax_input(design_dir, ...) -> writes ``<design_dir>/input_relax``

The full protocol is: run ``input_min`` first (a min-type relaxation that writes
``min_last.conf``), then run ``input_relax`` (MD relaxation that writes
``relaxed.conf``). To chain them, point the relax writer at the min output by
passing ``conf="min_last.conf"``. The output names (min_last.conf / relaxed.conf)
match what ``caddna_harness.oxdna.relax`` looks for, so these inputs are drop-in.

Everything is overridable via ``**over`` (any oxDNA key=value) so callers can tune
without editing this file.
"""

import os

# Staged max_backbone_force_far schedule for relaxation: soft -> firm (0.1 -> 1.0,
# NOT 10.0). The committed two-stage min protocol uses exactly these endpoints
# (stage 1 min: far=0.1; stage 2 / MD relax: far=1.0). Index this list with the
# `stage` argument of write_relax_input.
RELAX_STAGES = [0.1, 1.0]


def _fmt(v):
    """Render a Python value the way an oxDNA input file expects it."""
    if isinstance(v, bool):
        return "1" if v else "0"
    return str(v)


def _write(design_dir, name, params):
    """Write an ordered {key: value} mapping to <design_dir>/<name> as 'key = value'."""
    os.makedirs(design_dir, exist_ok=True)
    path = os.path.join(design_dir, name)
    lines = ["%s = %s" % (k, _fmt(v)) for k, v in params.items() if v is not None]
    with open(path, "w") as fh:
        fh.write("\n".join(lines) + "\n")
    return path


def write_min_input(design_dir, top="design.top", conf="design.oxdna",
                    steps=1000, T="20C", **over):
    """Write ``input_min``: a min-type relaxation that gently removes clashes.

    Reads ``top``/``conf`` from design_dir, writes ``min_last.conf`` +
    ``traj_min.dat``. Uses ``sim_type = min`` (gradient minimization -> no
    thermostat) with the soft first-stage backbone force. Any oxDNA key can be
    overridden via keyword args (e.g. dt=0.005). Returns the written path.
    """
    params = {
        "backend": "CPU",
        "sim_type": "min",
        "interaction_type": "DNA2",
        "T": T,
        "dt": 0.003,
        "verlet_skin": 0.5,
        "steps": steps,
        # soft first stage of the staged force schedule
        "max_backbone_force": "5.",
        "max_backbone_force_far": RELAX_STAGES[0],
        "salt_concentration": 1.0,
        # I/O
        "topology": top,
        "conf_file": conf,
        "lastconf_file": "min_last.conf",
        "trajectory_file": "traj_min.dat",
        "energy_file": "energy_min.dat",
        "print_conf_interval": steps,
        "print_energy_every": 100,
        "no_stdout_energy": False,
        "max_io": "100.",
        # required-by-doc keys
        "time_scale": "linear",
        "restart_step_counter": 1,
        "refresh_vel": True,
    }
    params.update(over)
    return _write(design_dir, "input_min", params)


def write_relax_input(design_dir, top="design.top", conf="design.oxdna",
                      steps=1000000, T="20C", stage=-1, **over):
    """Write ``input_relax``: MD relaxation with the John/Langevin thermostat.

    ``stage`` indexes RELAX_STAGES to pick ``max_backbone_force_far`` (default -1
    = the firm final stage, 1.0). Reads ``top``/``conf`` and writes
    ``relaxed.conf`` + ``traj_relax.dat``. To chain after minimization, pass
    ``conf="min_last.conf"``. Any oxDNA key can be overridden via keyword args.
    Returns the written path.
    """
    far = RELAX_STAGES[stage]
    params = {
        "backend": "CPU",
        "interaction_type": "DNA2",
        "sim_type": "MD",
        "T": T,
        "dt": 0.003,
        "verlet_skin": 0.5,
        "salt_concentration": 1.0,
        # John/Langevin thermostat
        "thermostat": "john",
        "diff_coeff": 2.5,
        "newtonian_steps": 103,
        # staged backbone force (0.1 -> 1.0, NOT 10.0)
        "max_backbone_force": "5.",
        "max_backbone_force_far": far,
        "steps": steps,
        # I/O
        "topology": top,
        "conf_file": conf,
        "lastconf_file": "relaxed.conf",
        "trajectory_file": "traj_relax.dat",
        "energy_file": "energy_relax.dat",
        "print_conf_interval": 15000,
        "print_energy_every": 15000,
        "max_io": "100.",
        # required-by-doc keys
        "time_scale": "linear",
        "restart_step_counter": 1,
        "refresh_vel": True,
    }
    params.update(over)
    return _write(design_dir, "input_relax", params)
