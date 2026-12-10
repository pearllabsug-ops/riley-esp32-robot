"""
RILEY robot - ESP32 edition generator.

Takes the original RILEY kit (assembled_pose STLs), scales it 1.5x and turns the
head into an electronics housing for:
  * ESP32 DevKit V1 (30-pin, 51.4 x 28.3 mm)  - rests on two rails, USB port out the back of the head
  * 0.96" OLED XFP1116-07AY (bare glass or the common 4-pin module) - behind a window in the visor
  * MAX4466 electret mic module - capsule press-fits into a collar behind the left ear (ear = grille)

Usage:  python build_riley_esp32.py <path-to-unzipped-kit> <output-dir>
Needs:  pip install trimesh manifold3d numpy
All dimensions below are in mm in the final (scaled) assembled coordinate frame:
  +x = to your right when you face the robot, -y = FRONT (face), +z = up.
"""
import os, sys
import numpy as np
import trimesh
from manifold3d import Manifold, Mesh, CrossSection, JoinType

S = 1.5            # overall scale of the original kit
WALL = 2.4         # head shell wall thickness after scaling

# ---------------- component parameters (edit these if your parts differ) ----------------
ESP_LEN, ESP_W, ESP_PCB = 51.4, 28.3, 1.6       # ESP32 DevKit V1 30-pin. 38-pin DevKitC: 54.4 x 28.0
ESP_PCB_Z = 101.0                               # height of PCB underside (leaves ~16 mm for Dupont plugs below)
USB_POCKET = (10.0, 4.6, 1.2)                   # receptacle locating pocket w, h, depth (fits micro-USB and USB-C)
USB_PORT = (13.0, 9.0)                          # cable-plug opening in the back of the head
OLED_C = (0.0, 113.3)                           # x, z centre of the OLED glass (= where the printed eyes were)
OLED_GLASS = (27.1, 19.7, 1.6)                  # pocket for 26.7 x 19.26 x 1.4 glass
OLED_WINDOW = (24.6, 16.4)                      # visible window (covers the active area in either orientation)
OLED_MODULE = (28.4, 31.0)                      # recess for the 27.3 x 27.8 module PCB (extra height = tolerance)
MIC_C = (0.0, 108.0)                            # y, z of the left-ear sound port (= original ear peg)
MIC_COLLAR_ID, MIC_COLLAR_OD, MIC_COLLAR_LEN = 10.0, 14.0, 3.5   # capsule is 9.7 mm
CLR = 0.25                                      # sliding clearance per side

# ---------------- helpers ----------------
def tm2mf(m):
    return Manifold(Mesh(vert_properties=np.asarray(m.vertices, np.float32),
                         tri_verts=np.asarray(m.faces, np.uint32)))

def mf2tm(m):
    mesh = m.to_mesh()
    return trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts), process=False)

def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])

def rrect(w, h, r, cx=0.0, cy=0.0):
    r = min(r, w / 2 - 0.01, h / 2 - 0.01)
    return CrossSection.square([w - 2 * r, h - 2 * r], center=True).offset(r, JoinType.Round, 2.0, 48).translate([cx, cy])

def prism_y(cs, y0, y1):
    """Extrude an (x,z) cross-section along y from y0 to y1."""
    return Manifold.extrude(cs, y1 - y0).rotate([90, 0, 0]).translate([0, y1, 0])

def cyl_x(r, x0, x1, y, z, seg=64):
    return Manifold.cylinder(x1 - x0, r, r, seg).rotate([0, 90, 0]).translate([x0, y, z])

def cyl_z(r, z0, z1, x, y, seg=64):
    return Manifold.cylinder(z1 - z0, r, r, seg).translate([x, y, z0])

def largest(m):
    parts = m.decompose()
    return max(parts, key=lambda p: p.volume()) if len(parts) > 1 else m

def load(kit, name, folder='assembled_pose'):
    return trimesh.load(os.path.join(kit, folder, name + '.stl'))

def scaled(kit, name, folder='assembled_pose'):
    m = load(kit, name, folder)
    m.apply_scale(S)
    return m

