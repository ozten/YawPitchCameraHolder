# Wiring: as built, simulated, and what to change

## Current pin assignment (frozen 2026-12-04)

| Servo | XIAO pad | GPIO | Firmware constant |
|---|---|---|---|
| Yaw (base, RDM090) | D5 | 7 | `SERVO_A_PIN` |
| Pitch (phone holder, DM08YY) | D3 | 5 | `SERVO_B_PIN` |

Verified by sweeping each axis from `TiltShiftPan/TiltShiftPan.ino` on a new XIAO. Two firmware
faults were found and fixed the same day: USB serial prints blocked the main loop for 2 s whenever
no serial monitor was open, and the WebServer library stalled for up to 5 s on idle browser
connections. Either one made the web UI report "offline" and motion creep. `GET /scanpin?deg=N`
moves the yaw output to GPIO N until the next reset, for tracing a signal wire.

The sections below describe the first soldered board (pitch on GPIO 21) and the review of it.

Board photographed 2026-12-03: [board and buck](photos/board_and_buck.jpg),
[board close-up](photos/board_closeup.jpg). `HARDWARE.md` holds the running TODO list; this file
records what the soldered board is and what a simulation of it says.

## As built (read from the photos)

```
Lynxmotion BX-1206000, 12 V 6 A
   └─ buck-boost module (5 A), OUT+ / OUT- screw terminal
        └─ red + green solid wire, about 15 cm, loose pair
             └─ Perma-Proto half-size, + and - rails, entering at the row 1 end
                  ├─ rows 13-17: short jumpers from the rails to two solder points each
                  │     └─ red / black / white flying leads ending in Dupont pins -> servo plugs
                  └─ row 26: one green jumper from the - rail to the XIAO (GND)

XIAO ESP32C3 at rows 21-27, USB-C at the row 27 end
   white signal wires to the two pins farthest from USB on the J side:
   D5 = GPIO 7 (yaw) and D6 = GPIO 21 (pitch), per the firmware
```

- Nothing from the + rail reaches the XIAO, so it runs from USB-C only.
- No capacitor on the rail, no series resistors or pulldowns on the signal wires, no fuse.
- The flying leads run out of frame; their length is not known (assumed 10 cm).
- The buck's output voltage is not known (assumed 6.0 V).

## Simulation

`python3 electronics/wiring_sim.py` (numpy only). Each wire pair is a resistance and an inductance
from its length, gauge and spacing; each servo is a small capacitor plus a current step to stall
current when a move starts.

Not measured, so assumed: stall current (2.5 A yaw, 1.2 A pitch), the servos' own leads (30 cm
26 AWG, 20 cm 28 AWG), flying-lead gauge (28 AWG), 25 mΩ per Dupont contact, and how stiffly the
buck holds its output. The results scale directly with these; replace them in the script when
measured.

Worst case, both servos starting a move at once, from a 6.0 V setpoint:

| | As built | Improved (below) |
|---|---|---|
| Board rail, lowest | 5.36 V | 5.63 V |
| Yaw servo supply, lowest / settled | 4.93 V / 5.23 V | 5.31 V / 5.39 V |
| Pitch servo supply, lowest / settled | 5.15 V / 5.45 V | 5.47 V / 5.55 V |
| Ground shift at the yaw servo's signal input | 0.22 V | 0.21 V peak, 0.16 V settled |
| Ground shift at the pitch servo's signal input | 0.11 V | 0.09 V |
| What an idle servo sees when the other one starts | rail dips 0.2 to 0.4 V | rail dips 0.1 to 0.25 V |

Where the yaw servo's 0.66 V steady drop comes from at 2.5 A:

| Piece | Resistance | Drop |
|---|---|---|
| Flying leads and Dupont pins | 93 mΩ | 0.23 V |
| The servo's own lead | 80 mΩ | 0.20 V |
| Regulator droop (assumed) | 50 mΩ | 0.13 V |
| Supply pair and screw terminals | 26 mΩ | 0.07 V |
| Board rail, jumpers, solder joints | 15 mΩ | 0.04 V |

What this says:

- **The power wiring is adequate.** At stall the yaw servo still gets about 5 V. The mechanical
  model needs 2 to 17% of stall torque, so a 15% sag does not matter.
- **The board itself is not the problem.** Rail and jumpers cost 0.04 V. Routing servo power
  through the Perma-Proto is fine; the rule in `HARDWARE.md` against it can be relaxed.
- **Inductance does not matter here.** Peak and settled values are almost the same, so wire
  resistance sets the result. Twisting the supply pair changes nothing measurable.
- **A driven signal cannot be misread.** Ground shift is at most 0.22 V against a 3.3 V pulse.
  The phantom moves in `HARDWARE.md` happened with the signal wire floating, which needs a
  pulldown, not better power wiring.
