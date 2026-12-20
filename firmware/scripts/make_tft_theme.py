#!/usr/bin/env python3
"""Render the "A-mono" Touchscreen theme for BIGTREETECH TouchScreenFirmware V28
(TFT28, 320x240) from Material Design Icons (MDI by Pictogrammers, the set Home
Assistant uses; Apache-2.0 licence, @mdi/svg 7.4.47).

Style: white filled glyphs straight on the dark screen background (no tiles),
one orange Accent for anything that gets hot or pushes filament, and for Stop.
Every bitmap is filled with the menu background colour, because the firmware
draws icons as opaque rectangles.

The stock Unified theme is the spec: every BMP in its bmp/ folder gets a
replacement with the same name and size (checked), and its fonts are copied
unchanged. Tiles the firmware writes text onto follow the firmware's positions
(TFT/src/User/Variants/Resolution/TFT_320X240.h, Menu/StatusScreen.c,
Menu/PrintingMenu.c):
  - status_*   values are drawn BLACK centred on y=55, so the icon has a light
               grey pill on rows 45-65 (same rows as the stock strip); the white
               title ("T0", "Bed", "F0 ") is right-aligned at x=66, y=5.
  - infobox    the firmware fills x 2-148, y 45-66 with white and writes black
               text there; the white title goes on the dark top.
  - printing_* title and value are drawn in menu_font_color from x=37, so the
               glyph sits in the left 36 px and the rest stays dark.
  - global_*   16x16 glyphs on the title bar background, no tile.

Needs cairosvg + Pillow (in a Python venv).
Usage: make_tft_theme.py <stock_TFT28_dir> <mdi_svg_dir> <out_TFT28_dir>
"""
import io
import shutil
import sys
from pathlib import Path

import cairosvg
from PIL import Image, ImageDraw, ImageFont

SCREEN_BG = (0x12, 0x14, 0x17)   # title/menu background (config.ini)
WHITE = (0xF2, 0xF4, 0xF7)
ACCENT = (0xFF, 0x8A, 0x3D)
COOL = (0x5E, 0xB8, 0xFF)        # cooldown only
STRIP = (0xD9, 0xDD, 0xE3)       # status value pill (values are drawn black)
MUTED = (0x9A, 0xA3, 0xAE)

SS = 4                           # supersampling factor

# The Accent rule, in one place: glyphs that mean "gets hot", "pushes filament"
# or "Stop" are orange; everything else is white. Exceptions are set per icon:
# a hot glyph used for something that isn't hot (NOT_HOT) is white, and
# cooldown is COOL blue.
NOZZLE, BED, CHAMBER = 'printer-3d-nozzle-outline', 'heat-wave', 'cube-outline'
ACCENT_GLYPHS = {
    'fire', 'thermometer', 'printer-3d-nozzle-heat-outline', 'printer-3d-nozzle',
    NOZZLE, BED, CHAMBER,                                        # heat
    'arrow-down-bold', 'tray-arrow-down', 'tray-arrow-up',       # extrude, load, unload
    'stop-circle-outline',                                       # stop
}


# ---- icon layouts (coordinates in final 1x pixels) --------------------------

def G(name, colour=None):
    """One centred glyph (colour overrides the Accent rule)."""
    return [('glyph', name, 40, 35, 35, colour)]


def B(main, badge, colour=None):
    """Glyph with a smaller glyph in a bottom-right badge (colour overrides the Accent rule)."""
    return [('glyph', main, 38, 32, 32, colour), ('disc', 12, 54, 54), ('glyph', badge, 20, 54, 54)]


NOT_HOT = WHITE   # nozzle up/down are Z moves, so the nozzle glyph is white there


def BT(main, text):
    """Glyph with a short text badge (axis letter, speed)."""
    return [('glyph', main, 38, 32, 32), ('disc', 12, 54, 54), ('text', text, 14, 54, 54, True)]


def T(num, unit):
    """Typeset step size."""
    size = {1: 26, 2: 26, 3: 22}.get(len(num), 18)
    return [('text', num, size, 35, 30, True), ('text', unit, 12, 35, 51, False)]


def P(x, y):
    """Bed outline with the probed point marked."""
    return [('glyph', 'square-outline', 48, 35, 35), ('glyph', 'plus-thick', 14, x, y)]


PROBE = 'arrow-collapse-down'

