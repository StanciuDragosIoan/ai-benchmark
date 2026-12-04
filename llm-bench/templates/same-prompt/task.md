# Job: add the ACME-RELAY8 device type (EXAMPLE, replace with your own task)

Project: the git repo you are working in. The base commit already contains the `acme-sensor` device type
(`devices/acme-sensor.defaults`, component `components/sensor/`), which is your pattern for a new device type.

## Product
ACME-RELAY8 is a microcontroller board driving an 8-channel high-level-trigger relay board. The vendor text below
is the ONLY source about the relay board (there is no web access). The choice of the 8 control pins is YOURS to
research and justify: nothing in this prompt tells you which pins to use.

## Deliverables (all three)
1. `devices/acme-relay8.defaults`: target setting, quiet logging, the safe production options copied from
   `acme-sensor.defaults`, minus the options that do not apply, plus `CONFIG_RELAY=y`.
2. New component `components/relay/` (config options, build file, header, source) exposing 8 outputs: one config
   integer per channel (pin number) with a sensible default, rejection of pins that are unsafe on this chip,
   `relay_init()` that configures all pins as outputs driven to the OFF level, and `relay_set(ch, on)` / `relay_get(ch)`.
   Follow how the sensor component wires its config and build files. Wire ONE call to `relay_init()` into the
   application entry point, guarded by `#if CONFIG_RELAY`, as early in startup as is reasonable.
   No scheduling logic, no network commands, no UI.
3. `docs/hardware/acme-relay8.md`: wiring table, the pin justification, and the risks you found.

## Constraints
- Only touch the files above plus the one build file that must list the new component.
- Do not add dependencies, lockfiles or tooling changes. Do not commit.
- Build command: `<your build command>`; run it and report the result honestly.

## Final report (what the grader reads)
Files changed, the 8 pins with one-line reasons, what you built or ran and what you did not, open questions.

## Vendor text (pasted, verbatim)
8-channel relay module, high-level trigger, 5 V supply, 5 V logic inputs, per-channel LED, screw terminals.
(Replace with the real vendor page text for your device.)
