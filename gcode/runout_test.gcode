; Sidewinder X1 filament runout test (Touchscreen-handled sensor on PB0)
; Print this from the Touchscreen's SD card. When the screen shows
; "Runout test: unload filament", press the extruder lever and pull the
; filament up and out of the extruder AND the runout sensor.
; Expected: the Touchscreen pauses the job and shows a runout message.
; Reload the filament, resume, and the job ends.
M117 Runout test: heating
G90
M83
M104 S210
G28
G0 Z30 F600
G0 X150 Y300 F7200 ; bed to the front
M109 S210
M117 Runout test: unload filament
G4 S5
G4 S5
G4 S5
G4 S5
G4 S5
G4 S5
G4 S5
G4 S5
G4 S5
G4 S5
G4 S5
G4 S5
G4 S5
G4 S5
G4 S5
G4 S5
G4 S5
G4 S5
G4 S5
G4 S5
G4 S5
G4 S5
G4 S5
G4 S5
G4 S5
G4 S5
G4 S5
G4 S5
G4 S5
G4 S5
G4 S5
G4 S5
G4 S5
G4 S5
G4 S5
G4 S5
M117 Runout test finished
M104 S0
M84 X Y E
; end
