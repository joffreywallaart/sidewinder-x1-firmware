; ---- Sidewinder X1 end G-code (OrcaSlicer) v1 (2026-12-16) ----
; Paste into Printer settings > Machine G-code > Machine end G-code.
; Bump the version on every change, so a sliced file shows which one it has.
G91
G1 E-2 F2700                       ; retract
G1 Z10 F600                        ; lift
G90
G0 X150 Y300 F6000                 ; present the print (bed to the front)
M104 S0
M140 S0
M107
M220 S100                          ; reset speed override
M221 S100                          ; reset flow override
M84 X Y E                          ; keep Z powered so the gantry stays put
