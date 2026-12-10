# RILEY: ESP32 edition

This version of RILEY has its electronics in the head:

| Part | Where it goes | How it is held |
|---|---|---|
| **ESP32 DevKit V1 (30-pin)** | Lies flat in the head on two rails, with the pins pointing down | The USB socket sits in a pocket in the back wall and a small tooth stops the front edge. It needs no screws. |
| **0.96" OLED XFP1116-07AY** | Behind a window in the visor, where it shows the eyes | A printed clamp with 2 × M2 screws |
| **MAX4466 mic module** | Behind the left ear (left as you face the robot). That ear is printed as a sound grille. | The capsule presses into a collar with crush ribs. It needs no screws. |

The USB cable plugs into the **back of the head**. The body, base and arms have no wires, and the head still sits on the neck peg as before.

> **Size:** the whole kit is scaled **1.5×** (about 108 × 81 × 144 mm). At the original size, the ESP32 (51 mm long) cannot fit anywhere.

## Files

- `print_ready/` holds every part already laid in its print orientation. Import the files without rotating them.
- `assembled_pose/` holds the same parts in their assembled positions. `99_ref_parts.stl` is a simplified model of the electronics for checking fit. **Do not print it.**
- `preview_sections.png` shows cut-through views of the head with everything installed.
- `build_riley_esp32.py` is the parametric generator. Edit the numbers at the top and run it again (see "Changing the design").
- `riley_eyes_test/` is an Arduino test sketch: the eyes blink and widen when there is a loud sound.

### New or changed parts

| File | Notes | Orientation on the bed |
|---|---|---|
| `03_head_electronics` | Hollow head with a 2.4 mm wall. It contains the ESP32 rails, the USB opening, the mic collar and the visor ledge. | **Back face down**. It needs no supports because all internal overhangs are 45° chamfers. |
| `04_visor_oled` | Visor with the OLED window and pockets for the glass and module. The eye recesses are filled in. | Front face down |
| `20_oled_clamp` | Holds the OLED in the visor | Flat side down |
| `10_ear_left_mic` | Ear with a grille and a hollow peg that lets sound through | Grille face down |

The other parts are the original ones scaled 1.5×. You no longer need the eyes and glints (05, 06, 08, 09) because the OLED draws the eyes.

## Bill of materials

- ESP32 DevKit V1 (30-pin) with pin headers already soldered
- 0.96" 128×64 I²C OLED module (SSD1306). This is the XFP1116-07AY glass on a 4-pin board.
- MAX4466 electret mic module (Adafruit 1063 or the generic version)
- 2 × M2 × 6 screws for the OLED clamp
- 2 × M2 × 8 screws to hold the visor, fitted from under the head
- 7 × female-female Dupont jumper wires, 10 cm long, plus one Y-splice for 3V3 (or solder it)
- Optional: a small piece of foam tape

> **If you have the bare XFP1116-07AY glass with its 30-pin FPC and no board,** it cannot connect straight to the ESP32. It needs a driver circuit (charge-pump capacitors and resistors). The visor pocket fits the bare glass, and the clamp holds it, but the simplest option is the ready-made 4-pin I²C module that uses the same glass.

## Print settings
PLA or PETG, 0.2 mm layers, 3 walls, 15% infill. **No supports are needed.** The head is about 92 × 65 × 73 mm on the bed.

## Wiring

| From | To ESP32 |
|---|---|
| OLED VCC | 3V3 |
| OLED GND | GND |
| OLED SCL | GPIO 22 |
| OLED SDA | GPIO 21 |
| MAX4466 VCC | 3V3 (shared with the OLED through the Y-splice) |
| MAX4466 GND | the second GND pin |
| MAX4466 OUT | GPIO 34 (ADC1, input-only) |

Power the MAX4466 from **3V3, not 5 V**. Its output swings up to its supply voltage, and the ESP32's analog input only handles up to 3.3 V.

## Assembly (about 15 minutes)

1. **Body, base and arms:** assemble them the same way as the original kit.
2. **Mic:** solder the pins on the MAX4466 so they point **away from the capsule**. Push the capsule into the collar inside the head, behind the left ear hole, with the pins at the top. The crush ribs hold it in place.
3. **Mic ear:** press the hollow peg of `10_ear_left_mic` into the 10.3 mm hole. If it is loose, add a drop of glue on the **outside edge only**, so no glue reaches the sound path.
4. **OLED:** place the glass face-down into the pocket on the back of the visor. If you have the module, the header goes at the top. Put the clamp on top, with its two bars on the left and right edges of the module board. Fit 2 × M2 × 6 screws. If the module is loose because the board is thinner than 1.2 mm, add a strip of foam tape under the bars.
5. **ESP32:** connect the Dupont wires to its pins first, then route them through the large front opening. Lower the USB end into the pocket in the back wall, then lay the board flat on the rails so its front edge drops behind the small teeth.
6. **Connect the OLED and mic wires** to the ESP32, and push the slack down beside the rails.
7. **Visor:** push the visor in. Its U-shaped plug locates it in the opening. Fit 2 × M2 × 8 screws from **under the head**, near the front.
8. Put the head on the neck peg and plug in USB at the back. Flash `riley_eyes_test` and adjust the gain screw on the MAX4466 while watching the Serial Plotter.

## Maintenance

- **Everything comes out through the face.** Remove the 2 screws under the head and pull the visor off; the OLED comes with it. Unplug the OLED's 4 wires.
- **ESP32:** unplug the USB cable, lift the front of the board over the teeth, and pull it out through the front. No tools are needed.
- **Mic:** pull it straight back out of the collar. Its gain pot faces into the head, so you can adjust it with the visor removed.
- **OLED:** remove the 2 clamp screws to replace the display.
- **Software updates:** the USB port is always reachable at the back of the head. You can also use OTA updates over WiFi.

## Changing the design

You need Python with `pip install trimesh manifold3d numpy`. Then run:

```powershell
python build_riley_esp32.py <unzipped original kit folder> .
```

Useful settings at the top of the script:
- **38-pin ESP32-DevKitC:** set `ESP_LEN = 54.4` and `ESP_W = 28.0`.
- **OLED eyes misaligned:** `OLED_C` moves the OLED and `OLED_WINDOW` resizes the window.
- **Mic fit:** `MIC_COLLAR_ID` sets the collar size. 10.0 mm suits a 9.7 mm capsule; use 9.8 mm for a tighter grip.
- **Different overall size:** `S` sets the scale. Do not go below 1.5, or the ESP32 will not fit.

The script prints a fit check that reports any overlap between the printed parts and the electronics models.
