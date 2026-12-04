# Design versions

Each design version of the mount has its own folder under `cad/`. A version is the set of
printed parts that go together; firmware and electronics are versioned by git as usual.

| Version | Status | Folder | Summary |
|---|---|---|---|
| V1 | Retired | none (see below) | First print. Base split with vertical sliding dovetails. |
| V2 | Printed, in use | `v2/` | Base halves push together sideways with pegs and M3 bolts. Cradle hangs from the pitch servo alone. |
| V3 | Printed and assembled 2026-12-04; needs fixes | `v3/` | Cradle pivots on both sides. One cradle per phone, so the iPhone 16 Pro fits. |

## Layout

```
cad/
  VERSIONS.md        this file
  parts.py           V3 printed parts (the parametric source)
  model.py           assembles a version: printed parts + servos + horns + phone, with joints
  checks.py          fit and physics checks for a version
  report.py          writes the version's REPORT.md
  base_lead_check.py base assembly with a lead on the yaw servo
  v2/, v3/
    parts/           printed parts: .step (all), plus .sc and print-ready .3mf (V3)
    assembly/        pan_tilt_<phone>.sc, one SolidCraft assembly per phone
    renders/
    results.json     raw check results
    REPORT.md        fit and physics report
```

```
python3 cad/checks.py v3     # rebuild V3 parts and assemblies, rerun every check, rewrite v3/REPORT.md
python3 cad/checks.py v2
python3 cad/model.py v3      # rebuild only
```

To start V4: add `"v4"` to `VERSIONS` in `model.py`, give it part paths in `part_paths()`, and
add a row and a section here. Don't edit a version once it has been printed; start the next one.

## V1 (retired)

The first design, 2026-07-31 to 2026-08-01: yaw platform, Pixel 7 cradle, and a 130 mm base for
the RDM090 that was split into halves joined by vertical sliding dovetails.

Why it was replaced: the RDM090's lead leaves the case at deck level, and a half sliding up from
below hit it.

No V1 CAD is kept here. The build123d sources in `PattyGardenWorkbench/pan_tilt/` were edited in
place into V2, and that folder is not under git. What survives there is the July gcode in
`print/` and the renders named `base_split_*` and `asm*_2026080*`. That V1 is this design is my
reading of those files and of `BRIEF.md`; correct this section if V1 was something else.

## V2 (printed, in use)

2026-10-05. Sources: build123d in `PattyGardenWorkbench/pan_tilt/`; the STEP exports are copied
to `v2/parts/`.

Changes from V1:
- Base halves close horizontally around the servo. Two pegs align them and one M3 x 16 bolt with
  a captive nut per seam boss clamps them. A channel across the seam lets the servo lead drop through.
- Platform and cradle unchanged.

What the checks found (`v2/REPORT.md`):
- Pixel 7 fits. Every part goes together; tightest fits are 0.2 mm per side.
- **iPhone 16 Pro does not seat.** Its camera plateau lands on the back plate and it stops
  10.3 mm high.
- Servo torque is ample (pitch peaks at 14-17% of stall in a full-speed move).
- The cradle hangs from the pitch servo's shaft alone, which carries about 0.09 N·m of bending
  all the time.

## V3 (printed, first build 2026-12-04)

2026-12-03. Sources: `parts.py`. The base is V2's, unchanged.

Changes from V2:
- **Two-sided pivot.** The platform grows from 100 to 150 mm long and gains an outboard upright
  with a 3.3 mm bore on the pitch axis. The cradle gains a pivot ear on its outboard side. An
  M3 x 16 screw goes through the upright and threads into the ear (2.6 mm pilot), turning with
  the cradle. The pitch servo still drives from the inboard side.
- **Pivot spacer.** A printed sleeve (8 mm outside, 3.4 mm bore, 4.2 mm long) rides on the pivot
  screw between ear and upright, so the cradle cannot walk sideways.