ICONS = {
    # step sizes
    '001_mm': T('0.01', 'mm'), '01_mm': T('0.1', 'mm'), '1_mm': T('1', 'mm'),
    '10_mm': T('10', 'mm'), '100_mm': T('100', 'mm'),
    '1_degree': T('1', '°C'), '5_degree': T('5', '°C'), '10_degree': T('10', '°C'),
    'e_1_mm': T('1', 'mm'), 'e_5_mm': T('5', 'mm'), 'e_10_mm': T('10', 'mm'),
    'e_100_mm': T('100', 'mm'), 'e_200_mm': T('200', 'mm'),
    'e_1_percent': T('1', '%'), 'e_5_percent': T('5', '%'), 'e_10_percent': T('10', '%'),
    # main menu and navigation
    'heat': G('fire'), 'move': G('arrow-all'), 'home': G('home-outline'), 'print': G('printer-3d'),
    'extrude': G('arrow-down-bold'), 'fan': G('fan'), 'settings': G('cog-outline'),
    'leveling': G('grid'), 'mainmenu': G('view-grid-outline'), 'more': G('dots-horizontal'),
    'back': G('arrow-u-left-top'), 'apply': G('check-bold'), 'inc': G('plus-thick'),
    'dec': G('minus-thick'), 'page_up': G('chevron-up'), 'page_down': G('chevron-down'),
    'reset_value': G('restore'), 'custom': G('code-tags'), 'gcode': G('console'),
    # heating
    'bed': G(BED), 'nozzle': G(NOZZLE), 'chamber': G(CHAMBER),
    'preheat': G('printer-3d-nozzle-heat-outline'), 'preheat_both': B(BED, 'printer-3d-nozzle'),
    'cooldown': G('snowflake-thermometer', COOL), 'heat_fan': B('fan', 'thermometer'),
    'mpc_pid': B('chart-line-variant', 'thermometer'),
    # filament
    'load': G('tray-arrow-down'), 'unload': G('tray-arrow-up'),
    'tune_extruder': B('arrow-down-bold', 'ruler'),
    # movement
    'x_dec': BT('arrow-left-thick', 'X'), 'x_inc': BT('arrow-right-thick', 'X'),
    'y_dec': BT('arrow-down-thick', 'Y'), 'y_inc': BT('arrow-up-thick', 'Y'),
    'z_dec': BT('arrow-down-thick', 'Z'), 'z_inc': BT('arrow-up-thick', 'Z'),
    'x_home': BT('home-outline', 'X'), 'y_home': BT('home-outline', 'Y'),
    'z_home': BT('home-outline', 'Z'),
    'home_move': B('arrow-all', 'home-outline'), 'disable_steppers': G('lock-open-variant-outline'),
    'z_align': G('align-vertical-distribute'),
    # fan and speed
    'fan_full_speed': BT('fan', '100'), 'fan_half_speed': BT('fan', '50'),
    'slow_speed': G('speedometer-slow'), 'normal_speed': G('speedometer-medium'),
    'fast_speed': G('speedometer'), 'percentage': G('percent'),
    # printing
    'pause': G('pause'), 'resume': G('play'), 'stop': G('stop-circle-outline'),
    'babystep': B('layers-triple-outline', 'arrow-expand-vertical'),
    # files and media
    'file': G('file-code-outline'), 'folder': G('folder-outline'),
    'usb_disk': G('usb-flash-drive-outline'),
    'ontft_sd': B('sd', 'monitor'), 'onboard_sd': B('sd', 'chip'),
    # leveling and probe
    'bltouch': G(PROBE),
    'bltouch_deploy': B(PROBE, 'arrow-down-thin'), 'bltouch_stow': B(PROBE, 'arrow-up-thin'),
    'bltouch_test': B(PROBE, 'check'), 'bltouch_repeat': B(PROBE, 'repeat'),
    'bltouch_reset': B(PROBE, 'restore'), 'probe_offset': B(PROBE, 'arrow-expand-vertical'),
    'nozzle_up': B(NOZZLE, 'arrow-up-thin', NOT_HOT), 'nozzle_down': B(NOZZLE, 'arrow-down-thin', NOT_HOT),
    'leveling_on': B('grid', 'toggle-switch'), 'leveling_off': B('grid', 'toggle-switch-off-outline'),
    'mesh_editor': B('grid', 'pencil'), 'mesh_valid': B('grid', 'check-bold'),
    'z_fade': B('grid', 'trending-down'), 'manual_level': B('grid-large', 'hand-back-left-outline'),
    'level_corner': G('crop-free'), 'level_edge_distance': G('ruler'),
    'point_1': P(25, 45), 'point_2': P(45, 45), 'point_3': P(45, 25),
    'point_4': P(25, 25), 'point_5': P(35, 35),
    'delta_calibrate': G('triangle-outline'),
    # settings
    'machine_settings': G('wrench-outline'), 'feature_settings': G('format-list-checks'),
    'screen_settings': G('monitor-dashboard'), 'connection_settings': G('connection'),
    'parameter': G('tune-variant'), 'tuning': G('tune-vertical'),
    'eeprom_save': B('chip', 'content-save-outline'), 'eeprom_restore': B('chip', 'history'),
    'eeprom_reset': B('chip', 'restore'),
    'baud_rate': G('swap-horizontal-bold'), 'disconnect': G('power-plug-off-outline'),
    'language': G('translate'), 'rotate_ui': G('screen-rotation'),
    'touchscreen_adjust': G('crosshairs'), 'touch_mode': G('gesture-tap'),
    'marlin_mode': G('monitor'), 'screen_info': G('information-outline'),
    'brightness': G('brightness-6'), 'sound': G('volume-high'), 'shut_down': G('power'),
    # features this printer lacks: simple generic icons
    'case_light': G('lamp'), 'rgb_settings': G('palette-outline'),
    'rgb_off': G('lightbulb-off-outline'),
    'rgb_red': BT('lightbulb-outline', 'R'), 'rgb_green': BT('lightbulb-outline', 'G'),
    'rgb_blue': BT('lightbulb-outline', 'B'), 'rgb_white': BT('lightbulb-outline', 'W'),
}