# ---------------- head ----------------
def build_head(kit):
    h0 = load(kit, '03_head')
    lo, hi = h0.bounds
    c = (lo + hi) / 2
    t = WALL / S
    k = (hi - lo - 2 * t) / (hi - lo)
    cav = h0.copy()
    cav.apply_translation(-c); cav.apply_scale(1.0); cav.vertices *= k; cav.apply_translation(c)
    cav.apply_scale(S)
    hs = scaled(kit, '03_head')
    H, CAV = tm2mf(hs), tm2mf(cav)

    # visor pocket in the original head: x +-36.9, z 83.3..135.4, floor at y=-24.9
    pocket = prism_y(rrect(73.8, 52.1, 4.5, 0, 109.35), -36.0, -24.8)
    solid = H + CAV + pocket                       # head with everything filled = outer envelope

    shell = H - CAV
    # restore original material around the neck socket and the right ear hole
    shell += H ^ cyl_z(9.6, 77.0, 88.2, 0, 0)
    shell += H ^ cyl_x(6.5, 36.0, 47.0, 0, 108.0)

    # ledge the visor seats on (visor back face at y=-32.25) + 45 deg chamfer behind it (support-free print)
    VIS_BACK, LEDGE_BACK = -32.25, -23.0
    op_w, op_z0, op_z1 = 62.0, 88.5, 131.5
    opening_cs = rrect(op_w, op_z1 - op_z0, 3.0, 0, (op_z0 + op_z1) / 2)
    ledge = solid ^ box(-60, 60, VIS_BACK, LEDGE_BACK, 60, 160)
    grow = 40.0
    frustum = (prism_y(opening_cs, LEDGE_BACK - 0.01, LEDGE_BACK) +
               prism_y(rrect(op_w + 2 * grow, op_z1 - op_z0 + 2 * grow, 3.0 + grow, 0, (op_z0 + op_z1) / 2),
                       LEDGE_BACK + grow, LEDGE_BACK + grow + 0.01)).hull()
    chamfer = (solid ^ box(-60, 60, LEDGE_BACK, LEDGE_BACK + 20, 60, 160)) - frustum
    head = shell + ledge + chamfer
    head -= prism_y(opening_cs, VIS_BACK - 0.5, LEDGE_BACK + 0.5)

    # ---- ESP32 cradle: two rails under the middle of the board + front stop tooth
    back_in = 34.85                                 # inner face of the back wall
    esp_front = back_in - ESP_LEN
    for xc in (-5.0, 5.0):
        rail = box(xc - 1, xc + 1, esp_front - 0.9, back_in + 0.5, 76, ESP_PCB_Z)
        tooth = box(xc - 1, xc + 1, esp_front - 0.9, esp_front - 0.2, ESP_PCB_Z - 1, ESP_PCB_Z + 1.4)   # stops the PCB edge, stays below the module
        head += (rail + tooth) ^ solid
    # receptacle locating pocket + cable opening in the back wall
    usb_z = ESP_PCB_Z + ESP_PCB + 1.5
    head -= prism_y(rrect(USB_POCKET[0], USB_POCKET[1], 0.8, 0, usb_z), back_in - 0.5, back_in + USB_POCKET[2])
    head -= prism_y(rrect(USB_PORT[0], USB_PORT[1], 2.0, 0, usb_z), back_in + USB_POCKET[2] - 0.01, 45)

    # ---- microphone: sound port through the left wall + press-fit collar for the capsule
    my, mz = MIC_C
    wall_in = -(hs.bounds[1][0] - WALL)             # -43.95
    collar = cyl_x(MIC_COLLAR_OD / 2, wall_in - 0.5, wall_in + MIC_COLLAR_LEN, my, mz)
    head += collar
    head -= cyl_x(10.3 / 2, wall_in - 6, wall_in + 0.01, my, mz)                       # ear tube hole
    head -= cyl_x(MIC_COLLAR_ID / 2, wall_in - 0.01, wall_in + MIC_COLLAR_LEN + 1, my, mz)
    for a in (45, 135, 225, 315):                                                       # 4 crush ribs
        rr = MIC_COLLAR_ID / 2 - 0.25
        head += box(wall_in + 0.5, wall_in + MIC_COLLAR_LEN, -0.4, 0.4, rr, rr + 0.6).rotate([a, 0, 0]).translate([0, my, mz])

    # ---- visor retaining screws (M2 x 8 from underneath the head)
    for sx in (-20, 20):
        head -= cyl_z(1.15, 60, 93.5, sx, -29.75, 24)
        head -= cyl_z(2.2, 60, 84.5, sx, -29.75, 32)

    return largest(head), solid