- **One cradle per phone**, generated from the phone's dimensions in `model.PHONES`:
  `phone_cradle_pixel7` and `phone_cradle_iphone16pro`. Both have the same horn interface and
  pivot ear, so they swap on one platform. Each holds its phone with the phone's mid-height on
  the pitch axis.
- **iPhone 16 Pro cradle**: a 50 x 13 mm relief in the back plate for the camera plateau, a 1 mm
  channel in the inboard wall so the action and volume buttons are not pressed, and front lips
  shortened to 2.2 mm to stay off the display.
- The Pixel 7 cradle is V2's cradle plus the pivot ear.

What the checks found (`v3/REPORT.md`):
- Both phones seat with 0.25 mm clearance and nothing overlaps.
- The cradle fits between the uprights and slides onto the servo spline; pitch and yaw sweep
  ±90° clear.
- The outboard pivot takes about 1.0 N and the servo shaft about 1.3 N, with no steady bending
  on the shaft.
- The platform's weight is now centred on the yaw axis, so bending on the yaw servo drops from
  0.016 to 0.004 N·m.

Assembly order for the cradle: screw the horn to the cradle flange, lower the cradle between the
uprights held about 4 mm toward the outboard side, slide it onto the servo spline, fit the horn's
centre screw through the driver hole, drop the spacer into the gap between ear and upright, then
run the pivot screw in from outside through the spacer until its head just touches the upright
and back it off a quarter turn.

New hardware: one M3 x 16 socket head screw (same as the base bolts).

Open before printing:
- The pivot is a steel screw turning in a printed bore. Expect some wear; a brass tube or a
  flanged bearing in the upright would be the upgrade.
- **Base and the RDM090 lead** (`python3 cad/base_lead_check.py`, results in `v3/base_lead.json`).
  The lead channel is 5 mm wide on the seam and ends 4.2 mm past the servo's end face. A lead
  stand-in fits only if it leaves the case within 0.5 mm of the centreline and turns down within
  4 mm. A relaxed bend (5.5 mm), a strain-relief boss, or an exit 5 mm off centre all stop the
  halves 2 to 4.5 mm short of closed. Measure the real lead before printing another base. The
  channel cannot simply be widened: the tab screw pilots sit 1.3 mm from its corners.
- Printed mass of the V3 parts assumes the V2 fill fraction. Slice them for real numbers.
- Pixel 7 side buttons are not modelled; the outboard wall stops below them as in V2.
- The iPhone 16 Pro's Camera Control sits behind the outboard wall and cannot be pressed.
- A USB cable cannot be plugged in while the phone is mounted (about 9 mm under the port). True
  of V2 as well.

### First build, 2026-12-04 (photos in `v3/build_photos/`)

Found on the printed parts with the iPhone 16 Pro cradle:

- **Horn screws reach the phone.** The eight horn pilots go right through the 6 mm cradle flange
  into the phone pocket. Behind the horn pocket there is 4.2 mm of plastic, and 3.2 mm where the
  iPhone button channel crosses the upper pilots. The servo's screws are longer than that.
- **No gap at the outboard pivot.** The design has 4.5 mm between ear and upright; as built the
  ear touches the upright and the spacer does not fit. In the photo the horn stands off the
  flange, which pushes the cradle outboard. The pitch servo groans at idle.
- **RDM090 lead.** It leaves the end face at the spline end, at the bottom of the case, through
  a moulded boss. The base's lead channel (deck level, centred) is in the wrong place for it;
  the second half was cut by hand to clear the lead (`base_cut_for_lead.jpg`).
- **Lead colours.** Yaw RDM090: brown ground, red +, orange signal. Pitch DM08YY: black ground,
  red +, white signal.

Not yet measured, needed before the parts are corrected: horn length, width and thickness for
both servos; horn screw length; size and position of the RDM090 lead boss; how far the DM08YY
horn face sits from the servo's mounting face.
