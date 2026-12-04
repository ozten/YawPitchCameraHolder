#!/usr/bin/env python3
"""Fit and physics checks for one design version of the pan/tilt mount. Rebuilds that
version's designs, then writes results.json, REPORT.md and renders/ under cad/<version>/.

    python3 cad/checks.py v3        # default: the latest version

Fit: static interference, then each part swept along its insertion axis into its
seat (the rigid seat joint becomes a slider for the sweep), then both servo axes
swept over their range. Physics: SolidCraft's rigid-body simulation with the servo
joints driven, which reports the torque each servo must supply and what each
servo shaft carries.
"""
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import model
import parts

HERE = Path(__file__).resolve().parent
G = 9.80665
KGCM = G / 100                       # 1 kg·cm in N·m
SERVO = {                            # rated stall torque, N·m
    "Pitch": ("DM08YY", 3.4 * KGCM, "3.4 kg·cm @ 5.0 V, RobotShop"),
    "Yaw": ("RDM090", 10.6 * KGCM, "10.6 kg·cm @ 6.0 V, RobotShop spec sheet"),
}
FLOOR_Z = model.BASE_DECK_Z - 32.0   # underside of the base
FOOT_HALF = 65.0                     # 130 mm square footprint (ears ignored)
FIXED = ["servo_base_left", "servo_base_right", "rdm090"]
YAW_GROUP = ["yaw_platform", "rdm_horn", "dm08yy"]
PITCH_GROUP = ["phone_cradle", "dm_horn", "phone"]
VERSION = model.LATEST
# V3: distance along the pitch axis from the servo-side joint to the middle of the outboard bore
PIVOT_SPAN = parts.PIVOT_FACE_Y + parts.PIVOT_GAP + parts.UPRIGHT_T / 2
# Fast move: smooth ramps whose peak speed equals each servo's rated no-load speed
# (RobotShop): DM08YY 0.13 s per 60 deg at 5 V, RDM090 0.23 s per 60 deg at 6 V.
# A smooth ramp peaks at twice its average speed, so each move takes twice the rated time.
RATED_S_PER_60 = {"Pitch": 0.13, "Yaw": 0.23}
MOVE = {"Pitch": (60, 2 * RATED_S_PER_60["Pitch"]), "Yaw": (90, 2 * RATED_S_PER_60["Yaw"] * 90 / 60)}


def run(design, cmds):
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump({"commands": cmds}, f)
    r = subprocess.run([model.CLI, "run", f.name, "--in", str(design), "--results"],
                       cwd=HERE, capture_output=True, text=True)
    Path(f.name).unlink()
    out = json.loads(r.stdout)
    if isinstance(out, dict) and "error" in out:
        sys.exit(f"{design}: {out['error']}")
    return out


def cmd(name, **params):
    return {"command": name, "params": params}


def sweep(design, joint, frm, to, moving, against, slider=False, step=None, pre=(), exclude=()):
    cmds = list(pre) + ([cmd("joint.edit", joint=joint, type="slider", quiet=True),
                         cmd("joint.limits", joint=joint, min=-200, max=200)] if slider else [])
    p = dict(joint=joint, to=to, occurrences=moving, against=against, report_gaps=True, budget_s=300)
    p["from"] = frm
    if step:
        p["step"] = step
    if exclude:
        p["exclude_pairs"] = [list(e) for e in exclude]
    cmds.append(cmd("joint.sweep", **p))
    r = run(design, cmds)[-1]
    gaps = [(s["min_gap_mm"], s["pair"]) for s in r["samples"] if "min_gap_mm" in s]
    stop = r["stopped_at"]
    by = r["stopped_by"]
    out = {"joint": joint, "from": frm, "to": to, "unit": r["unit"],
           "stopped_at": stop, "min_gap_mm": min(gaps)[0] if gaps else None,
           "min_gap_pair": [n.split(":")[0] for n in min(gaps)[1]] if gaps else None,
           "gap_tolerance_mm": r["gap_tolerance_mm"]}
    if isinstance(by, dict):
        out["contact"] = {"a": by["a"], "b": by["b"], "at": [round(v, 2) for v in by["at"]]}
    elif by:
        out["stopped_by"] = by
    return out