- **Servo current cannot reset the XIAO on this board**, because the XIAO is not fed from the
  servo rail. The freezes and watchdog resets are unlikely to come from this power path as
  long as the XIAO stays on USB.
- **A capacitor is the cheapest gain.** Adding 1000 µF plus 10 µF at the servo taps, changing
  nothing else, lifts the lowest rail voltage from 5.36 to 5.60 V. How much depends on the buck's
  real response, which is the weakest assumption in the model.

## Issues the simulation does not cover

1. **Pitch signal is on GPIO 21, the chip's UART transmit pin.** The ESP32-C3 boot ROM prints its
   startup log on that pin at every reset, before the sketch can pull it low. The pitch servo
   receives that as pulses and can jump. Done 2026-12-04: pitch is now on D3 (GPIO 5). GPIO 2, 8 and 9 are boot-mode pins; avoid those.
2. **Buck setpoint unconfirmed.** `HARDWARE.md` says about 7.4 V; the RDM090 spec sheet says
   4.8 to 6 V. Measure OUT+ to OUT- with a meter and set 6.0 V.
3. **The XIAO ground jumper sits one hole from the XIAO's 5V pin.** It looks correct in the
   photo (second pin from the USB end is GND). Confirm with a meter that the + rail has no
   continuity to the 5V pin before powering; 6 V there is above what the pin is meant to take.
4. **No fuse.** A short in a servo lead is fed by a 5 A regulator through thin wire. Put a 3 A
   fuse or polyfuse between the buck and the board.
5. **No pulldowns.** With a servo plugged in and the XIAO unpowered or resetting, the signal
   floats. 10 kΩ from each signal wire to the - rail.
6. **No strain relief.** Solid-core supply wires and the flying leads hang from their solder
   joints; solid wire fatigues where it enters the joint. Tie them to the board's mounting hole.
7. **The buck module is bare and loose**, with a live heatsink-side PCB and open screw terminals
   (already in `HARDWARE.md`).
8. **The mount needs two power sources**: the 12 V brick and a USB cable for the XIAO. To run from
   the brick alone, add a small 5 V regulator from the 12 V side to the XIAO's 5V pin, through a
   diode so USB can still be plugged in.

## Improvements, in order of value

1. Move pitch off GPIO 21 (firmware and one wire).
2. Confirm 6.0 V at the buck.
3. 10 kΩ pulldown on each signal wire; 220 Ω in series at the XIAO end protects the pin.
4. 1000 µF 16 V electrolytic plus a 10 µF ceramic across the rails at rows 13-17.
5. Fuse in the + supply wire.
6. Replace the flying leads with two 3-pin headers soldered at rows 13-17 so the servos plug
   straight into the board. This removes the largest avoidable drop (0.23 V to 0.13 V).
7. Stranded 20 AWG for the supply pair, tied down. Electrically minor; mechanically worth it.

To replace assumptions with measurements: the buck's output voltage, the flying-lead and servo-lead
lengths, and each servo's stall current (hold the horn briefly with an ammeter in the + wire).

## Finishing hardware

![Proposed wiring](wiring_proposed.svg)

Redraw with `python3 electronics/wiring_diagram.py`.

| Job | Part | Why |
|---|---|---|
| Board | Generic "solderable breadboard" PCB, half size (sold in multipacks) | Same hole and rail layout as the Perma-Proto, so this design moves over unchanged, at a fraction of the price. Plain perfboard is cheaper still but has no rails. |
| XIAO | Two 1x7 female socket strips, 0.1 inch | The XIAO lifts out for reuse or replacement. |
| Servos | Two 1x3 male pin headers at the board edge, plus one 30 cm servo extension lead (male to female) per servo | Servo plugs are 0.1 inch female and push straight onto male pins. The extension lead stays with the box; the servo unplugs at the joint, so the mount comes away without opening anything. |
| Power in | 2-pin 5.08 mm screw terminal block soldered to the rails | Fits the 0.1 inch grid; takes 20 AWG stranded with ferrules. |
| Fuse | Inline mini blade fuse holder with a 3 A fuse, in the + wire from the buck | No board space, and the fuse can be changed by hand. |
| Capacitors, resistors | Through-hole, soldered across the rails next to the headers | |
| Switch | The Tamiya switch already bought, or a panel rocker, in the 12 V + wire | Switches the buck and both servos. |
| Power inlet | Panel-mount XT60 socket in the enclosure wall | The adapter already ends in XT60. |
| Mounting | M3 standoffs or printed posts for the board and the buck module | Check the board's hole size; some generic boards are drilled for M2 or M2.5. |
| Enclosure | 3D-printed box with a screwed lid | Openings: XT60, switch, a slot for the two servo headers, USB-C for the XIAO, vents over the buck's heatsink. A cable tie anchor inside for the supply wires. |

Servo plugs are not keyed. Mark the signal side of each header on the enclosure, and label which is
yaw and which is pitch.