STATUS = {   # 70x70, glyph top-left, value strip
    'status_nozzle': NOZZLE, 'status_bed': BED, 'status_chamber': CHAMBER,
    'status_fan': 'fan', 'status_speed': 'speedometer', 'status_flow': 'water-percent',
}
PRINTING = {  # 106x36 / 87x36, glyph in the left 36 px
    'printing_nozzle': NOZZLE, 'printing_bed': BED, 'printing_chamber': CHAMBER,
    'printing_timer': 'timer-outline', 'printing_zlayer': 'layers-triple-outline',
    'printing_fan': 'fan', 'printing_speed': 'speedometer', 'printing_flow': 'water-percent',
}
GLOBAL = {'global_nozzle': 'printer-3d-nozzle', 'global_bed': BED, 'global_chamber': CHAMBER}
SPECIAL = {'infobox', 'logo', 'logo_portrait'}


# ---- rendering ---------------------------------------------------------------

def hexcol(c):
    return '#%02x%02x%02x' % c


def font(sz, bold=False):
    name = 'DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf'
    for d in ('/usr/share/fonts/truetype/dejavu', '/usr/share/fonts/TTF', '/usr/share/fonts/dejavu'):
        if Path(d, name).exists():
            return ImageFont.truetype(str(Path(d, name)), sz)
    sys.exit(f'font {name} not found (install fonts-dejavu)')


class Glyphs:
    """MDI SVGs (one filled path on a 24 grid, no fill attribute) by name."""

    def __init__(self, mdi_dir):
        self.dir = Path(mdi_dir)

    def render(self, name, px, colour=None):
        p = self.dir / f'{name}.svg'
        if not p.exists():
            sys.exit(f'MDI icon {name!r} not found in {self.dir}')
        colour = colour or (ACCENT if name in ACCENT_GLYPHS else WHITE)
        svg = p.read_text().replace('<svg ', f'<svg fill="{hexcol(colour)}" ', 1)
        png = cairosvg.svg2png(bytestring=svg.encode(), output_width=px, output_height=px)
        return Image.open(io.BytesIO(png)).convert('RGBA')


def draw_layers(im, glyphs, layers):
    d = ImageDraw.Draw(im)
    for layer in layers:
        kind = layer[0]
        if kind == 'glyph':
            _, name, size, cx, cy, *colour = layer
            g = glyphs.render(name, size * SS, *colour)
            im.alpha_composite(g, (round((cx - size / 2) * SS), round((cy - size / 2) * SS)))
        elif kind == 'disc':
            _, r, cx, cy = layer
            d.ellipse(((cx - r) * SS, (cy - r) * SS, (cx + r) * SS, (cy + r) * SS), fill=SCREEN_BG)
        elif kind == 'text':
            _, s, size, cx, cy, bold = layer
            d.text((cx * SS, cy * SS), s, fill=WHITE, font=font(size * SS, bold), anchor='mm')


def canvas(w, h):
    """Supersampled bitmap filled with the screen background."""
    return Image.new('RGBA', (w * SS, h * SS), SCREEN_BG + (255,))


def finish(im, w, h):
    return im.resize((w, h), Image.LANCZOS).convert('RGB')


def menu_icon(glyphs, layers):
    im = canvas(70, 70)
    draw_layers(im, glyphs, layers)
    return finish(im, 70, 70)


def status_icon(glyphs, name):
    im = canvas(70, 70)
    # value pill on rows 45..65, like the stock strip
    ImageDraw.Draw(im).rounded_rectangle((4 * SS, 45 * SS, 66 * SS - 1, 66 * SS - 1), radius=8 * SS, fill=STRIP)
    draw_layers(im, glyphs, [('glyph', name, 30, 20, 23)])
    return finish(im, 70, 70)


def printing_icon(glyphs, name, w):
    im = canvas(w, 36)
    draw_layers(im, glyphs, [('glyph', name, 26, 18, 18)])
    return finish(im, w, 36)