# ---------------- visor with OLED window ----------------
def build_visor(kit):
    V = tm2mf(scaled(kit, '04_visor'))              # x+-36.6  y -39.45..-32.25  z 83.6..135.1
    y_front, y_back = -39.45, -32.25
    V += box(-26, 26, y_front, y_back, 101, 126) ^ prism_y(rrect(73.2, 51.45, 4.0, 0, 109.35), y_front, y_back)  # fill eye recesses
    ox, oz = OLED_C
    skin = 1.0
    gy0 = y_front + skin
    # window with 45 deg flare toward the viewer
    win = (prism_y(rrect(*OLED_WINDOW, 1.0, ox, oz), gy0 - 0.01, gy0 + 0.01) +
           prism_y(rrect(OLED_WINDOW[0] + 2 * skin + 0.4, OLED_WINDOW[1] + 2 * skin + 0.4, 1.5, ox, oz), y_front - 0.2, y_front - 0.19)).hull()
    V -= win
    V -= prism_y(rrect(OLED_GLASS[0], OLED_GLASS[1], 0.5, ox, oz), gy0, gy0 + OLED_GLASS[2])
    V -= prism_y(rrect(OLED_MODULE[0], OLED_MODULE[1], 1.0, ox, oz), gy0 + OLED_GLASS[2], y_back + 1)
    for sx in (-18, 18):                                       # clamp screw pilots (M2 self-tapping)
        V -= Manifold.cylinder(5.0, 0.8, 0.8, 24).rotate([90, 0, 0]).translate([sx, y_back + 0.01, oz])
    # locating plug (U-shape, open at the top) that drops into the head opening
    op_w, op_z0, op_z1 = 62.0, 88.5, 131.5
    pd = 3.0
    outer = prism_y(rrect(op_w - 2 * CLR, op_z1 - op_z0 - 2 * CLR, 2.75, 0, (op_z0 + op_z1) / 2), y_back - 0.01, y_back + pd)
    inner = prism_y(rrect(op_w - 2 * CLR - 4, op_z1 - op_z0 - 2 * CLR - 4, 1.0, 0, (op_z0 + op_z1) / 2), y_back - 1, y_back + pd + 1)
    plug = outer - inner - box(-40, 40, y_back - 1, y_back + pd + 1, 110, 140)
    V += plug
    for sx in (-20, 20):                                       # screw bosses for the M2 screws from below
        V += box(sx - 2.75, sx + 2.75, y_back - 0.01, y_back + 5.0, op_z0 + CLR, op_z0 + CLR + 5.0)
        V -= cyl_z(0.8, op_z0, op_z0 + CLR + 4.3, sx, -29.75, 24)
    return V

# ---------------- OLED clamp (screws onto the visor from behind) ----------------
def build_clamp():
    ox, oz = OLED_C
    y_back = -32.25
    plate = prism_y(rrect(42, 34, 3, ox, oz), y_back, y_back + 2.0)
    plate -= prism_y(rrect(21, 30, 1.5, ox, oz), y_back - 1, y_back + 3)       # pins / FPC / parts pass through
    for sx in (-18, 18):
        plate -= Manifold.cylinder(5, 1.15, 1.15, 24).rotate([90, 0, 0]).translate([sx, y_back + 3, oz])
    # two pressure bars that push the module PCB (or glass) forward
    pcb_back = -39.45 + 1.0 + OLED_GLASS[2] + 1.2          # glass pocket bottom + 1.2 mm PCB
    for sx in (-1, 1):
        x0, x1 = (11.4, 13.6) if sx > 0 else (-13.6, -11.4)
        plate += box(x0, x1, pcb_back + 0.05, y_back + 0.01, oz - 12, oz + 12)
    return plate

# ---------------- left ear = microphone grille ----------------
def build_ear_mic(kit):
    E = tm2mf(scaled(kit, '10_ear_left'))          # pad x -53.1..-46.35, original peg beyond
    xo = -46.35
    E = E ^ box(-60, xo, -20, 20, 80, 130)
    my, mz = MIC_C
    E += cyl_x(5.0, xo - 0.5, xo + 2.2, my, mz)
    E -= cyl_x(3.5, -51.5, xo + 3, my, mz)
    holes = [(0, 0)] + [(2.3 * np.cos(a), 2.3 * np.sin(a)) for a in np.radians(np.arange(0, 360, 60))]
    for dy, dz in holes:
        E -= cyl_x(0.7, -60, -51.0, my + dy, mz + dz, 20)
    return E

