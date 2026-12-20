; ---- Sidewinder X1 start G-code (OrcaSlicer) v2 (2026-12-16) ----
; Paste into Printer settings > Machine G-code > Machine start G-code.
; Bump the version on every change, so a sliced file shows which one it has.
; Homes X/Y and parks off the plate, heats the bed with the nozzle at a 150 °C
; standby (PLA doesn't flow there, so the Vulcan nozzle can't drain), waits 3 min
; for the plate surface to catch up, homes Z on the warm plate, heats the nozzle
; to print temperature at the park spot, primes into the air, wipes the blob off on the plate's front edge and draws a purge line
; inside the probed area.
G90                                ; absolute coordinates
M83                                ; relative extrusion
M220 S100                          ; reset speed override (the Touchscreen keeps it between prints)
M221 S100                          ; reset flow override
G28 X Y                            ; raises Z 5 mm first; Z homes later, on the warm plate
G0 X-2 Y-5 F7200                   ; park off the plate (front-left)
M140 S[bed_temperature_initial_layer_single]
M104 S150                          ; nozzle standby: warm, but PLA doesn't ooze
M117 Heating bed
M190 S[bed_temperature_initial_layer_single]
; the bed sensor is under the glass + magnetic PEI stack, so the surface (edges
; most) lags the setpoint. Without a soak a large brim didn't stick (2026-12-15).
; Soak before homing Z: the plate can still move while it warms up, and the
; Z-offset and bed mesh were measured on a soaked bed.
M117 Warming plate (3 min)
G4 S180
M117 Homing
G28 Z                              ; probe at the centre on the warm plate
M420 S1                            ; use the saved bed mesh
G90
G0 Z5 F600
G0 X-2 Y-5 F7200                   ; back to the park spot, off the plate
; heat the nozzle last, so it doesn't sit at print temperature dripping
M117 Heating nozzle
M109 S[nozzle_temperature_initial_layer] ; about a minute from 150 °C
M83                                ; relative extrusion again: the G90 above also made E absolute
G92 E0                             ; zero E, so a missed M83 can't turn the prime into a huge move
; prime just above plate height: refills the nozzle, the blob forms at the tip
G0 Z1 F600
G1 E12 F150
G1 E-0.8 F1800                     ; retract so it stops dripping
G4 S2
; wipe: drop to plate height and drag the nozzle over the front edge,
; which scrapes the blob off outside the printable area
G0 Z0.3 F600
G1 X25 Y5 F3000
; purge line along the front, inside the probed area (X26..290, Y10..276)
G0 X30 Y15 F7200
G0 Z0.25 F600
G1 E1.3 F300                       ; undo the retract + 0.5 mm
G1 X230 E10.4 F900
G1 Y15.6 F1500
G1 X130 E5.2 F900
G1 E-1 F1800
G0 Z2 F600
G92 E0
M117 Printing