def global_icon(glyphs, name):
    im = canvas(16, 16)
    draw_layers(im, glyphs, [('glyph', name, 16, 8, 8)])
    return finish(im, 16, 16)


def infobox():
    # the firmware paints this white body itself; drawn here too so the bitmap matches
    im = Image.new('RGB', (150, 70), SCREEN_BG)
    ImageDraw.Draw(im).rectangle((2, 45, 147, 65), fill=(255, 255, 255))
    return im


def logo(w, h):
    im = Image.new('RGB', (w * SS, h * SS), SCREEN_BG)
    d = ImageDraw.Draw(im)
    cx, cy = w * SS // 2, h * SS // 2
    title = 34 if w > h else 28
    d.text((cx, cy - 18 * SS), 'Sidewinder X1', fill=WHITE, font=font(title * SS, True), anchor='mm')
    half = (120 if w > h else 90) * SS
    d.rectangle((cx - half, cy + 6 * SS, cx + half, cy + 8 * SS - 1), fill=ACCENT)
    d.text((cx, cy + 26 * SS), 'Marlin 2.1.2.10 · BLTouch', fill=MUTED, font=font(14 * SS), anchor='mm')
    return im.resize((w, h), Image.LANCZOS)


def render(name, glyphs, size):
    w, h = size
    if name in ICONS:
        return menu_icon(glyphs, ICONS[name])
    if name in STATUS:
        return status_icon(glyphs, STATUS[name])
    if name in PRINTING:
        return printing_icon(glyphs, PRINTING[name], w)
    if name in GLOBAL:
        return global_icon(glyphs, GLOBAL[name])
    if name == 'infobox':
        return infobox()
    if name in ('logo', 'logo_portrait'):
        return logo(w, h)
    sys.exit(f'no A-mono design for stock icon {name!r}')


def build_theme(stock_dir, mdi_dir, out_dir):
    """Write out_dir/bmp/*.bmp (one per stock BMP, same size) and out_dir/font/."""
    stock_dir, out_dir = Path(stock_dir), Path(out_dir)
    glyphs = Glyphs(mdi_dir)
    if out_dir.exists():
        shutil.rmtree(out_dir)
    (out_dir / 'bmp').mkdir(parents=True)
    shutil.copytree(stock_dir / 'font', out_dir / 'font')

    stock = sorted((stock_dir / 'bmp').glob('*.bmp'))
    names = {p.stem for p in stock}
    unused = (set(ICONS) | set(STATUS) | set(PRINTING) | set(GLOBAL) | SPECIAL) - names
    if unused:
        sys.exit(f'designs for icons the stock theme does not have: {sorted(unused)}')
    out = {}
    for p in stock:
        with Image.open(p) as s:
            size = s.size
        im = render(p.stem, glyphs, size)
        if im.size != size or im.mode != 'RGB':
            sys.exit(f'{p.stem}: rendered {im.mode} {im.size}, stock is {size}')
        im.save(out_dir / 'bmp' / p.name)
        out[p.stem] = im
    return out


def contact_sheet(icons, path):
    """Every icon at 2x on the screen background, labelled, then both logos."""
    width, cell_w, cell_h, pad = 1660, 160, 172, 10
    small = [(n, im) for n, im in sorted(icons.items()) if not n.startswith('logo')]
    places, x, y = [], pad, pad
    for n, im in small:
        w = max(cell_w, 2 * im.width + 12)
        if x + w > width:
            x, y = pad, y + cell_h
        places.append((x, y, n, im))
        x += w
    logo_y = y + cell_h + 20
    sheet = Image.new('RGB', (width, logo_y + 640 + pad), SCREEN_BG)
    d = ImageDraw.Draw(sheet)
    f = font(11)
    for x, y, n, im in places:
        sheet.paste(im.resize((2 * im.width, 2 * im.height), Image.NEAREST), (x, y))
        d.text((x, y + 2 * im.height + 4), n, fill=MUTED, font=f)
    sheet.paste(icons['logo'].resize((640, 480), Image.NEAREST), (pad, logo_y))
    sheet.paste(icons['logo_portrait'].resize((480, 640), Image.NEAREST), (pad + 660, logo_y))
    d.rectangle((pad - 1, logo_y - 1, pad + 640, logo_y + 480), outline=MUTED)
    d.rectangle((pad + 659, logo_y - 1, pad + 660 + 480, logo_y + 640), outline=MUTED)
    sheet.save(path)


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    stock, mdi, out = (Path(a) for a in sys.argv[1:])
    icons = build_theme(stock, mdi, out)
    contact_sheet(icons, out.parent / 'contact-sheet.png')
    print(f'wrote {len(icons)} BMPs to {out} and {out.parent / "contact-sheet.png"}')


if __name__ == '__main__':
    main()