# ---------------- dummy components for fit checks ----------------
def components():
    back_in = 34.85
    f = back_in - ESP_LEN
    z = ESP_PCB_Z
    c = {}
    c['esp_pcb'] = box(-ESP_W / 2, ESP_W / 2, f, back_in, z, z + ESP_PCB)
    c['esp_module'] = box(-9, 9, f - 0.5, f + 25.5, z + ESP_PCB, z + ESP_PCB + 3.2)
    c['esp_usb'] = box(-3.9, 3.9, back_in - 5, back_in + 0.9, z + ESP_PCB, z + ESP_PCB + 2.9)
    c['esp_headers'] = (box(-13.95, -11.45, f + 7, back_in - 6.5, z - 2.5, z) + box(11.45, 13.95, f + 7, back_in - 6.5, z - 2.5, z))
    c['esp_duponts'] = (box(-14.0, -11.4, f + 7, back_in - 6.5, z - 16.5, z - 2.5) + box(11.4, 14.0, f + 7, back_in - 6.5, z - 16.5, z - 2.5))
    ox, oz = OLED_C
    gy = -39.45 + 1.0
    c['oled_glass'] = box(ox - 13.35, ox + 13.35, gy, gy + 1.4, oz - 9.63, oz + 9.63)
    c['oled_pcb'] = box(ox - 13.65, ox + 13.65, gy + 1.6, gy + 2.8, oz - 13.9, oz + 13.9)
    c['oled_header'] = box(ox - 5.1, ox + 5.1, gy + 2.8, gy + 2.8 + 22, oz + 10.5, oz + 13.1)
    my, mz = MIC_C
    wi = -43.95
    c['mic_capsule'] = cyl_x(4.85, wi + 0.3, wi + 4.8, my, mz)
    c['mic_pcb'] = box(wi + 4.8, wi + 6.4, my - 7, my + 7, mz - 7, mz + 13.3)
    c['mic_back_parts'] = box(wi + 6.4, wi + 10, my - 5, my + 5, mz - 5, mz + 9)
    c['mic_pins_dupont'] = box(wi + 6.4, wi + 6.4 + 22, my - 4, my + 4, mz + 9.5, mz + 12.3)
    return c

# ---------------- print orientation ----------------
def lay(m, rot):
    m = m.rotate(rot)
    (x0, y0, z0), (x1, y1, z1) = m.bounding_box()[:3], m.bounding_box()[3:]
    return m.translate([-(x0 + x1) / 2, -(y0 + y1) / 2, -z0])

def main(kit, out):
    os.makedirs(os.path.join(out, 'print_ready'), exist_ok=True)
    os.makedirs(os.path.join(out, 'assembled_pose'), exist_ok=True)
    head, solid = build_head(kit)
    visor = build_visor(kit)
    clamp = build_clamp()
    ear = build_ear_mic(kit)
    new = {
        '03_head_electronics': (head, [-90, 0, 0]),      # back face on the bed
        '04_visor_oled': (visor, [90, 0, 0]),            # front face on the bed
        '20_oled_clamp': (clamp, [-90, 0, 0]),           # flat plate on the bed, bars up
        '10_ear_left_mic': (ear, [0, -90, 0]),           # grille face on the bed
    }
    for name, (m, rot) in new.items():
        mf2tm(m).export(os.path.join(out, 'assembled_pose', name + '.stl'))
        mf2tm(lay(m, rot)).export(os.path.join(out, 'print_ready', name + '.stl'))
    # unchanged parts, scaled
    keep = ['01_base', '02_body', '07_nose', '11_ear_right', '12_arm_left', '13_arm_right',
            '14_chest_display', '15_chest_led', '16_slots_panel', '17_slot_led_A', '18_slot_led_B', '19_slot_led_C']
    for n in keep:
        scaled(kit, n, 'print_ready').export(os.path.join(out, 'print_ready', n + '.stl'))
        scaled(kit, n).export(os.path.join(out, 'assembled_pose', n + '.stl'))
    comps = components()
    ref = Manifold.batch_boolean(list(comps.values()), __import__('manifold3d').OpType.Add)
    mf2tm(ref).export(os.path.join(out, 'assembled_pose', '99_ref_parts.stl'))
    # fit report
    print('fit check (overlap volume mm^3, should be ~0):')
    for cn, cm in comps.items():
        for pn, pm in (('head', head), ('visor', visor), ('clamp', clamp), ('ear', ear)):
            v = (cm ^ pm).volume()
            if v > 0.05:
                print(f'  {cn} x {pn}: {v:.2f}')
    for pn, pm in (('visor', visor), ('clamp', clamp), ('ear', ear)):
        v = (pm ^ head).volume()
        print(f'  part {pn} x head overlap: {v:.2f}')
    print('clamp x visor overlap:', round((clamp ^ visor).volume(), 2))
    for cn, cm in comps.items():
        inside = (cm ^ solid).volume() / cm.volume()
        if inside < 0.999 and not cn.startswith('esp_usb'):
            print(f'  WARNING {cn} only {inside*100:.1f}% inside the head envelope')

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
