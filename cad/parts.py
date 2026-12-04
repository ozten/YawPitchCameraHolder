"""V3 printed parts, generated as SolidCraft command scripts.

Python is the parametric source here (as build123d was for V1/V2); the .sc, .step
and .3mf files under cad/v3/parts/ are build outputs.

Cradle frame (as V2): origin = pitch axis at the flange outer face, +Y toward the
phone, +X toward the screen, +Z up. Platform frame = assembly frame.
"""
import math

# ---- V3 interface between cradle and platform ----
CRADLE_ORIGIN = (0.0, -41.8, 94.0)   # cradle frame in the assembly (unchanged from V2)
PIVOT_FACE_Y = 92.6                  # cradle local: outer face of the outboard pivot ear, same for every phone
PIVOT_GAP = 4.5                      # ear face to outboard upright; room to slide the horn onto the servo spline
PIVOT_SCREW = "M3 x 16 socket head"
PIVOT_BORE_D = 3.3                   # running bore in the outboard upright
PIVOT_PILOT_D = 2.6                  # M3 self-tapping pilot in the ear
UPRIGHT_T = 4.0
SPACER_OD, SPACER_ID = 8.0, 3.4      # sleeve on the pivot screw between ear and upright
SPACER_L = PIVOT_GAP - 0.3           # 0.3 mm running clearance

# ---- cradle constants carried over from V2 (phone_cradle.py) ----
CLR_W, CLR_T = 0.6, 0.5
FLANGE_T, PLATE_T, WALL_T = 6.0, 3.5, 2.5
LIP_T, LIP_GAP = 2.0, 0.1
SHELF_T, BOT_LIP_H = 3.0, 5.0
Z_TOP_STRUCT = 39.2
OUT_WALL_Z_TOP = -5.0
Y_POCKET_MIN = FLANGE_T + 0.3


def _box(name, xr, yr, zr, op, target, n):
    p = {"length": xr[1] - xr[0], "width": yr[1] - yr[0], "height": zr[1] - zr[0],
         "corner": [xr[0], yr[0], zr[0]], "operation": op, "name": f"{name}"}
    if op == "new":
        p["body_name"] = target
    else:
        p["targets"] = [target]
    return {"command": "solid.box", "params": p}


def _ycyl(name, d, x, z, y0, y1, target, op="cut"):
    return {"command": "solid.cylinder", "params": {
        "diameter": d, "height": y1 - y0, "base": [x, y0, z], "axis": [0, 1, 0],
        "operation": op, "targets": [target], "name": name}}


def cradle_geometry(phone, v3=True):
    """Derived cradle dimensions for a phone spec (see model.PHONES)."""
    g = {}
    g["pocket_t"] = phone["t"] + CLR_T
    g["pocket_w"] = phone["w"] + CLR_W
    g["x_face"] = g["pocket_t"] / 2
    g["x_back"] = -g["pocket_t"] / 2
    g["x_min"] = g["x_back"] - PLATE_T
    g["x_lip_min"] = g["x_face"] + LIP_GAP
    g["x_lip_max"] = g["x_lip_min"] + LIP_T
    g["z_phone_bot"] = -phone["l"] / 2            # phone mid-height on the pitch axis
    g["z_bot"] = g["z_phone_bot"] - SHELF_T
    g["y_pocket_max"] = Y_POCKET_MIN + g["pocket_w"]
    g["y_max"] = g["y_pocket_max"] + WALL_T
    g["y_mid"] = (Y_POCKET_MIN + g["y_pocket_max"]) / 2
    g["lip_over"] = phone.get("lip_over", 3.0) if v3 else 3.0
    return g


