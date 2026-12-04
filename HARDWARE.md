# Hardware Notes — YawPitch Camera Mount

Electronics: Seeed XIAO ESP32C3 on an Adafruit Perma-Proto, two servos
(bottom = YAW on GPIO 7 / pad D5, top = PITCH on GPIO 5 / pad D3; frozen 2026-12-04), servo power at ~7.4 V.
Firmware exposes a TCP line protocol on port 3000 and an HTTP API on port 80
(see `TiltShiftPan/TiltShiftPan.ino`); a 5-second `[hb]` heartbeat on the
serial console (115200) reports heap, WiFi, positions, and command counters.

The soldered board as built, a simulation of its power wiring, and the issues found are in
`electronics/WIRING.md`.

## Observed problems these TODOs address

- **Phantom servo moves**: a yaw servo with power but a *floating* signal wire
  fired randomly while the pitch servo ran. Noise on the shared rail/ground is
  strong enough to be decoded as real PWM pulses.
- **Intermittent freeze**: servos stopped responding after a few minutes of UI
  use. Leading suspect is the servo power path: Dupont jumper contacts
  (~1 A rating) carrying 2–3 A servo transients, no bulk capacitance, long
  untwisted supply leads, and motor return current sharing conductors with the
  XIAO's signal ground.

## Target power architecture

```
[12 V PSU or 7 V pack] ──(XT60/switch)──> servo power bus ──> both servos
                                   │
                                   ├── 470–1000 µF electrolytic + 0.1 µF at the bus
                                   └── single dedicated GND wire to XIAO GND (star point)

XIAO GPIO 7 / GPIO 5 ──(100–330 Ω series)──> servo signal pins
```

Servo V+ and GND never pass through the proto board or Dupont jumpers;
only signal wires visit the XIAO.

## TODO — both configurations

- [ ] Replace Dupont jumpers in the servo **power** path with 20–22 AWG
      stranded wire, direct from the supply to the servo connectors
      (small screw-terminal or soldered power bus).
- [ ] Add 470–1000 µF electrolytic (16 V+) + 0.1 µF ceramic across the servo
      bus, physically close to the servo connectors.
- [ ] Star ground: servo grounds return directly to the supply terminal; one
      dedicated wire from that terminal to XIAO GND; servo current never
      shares a conductor with the signal ground reference.
- [ ] Twist each V+/GND pair; shorten all power runs to minimum length; route
      signal wires away from power wires.
- [ ] 100–330 Ω series resistor at the XIAO end of each servo signal line.
- [ ] 10 kΩ pulldown on any servo signal line that may sit disconnected
      (prevents phantom moves).
- [ ] Verify the servo rail cannot reach the XIAO 5V pin (continuity check
      with servo supply off). The onboard regulator is not rated for 7.4 V.
- [ ] Check the KPower P0260 (26 g analog) voltage rating — many analog
      plastic-gear servos are 4.8–6 V parts. If so, run it at 6 V or swap the
      digital metal-gear servo (DM08YY / RDM090) onto that axis.
- [ ] Strain-relieve wires at the proto board; then wiggle-test every power
      joint while watching the `[hb]` serial heartbeat to catch intermittents.

## TODO — 12 V PSU + buck converter (bench)

- [ ] Mount the buck-boost module to the base (it currently floats loose with
      live screw terminals).
- [ ] Set/confirm buck output: 7.4 V max for the digital servos, 6 V if the
      analog P0260 stays in the system.
- [ ] Use the XT60 pair between the Lynxmotion 12 V PSU and the buck input.
- [ ] Keep the XIAO on USB-C (also gives the serial console). USB ground and
      buck ground are already common — no extra bonding needed beyond the
      star-ground wire.

## TODO — 7 V battery pack (portable)

- [ ] Wire: pack → Tamiya mini power switch → XT60 → servo bus. Servos run
      direct from the pack.
- [ ] Know the real voltage: a "7.4 V" 2S pack is ~8.4 V fully charged. Verify
      every servo on the bus tolerates 8.4 V, or insert the buck set to
      6–7.4 V between pack and bus.
- [ ] Power the XIAO without USB: 5 V regulator (the buck-boost set to 5 V, or
      a small separate 5 V buck) from the switched pack into the XIAO 5V pin.
      Never feed pack voltage to the XIAO directly.
- [ ] Brownout margin: servo stall transients sag the pack. Keep the bulk cap
      spec above; if the XIAO resets during fast moves (watch for `up=` resets
      in the heartbeat), add a diode + ≥220 µF on the XIAO's 5 V feed.
- [ ] Li-ion/LiPo protection: use a pack with a protection/BMS board or add a
      low-voltage alarm — the mount has no undervoltage cutoff.
- [ ] Future firmware: battery voltage monitor via ADC divider on a spare
      XIAO pin, reported in `/status` and the heartbeat.