def drive(joint, value):
    return cmd("joint.drive", joint=joint, value=value, quiet=True)


def hold_sim():
    still = {"type": "linear", "rate": 0}
    return cmd("motion.simulate", duration=0.02, step=0.001, include_reactions=True,
               drives=[{"joint": "Pitch", "profile": still}, {"joint": "Yaw", "profile": still}])


def physics(design):
    out = {}
    # ---- mass properties per rigid group ----
    mp = run(design, [cmd("assembly.mass_properties")])[0]
    names = {o["occurrence"]: o["name"].split(":")[0] for o in mp["occurrences"]}
    out["parts_g"] = {b["name"]: round(b["mass_kg"] * 1000, 2)
                      for o in mp["occurrences"] for b in o["bodies"]}
    groups = {}
    for g in mp["groups"]:
        if not g["mass"]:
            continue
        members = {names[o] for o in g["occurrences"]}
        key = "pitch" if "phone" in members else "yaw" if "yaw_platform" in members else "fixed"
        groups[key] = {"mass_g": g["mass"]["mass_kg"] * 1000, "com": g["mass"]["center_of_mass_mm"]}
    out["groups"] = groups
    p = groups["pitch"]
    out["pitch_com_offset_mm"] = {
        "x": p["com"][0] - model.CRADLE[0], "z": p["com"][2] - model.CRADLE[2],
        "y_from_flange": p["com"][1] - model.CRADLE[1]}

    # ---- static holding torque over the pitch range, and shaft loads ----
    angles = list(range(-90, 91, 15))
    cmds = []
    for a in angles:
        cmds += [drive("Pitch", a), hold_sim(), cmd("assembly.mass_properties")]
    res = run(design, cmds)
    static = []
    for i, a in enumerate(angles):
        sim, mprops = res[3 * i + 1], res[3 * i + 2]
        s = sim["samples"][-1]
        eff = {d["joint"]: d["effort"] for d in s["drives"]}
        rea = {r["joint"]: r for r in s["reactions"]}
        ids = sorted(eff)                       # Yaw was created before Pitch -> lower id
        yaw_id, pitch_id = ids[0], ids[1]
        tot_m = sum(g["mass"]["mass_kg"] for g in mprops["groups"] if g["mass"])
        com = [sum(g["mass"]["mass_kg"] * g["mass"]["center_of_mass_mm"][k]
                   for g in mprops["groups"] if g["mass"]) / tot_m for k in range(3)]
        static.append({
            "pitch_deg": a,
            "pitch_hold_nm": eff[pitch_id],
            "pitch_shaft_force_n": math.hypot(*rea[pitch_id]["force"]),
            "pitch_shaft_bending_nm": math.hypot(rea[pitch_id]["torque"][0], rea[pitch_id]["torque"][2]),
            "yaw_shaft_force_n": math.hypot(*rea[yaw_id]["force"]),
            "yaw_shaft_bending_nm": math.hypot(rea[yaw_id]["torque"][0], rea[yaw_id]["torque"][1]),
            "total_com": com, "total_mass_g": tot_m * 1000,
        })
    out["static"] = static

    # ---- tip-over: whole-assembly centre of mass against the base footprint ----
    # yaw turns the moving mass about Z, so its reach is the radius of the moving COM
    worst = None
    fixed = groups["fixed"]
    for s in static:
        m_tot = s["total_mass_g"]
        m_mov = m_tot - fixed["mass_g"]
        mov = [(s["total_com"][k] * m_tot - fixed["com"][k] * fixed["mass_g"]) / m_mov for k in range(3)]
        r_mov = math.hypot(mov[0], mov[1])
        for yaw in range(-90, 91, 5):
            a = math.atan2(mov[1], mov[0]) + math.radians(yaw)
            cx = (fixed["com"][0] * fixed["mass_g"] + r_mov * math.cos(a) * m_mov) / m_tot
            cy = (fixed["com"][1] * fixed["mass_g"] + r_mov * math.sin(a) * m_mov) / m_tot
            margin = FOOT_HALF - max(abs(cx), abs(cy))
            h = s["total_com"][2] - FLOOR_Z
            cand = {"pitch_deg": s["pitch_deg"], "yaw_deg": yaw, "edge_margin_mm": margin,
                    "com_height_mm": h, "tip_angle_deg": math.degrees(math.atan2(margin, h)),
                    "restoring_nm": m_tot / 1000 * G * margin / 1000}
            if worst is None or cand["tip_angle_deg"] < worst["tip_angle_deg"]:
                worst = cand
    out["tip"] = worst

    # ---- fast combined move from the rest pose ----
    (pa, pt), (ya, yt) = MOVE["Pitch"], MOVE["Yaw"]
    sim = run(design, [cmd("motion.simulate", duration=0.1 + max(pt, yt), step=0.0005, output_interval=0.005,
                           include_reactions=True, drives=[
                               {"joint": "Pitch", "profile": {"type": "ramp", "from": 0, "to": pa, "start": 0.05, "duration": pt}},
                               {"joint": "Yaw", "profile": {"type": "ramp", "from": 0, "to": ya, "start": 0.05, "duration": yt}}])])[0]
    dr = sorted(sim["summary"]["drives"], key=lambda d: d["joint"])
    jr = sorted(sim["summary"]["joints"], key=lambda d: d["joint"])
    yaw_bend = max(math.hypot(r["torque"][0], r["torque"][1]) + math.hypot(r["force"][0], r["force"][1]) * (-FLOOR_Z) / 1000
                   for s in sim["samples"] for r in s["reactions"] if r["joint"] == jr[0]["joint"])
    out["move"] = {
        "yaw_peak_nm": dr[0]["max_effort"], "yaw_peak_w": dr[0]["max_power_w"],
        "pitch_peak_nm": dr[1]["max_effort"], "pitch_peak_w": dr[1]["max_power_w"],
        "pitch_shaft_peak_nm": jr[1]["max_torque_nm"], "pitch_shaft_peak_n": jr[1]["max_force_n"],
        "yaw_shaft_peak_nm": jr[0]["max_torque_nm"], "yaw_shaft_peak_n": jr[0]["max_force_n"],
        "overturning_at_floor_nm": yaw_bend,
        "constraint_error": sim["max_constraint_error"],
    }
    if VERSION != "v2":
        # The rigid-body model puts the whole cradle load on the servo joint. With the outboard
        # pivot the cradle is a beam on two supports, so by statics the pivot carries
        # (bending at the servo joint) / span and the servo shaft carries the rest, with no bending.
        rest = static[len(static) // 2]
        def share(force, bending):
            r_out = bending / (PIVOT_SPAN / 1000)
            return {"outboard_pivot_n": r_out, "servo_shaft_n": force - r_out}
        out["pivot"] = {"span_mm": PIVOT_SPAN,
                        "static": share(rest["pitch_shaft_force_n"], rest["pitch_shaft_bending_nm"]),
                        "move": share(out["move"]["pitch_shaft_peak_n"], out["move"]["pitch_shaft_peak_nm"])}
    return out


def fits(design, with_base=True):
    out = {}
    inter = run(design, [cmd("inspect.interference")])[0]
    out["interference"] = [{"a": x["a"], "b": x["b"], "volume_mm3": x["volume_mm3"],
                            "z_range": [x["bbox"]["min"][2], x["bbox"]["max"][2]]}
                           for x in inter["interferences"]]
    out["interference_unchecked"] = inter["unchecked"]
    sw = {}
    sw["phone into cradle (from above)"] = sweep(design, "Phone seat", 170, 0, ["phone"], ["phone_cradle"], slider=True)
    if with_base:
        # the servo tabs rest on the deck; raise the servo 0.1 so that face contact is not read as a collision
        raised = [cmd("joint.edit", joint="Yaw servo seat", type="slider", quiet=True), drive("Yaw servo seat", 0.1)]
        sw["base halves close around the RDM090 (right half along -X)"] = sweep(
            design, "Base seam", 40, 0, ["servo_base_right"], ["servo_base_left", "rdm090"], slider=True, step=0.5, pre=raised)
        sw["RDM090 drops into closed base"] = sweep(
            design, "Yaw servo seat", 45, 0, ["rdm090"], ["servo_base_left", "servo_base_right"], slider=True, step=0.5)
        sw["DM08YY into upright (from the back)"] = sweep(
            design, "Pitch servo seat", 30, 0, ["dm08yy"], ["yaw_platform"], slider=True)
    if VERSION != "v2":
        # the cradle goes in between the uprights shifted outboard, then slides onto the servo spline
        sw["cradle onto the servo spline (along -Y, between the uprights)"] = sweep(
            design, "Pitch", parts.PIVOT_GAP - 0.5, 0, ["phone_cradle", "dm_horn", "phone"], YAW_GROUP,
            slider=True, step=0.25, exclude=[("dm_horn", "dm08yy"), ("phone_cradle", "dm08yy")])
        # checked against the upright only: in the ear the screw cuts its own thread, which is meant to bite
        sw["pivot screw through the outboard upright"] = sweep(
            design, "Pivot screw seat", 20, 0, ["pivot_screw"], ["yaw_platform", "pivot_spacer"], slider=True, step=0.5)
        # the spacer goes in before the screw, so the screw is backed out for this sweep
        no_screw = [cmd("joint.edit", joint="Pivot screw seat", type="slider", quiet=True),
                    cmd("joint.limits", joint="Pivot screw seat", min=-200, max=200), drive("Pivot screw seat", 30)]
        sw["pivot spacer into the gap (from above)"] = sweep(
            design, "Pivot spacer seat", 30, 0, ["pivot_spacer"], ["yaw_platform", "phone_cradle"],
            slider=True, step=0.5, pre=no_screw)
    out["insert"] = sw
    return out


def motion_range(design):
    out = {}
    # each horn sits on its own servo's shaft by design, so those pairs are left out
    pitch_group = PITCH_GROUP + (["pivot_screw", "pivot_spacer"] if VERSION != "v2" else [])
    for joint, moving, against, excl in (
            ("Pitch", pitch_group, YAW_GROUP + FIXED,
             [("dm_horn", "dm08yy"), ("phone_cradle", "dm08yy")]
             + ([("pivot_screw", "yaw_platform"), ("pivot_spacer", "yaw_platform")] if VERSION != "v2" else [])),
            ("Yaw", YAW_GROUP + pitch_group, FIXED, [("rdm_horn", "rdm090")])):
        for to in (90, -90):
            out[f"{joint} 0 -> {to}"] = sweep(design, joint, 0, to, moving, against, step=1, exclude=excl)
    return out


def snapshot(design, name, *extra):
    out = model.out_dir(VERSION, "renders") / name
    subprocess.run([model.CLI, "snapshot", str(design), "--out", str(out), "--width", "1000",
                    "--height", "800", "--no-grid", *extra], cwd=HERE, capture_output=True, text=True)
    return out


def main(version):
    global VERSION
    VERSION = version
    out = HERE / version
    results = {"version": version, "assumptions": {
        "filament_density_g_cm3": model.FILAMENT_DENSITY, "fill": model.FILL,
        "phones": model.PHONES, "move": MOVE, "servo_stall_nm": {k: v[1] for k, v in SERVO.items()}}}
    if version == "v3":
        model.build_parts_v3()
    first = True
    for kind in model.PHONES:
        d = model.build(version, kind)
        f = fits(d, with_base=first)
        results[kind] = {"fits": f, "physics": physics(d)}
        stop = f["insert"]["phone into cradle (from above)"]["stopped_at"] or 0.0
        if stop > 0.05:
            # the phone does not seat: also analyse it where it actually comes to rest
            lift = math.ceil(stop * 100) / 100
            d_lift = model.build(version, kind, lift=lift, tag=f"{kind}_as_printed")
            results[f"{kind}_as_printed"] = {
                "lift_mm": lift, "fits": fits(d_lift, with_base=False),
                "range": motion_range(d_lift), "physics": physics(d_lift)}
        else:
            results[kind]["range"] = motion_range(d)
        snapshot(d, f"{kind}_iso.png", "--view", "iso", "--body", "phone:opacity=0.55")
        snapshot(d, f"{kind}_back.png", "--view", "left")
        first = False
    (out / "results.json").write_text(json.dumps(results, indent=1))
    import report
    report.write(results, out)
    print(out / "REPORT.md")


if __name__ == "__main__":
    v = sys.argv[1] if len(sys.argv) > 1 else model.LATEST
    if v not in model.VERSIONS:
        sys.exit(f"unknown version {v}; one of {', '.join(model.VERSIONS)}")
    main(v)
