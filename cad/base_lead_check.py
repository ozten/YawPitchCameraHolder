#!/usr/bin/env python3
"""Does the base go together around the RDM090 once the servo has its lead?

    python3 cad/base_lead_check.py        # writes cad/v3/base_lead.json and prints a table

The lead is a rigid stand-in fixed to the servo: a flat 3-wire ribbon that leaves the case end
face, runs out `reach` mm (outer surface of the bend) and turns straight down into the tub.
Nothing about the real RDM090's lead is measured yet, so each case below is an assumption;
the base's own numbers come from servo_base.py (PattyGardenWorkbench).
"""
import json

import checks
import model
from checks import cmd, drive, sweep

DESIGN = model.HERE / "v3" / "assembly" / "pan_tilt_pixel7.sc"
DECK = model.BASE_DECK_Z             # deck top, where the servo tabs rest
FACE_Y = 30.0                        # +Y end face of the servo case
RIBBON_W, RIBBON_T = 4.0, 1.4        # 3 x 26 AWG servo wire, side by side

# name: (x offset, exit height below the tab underside, reach, grommet (w, h, protrusion) or None)
CASES = {
    "A  centred, 2 mm below the tab, bent tight (4.0 mm reach)": (0.0, 2.0, 4.0, None),
    "B  as A, natural bend (5.5 mm reach)": (0.0, 2.0, 5.5, None),
    "C  as A, with a 6 x 3 x 2 mm strain-relief boss": (0.0, 2.0, 6.0, (6.0, 3.0, 2.0)),
    "D  as A, exit 5 mm off centre": (5.0, 2.0, 4.0, None),
    "E  exit low on the case (22 mm below the tab), natural bend": (0.0, 22.0, 5.5, None),
}


def lead_commands(xo, drop, reach, grommet):
    model.box.n = 9000
    zc = DECK - drop
    c = [model.box("rdm_lead", (RIBBON_W, reach, RIBBON_T), (xo, FACE_Y + reach / 2, zc))]
    z_bot = DECK - 30.0              # 2 mm above the floor
    c.append(model.box("rdm_lead", (RIBBON_W, RIBBON_T, zc - z_bot),
                       (xo, FACE_Y + reach - RIBBON_T / 2, (zc + z_bot) / 2), op="join"))
    if grommet:
        w, h, p = grommet
        c.append(model.box("rdm_lead", (w, p, h), (xo, FACE_Y + p / 2, zc), op="join"))
    c += model.component("rdm_lead")
    c.append(model.joint("rigid", "Lead", "rdm090", "rdm_lead", (xo, FACE_Y, zc), (0, 1, 0)))
    return c


def main():
    out = {}
    for name, case in CASES.items():
        lead = lead_commands(*case)
        raised = lead + [cmd("joint.edit", joint="Yaw servo seat", type="slider", quiet=True),
                         drive("Yaw servo seat", 0.1)]
        r = {}
        r["halves close around servo + lead"] = sweep(
            DESIGN, "Base seam", 40, 0, ["servo_base_right"], ["servo_base_left", "rdm090", "rdm_lead"],
            slider=True, step=0.5, pre=raised)
        r["servo + lead drop into the closed base"] = sweep(
            DESIGN, "Yaw servo seat", 45, 0.1, ["rdm090", "rdm_lead"], ["servo_base_left", "servo_base_right"],
            slider=True, step=0.5, pre=lead)
        inter = checks.run(DESIGN, lead + [cmd("inspect.interference")])[-1]
        r["overlap when seated"] = [
            {"a": x["a"], "b": x["b"], "volume_mm3": round(x["volume_mm3"], 1)}
            for x in inter["interferences"] if "rdm_lead" in x["a"] or "rdm_lead" in x["b"]]
        out[name] = r
        print(name)
        for k, v in r.items():
            if isinstance(v, list):
                print("   ", k, ":", v or "none")
            else:
                print("   ", k, ": stopped_at", v["stopped_at"], "min_gap", v["min_gap_mm"], v.get("min_gap_pair"), v.get("contact", ""))
    (model.HERE / "v3" / "base_lead.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