def cradle_commands(phone, v3=True, body="phone_cradle"):
    g = cradle_geometry(phone, v3)
    xmin, xlmin, xlmax = g["x_min"], g["x_lip_min"], g["x_lip_max"]
    zb, zt, ymax, ymid = g["z_bot"], Z_TOP_STRUCT, g["y_max"], g["y_mid"]
    ypmax, lo = g["y_pocket_max"], g["lip_over"]
    c = []
    n = [0]

    def add(name, xr, yr, zr, op="join"):
        c.append(_box(name, xr, yr, zr, "new" if not c else op, body, n))

    add("Inboard flange", (xmin, xlmax), (0, FLANGE_T), (zb, zt))
    add("Inboard lip", (xlmin, xlmax), (FLANGE_T - 1, Y_POCKET_MIN + lo), (zb, zt))
    add("Back plate", (xmin, g["x_back"]), (0, ymax), (zb, zt))
    add("Outboard wall", (xmin, xlmax), (ypmax, ymax), (zb, OUT_WALL_Z_TOP))
    add("Outboard lip", (xlmin, xlmax), (ypmax - lo, ymax), (zb, OUT_WALL_Z_TOP))
    add("Shelf", (xmin, xlmax), (0, ymax), (zb, zb + SHELF_T))
    add("Bottom lip", (xlmin, xlmax), (0, ymax), (g["z_phone_bot"] - 1, g["z_phone_bot"] + BOT_LIP_H))
    if v3:
        # outboard pivot ear: stands clear of the phone edge, so side buttons are untouched
        add("Pivot ear", (xmin, xlmax), (ymax - 0.5, PIVOT_FACE_Y), (-20, 8))

    add("USB opening", (-5, 9), (ymid - 7, ymid + 7), (zb - 12, zb + 10), "cut")
    add("Back window", (xmin - 4, xmin + 4), (ymid - 21, ymid + 21), (-58, 18), "cut")
    add("Horn pocket", (-3.25, 3.25), (-1, 1.8), (-17, 17), "cut")
    c.append(_ycyl("Hub recess", 7.5, 0, 0, -1, 3.2, body))
    c.append(_ycyl("Driver hole", 5.5, 0, 0, -2, FLANGE_T + 2, body))
    for i, z in enumerate((6.0, 8.5, 11.0, 13.5)):
        for s in (1, -1):
            c.append(_ycyl(f"Horn pilot {i}{'+' if s > 0 else '-'}", 1.6, 0, s * z, -2, FLANGE_T + 2, body))
    if v3:
        c.append(_ycyl("Pivot pilot", PIVOT_PILOT_D, 0, 0, ymax - 1.5, PIVOT_FACE_Y + 1, body))
        ztop_phone = g["z_phone_bot"] + phone["l"]
        yout = Y_POCKET_MIN + CLR_W / 2 + phone["w"]          # phone's outboard edge
        cam = phone.get("camera_relief")                      # (width from outboard edge, depth below top)
        if cam and ztop_phone - cam[1] < zt:
            add("Camera relief", (xmin - 1, g["x_back"]), (yout - cam[0], ymax + 1), (ztop_phone - cam[1], zt + 1), "cut")
        btn = phone.get("inboard_buttons")                    # (nearest to top, farthest from top), mm below top
        if btn:
            add("Button channel", (-2.3, 2.3), (Y_POCKET_MIN - 1.3, Y_POCKET_MIN + 0.5),
                (max(ztop_phone - btn[1] - 3, 3.8), zt + 1), "cut")
    return c


def platform_v3_commands(step_path, body="yaw_platform"):
    """V2 platform plus the outboard upright: the plate grows to Y = +80 and carries a
    second wall with a plain bore on the pitch axis."""
    y_in = CRADLE_ORIGIN[1] + PIVOT_FACE_Y + PIVOT_GAP        # inner face of the outboard upright
    y_out = y_in + UPRIGHT_T
    az = CRADLE_ORIGIN[2]
    c = [
        {"command": "file.insert_step", "params": {"path": step_path, "name": body, "link": False}},
        {"command": "component.activate", "params": {"component": body}},
        _box("Plate extension", (-30, 30), (20, 80), (0, 4), "join", body, None),
        {"command": "solid.fillet", "params": {"edges": [[30, 80, 2], [-30, 80, 2]], "radius": 6,
                                               "body": body, "name": "Plate corners"}},
        _box("Outboard upright", (-16, 16), (y_in, y_out), (3, az + 10), "join", body, None),
    ]
    for i, x0 in enumerate((11.5, -14.5)):
        c += [
            {"command": "sketch.create", "params": {"plane": "YZ", "offset": x0, "name": f"Gusset sketch {i}"}},
            {"command": "sketch.line", "params": {"points": [[y_out - 0.5, 3.5], [y_out - 0.5, 70], [y_out + 14, 3.5]],
                                                  "closed": True}},
            {"command": "sketch.finish", "params": {}},
            {"command": "solid.extrude", "params": {"distance": 3, "operation": "join", "name": f"Outboard gusset {i}"}},
        ]
    c.append(_ycyl("Pivot bore", PIVOT_BORE_D, 0, az, y_in - 1, y_out + 1, body))
    c.append({"command": "component.activate", "params": {"component": "root"}})
    return c, (y_in, y_out)


def platform_v3_added_volume(y_in, y_out):
    """Hand calculation of what the outboard upright adds to the V2 platform, to check the build."""
    plate = 60 * 50 * 4                                   # Y 30..80; old and new r6 corners cancel
    wall = 32 * UPRIGHT_T * (CRADLE_ORIGIN[2] + 10 - 4)
    # gusset triangle (y_out-0.5, 3.5) (y_out-0.5, 70) (y_out+14, 3.5), less what lies in the wall and plate
    slope = 66.5 / 14.5
    gus = 2 * 3 * 0.5 * (66 / slope - 0.5) * (70 - 0.5 * slope - 4)
    bore = math.pi * (PIVOT_BORE_D / 2) ** 2 * UPRIGHT_T
    return plate + wall + gus - bore


def spacer_commands(body="pivot_spacer", base=(0.0, 0.0, 0.0), axis=(0, 0, 1)):
    """Sleeve that fills the gap between the pivot ear and the outboard upright. It drops into the
    gap after the cradle is on the servo spline, and the pivot screw then passes through it."""
    return [
        {"command": "solid.cylinder", "params": {
            "diameter": SPACER_OD, "height": SPACER_L, "base": list(base), "axis": list(axis),
            "operation": "new", "body_name": body, "name": "Spacer sleeve"}},
        {"command": "solid.cylinder", "params": {
            "diameter": SPACER_ID, "height": SPACER_L + 2,
            "base": [base[i] - axis[i] for i in range(3)], "axis": list(axis),
            "operation": "cut", "targets": [body], "name": "Spacer bore"}},
    ]
