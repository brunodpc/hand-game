"""Gera os assets com tema Balatro para o hand game.

Saídas (em assets/balatro/):
  ui/card_spades.png    -> HUD: Canhão      (Ás de Espadas)
  ui/card_clubs.png     -> HUD: Rápida      (Ás de Paus)
  ui/card_diamonds.png  -> HUD: Gelo        (Ás de Ouros, azul gelo)
  ui/card_joker.png     -> HUD: Olho Laser  (Coringa com olho)
  enemies/chip_small.glb -> Corredor        (ficha "Small Blind")
  enemies/chip_boss.glb  -> Bruto           (ficha "Boss Blind" com espinhos)

As cartas existem só como imagem de interface (botões da barra de torres).
No mapa as torres continuam com o modelo original.

Convenções das fichas (Y para cima, frente = +Z): pé em y = 0, eixo do cilindro
em X. O nó "Rim" (aro + marcas + espinhos) é o que o Enemy gira para dar a
sensação de rolar; as faces ficam paradas.

Uso:  python tools/generate_balatro_assets.py
"""
from pathlib import Path
import math

import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "balatro"
UI = OUT / "ui"
ENEMIES = OUT / "enemies"
for folder in (UI, ENEMIES):
    folder.mkdir(parents=True, exist_ok=True)

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
SCALE = 8  # pixel-art 64x90 -> 512x720

# ----------------------------------------------------------------------------
# Paleta (inspirada no visual do Balatro)
# ----------------------------------------------------------------------------
CREAM = (244, 236, 216)
CREAM_SHADE = (228, 217, 190)
OUTLINE = (38, 30, 36)
SPADE = (44, 52, 92)
CLUB = (32, 112, 102)
DIAMOND = (60, 140, 226)
GOLD = (240, 190, 60)
RED = (220, 60, 80)


# ----------------------------------------------------------------------------
# Naipes desenhados em pixel-art
# ----------------------------------------------------------------------------
def _circle(d, cx, cy, r, col):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)


def draw_spade(d, cx, cy, s, col):
    d.polygon([(cx, cy - s), (cx - s * 0.98, cy + s * 0.2), (cx + s * 0.98, cy + s * 0.2)], fill=col)
    _circle(d, cx - s * 0.46, cy + s * 0.22, s * 0.54, col)
    _circle(d, cx + s * 0.46, cy + s * 0.22, s * 0.54, col)
    d.polygon([(cx, cy + s * 0.1), (cx - s * 0.38, cy + s * 1.05), (cx + s * 0.38, cy + s * 1.05)], fill=col)


def draw_club(d, cx, cy, s, col):
    _circle(d, cx, cy - s * 0.5, s * 0.5, col)
    _circle(d, cx - s * 0.56, cy + s * 0.22, s * 0.5, col)
    _circle(d, cx + s * 0.56, cy + s * 0.22, s * 0.5, col)
    d.polygon([(cx, cy), (cx - s * 0.38, cy + s * 1.05), (cx + s * 0.38, cy + s * 1.05)], fill=col)


def draw_diamond(d, cx, cy, s, col):
    d.polygon([(cx, cy - s * 1.1), (cx + s * 0.82, cy), (cx, cy + s * 1.1), (cx - s * 0.82, cy)], fill=col)


SUITS = {"spades": draw_spade, "clubs": draw_club, "diamonds": draw_diamond}


def lattice(d, box, step, col):
    """Losangos repetidos no fundo, como o padrão das cartas do Balatro."""
    x0, y0, x1, y1 = box
    for gy in range(y0 - step, y1 + step, step):
        for gx in range(x0 - step, x1 + step, step):
            ox = step // 2 if ((gy - y0) // step) % 2 else 0
            cx, cy = gx + ox, gy
            d.polygon([(cx, cy - 2), (cx + 2, cy), (cx, cy + 2), (cx - 2, cy)], fill=col)


def _font(size):
    return ImageFont.truetype(FONT_BOLD, size)


def make_suit_face(suit, rank, accent, tint):
    w, h = 64, 90
    img = Image.new("RGB", (w, h), OUTLINE)
    d = ImageDraw.Draw(img)
    d.rectangle([1, 1, w - 2, h - 2], fill=CREAM)
    d.rectangle([3, 3, w - 4, h - 4], outline=accent)
    lattice(d, (5, 5, w - 5, h - 5), 8, tint)
    # recorte do lattice para dentro da borda interna
    d.rectangle([0, 0, w - 1, 4], fill=OUTLINE)
    d.rectangle([0, h - 5, w - 1, h - 1], fill=OUTLINE)
    d.rectangle([0, 0, 4, h - 1], fill=OUTLINE)
    d.rectangle([w - 5, 0, w - 1, h - 1], fill=OUTLINE)
    d.rectangle([1, 1, w - 2, h - 2], outline=OUTLINE)
    d.rectangle([2, 2, w - 3, h - 3], outline=CREAM)
    d.rectangle([3, 3, w - 4, h - 4], outline=accent)

    fn = SUITS[suit]
    # sombra + naipe grande
    fn(d, 34, 48, 15, CREAM_SHADE)
    fn(d, 32, 45, 15, accent)
    d.rectangle([24, 36, 26, 38], fill=(255, 255, 255))  # brilho

    # índice no canto superior esquerdo, repetido girado 180° no canto oposto
    corner = Image.new("RGBA", (14, 24), (0, 0, 0, 0))
    cd = ImageDraw.Draw(corner)
    cd.fontmode = "1"
    cd.text((7, 1), rank, font=_font(13), fill=accent, anchor="mt")
    fn(cd, 7, 18, 3.6, accent)
    img.paste(corner, (5, 6), corner)
    img.paste(corner.rotate(180), (w - 5 - 14, h - 6 - 24), corner.rotate(180))
    return img.resize((w * SCALE, h * SCALE), Image.NEAREST)


def make_joker_face():
    w, h = 64, 90
    bg, bg2 = (92, 58, 140), (116, 78, 166)
    img = Image.new("RGB", (w, h), OUTLINE)
    d = ImageDraw.Draw(img)
    d.rectangle([1, 1, w - 2, h - 2], fill=bg)
    lattice(d, (3, 3, w - 3, h - 3), 8, bg2)
    d.rectangle([0, 0, w - 1, 2], fill=OUTLINE)
    d.rectangle([0, h - 3, w - 1, h - 1], fill=OUTLINE)
    d.rectangle([0, 0, 2, h - 1], fill=OUTLINE)
    d.rectangle([w - 3, 0, w - 1, h - 1], fill=OUTLINE)
    d.rectangle([2, 2, w - 3, h - 3], outline=CREAM)
    d.rectangle([3, 3, w - 4, h - 4], outline=GOLD)

    # chapéu de bobo: três pontas com guizos
    d.polygon([(32, 28), (14, 10), (22, 28)], fill=RED)
    d.polygon([(32, 28), (32, 6), (40, 28)], fill=GOLD)
    d.polygon([(32, 28), (50, 10), (42, 28)], fill=(60, 170, 210))
    for (bx, by, col) in ((14, 9, GOLD), (32, 5, RED), (50, 9, GOLD)):
        _circle(d, bx, by, 3, col)
        d.point((bx - 1, by - 1), fill=(255, 255, 255))
    d.rectangle([20, 27, 44, 30], fill=GOLD, outline=OUTLINE)

    # olho grande no centro (identidade da torre Olho Laser)
    d.ellipse([18, 37, 46, 61], fill=(250, 250, 244), outline=OUTLINE, width=2)
    _circle(d, 32, 49, 9, (46, 196, 86))
    d.ellipse([23, 40, 41, 58], outline=(24, 120, 52), width=1)
    _circle(d, 32, 49, 5, (10, 20, 12))
    d.rectangle([28, 44, 30, 46], fill=(255, 255, 255))
    # pálpebra
    d.arc([16, 34, 48, 64], 200, 340, fill=OUTLINE, width=2)

    # "JOKER" na vertical, no lado esquerdo
    txt = Image.new("RGBA", (44, 11), (0, 0, 0, 0))
    td = ImageDraw.Draw(txt)
    td.fontmode = "1"
    td.text((22, 5), "JOKER", font=_font(10), fill=CREAM, anchor="mm")
    txt = txt.rotate(90, expand=True)
    img.paste(txt, (4, 36), txt)
    txt2 = txt.rotate(180)
    img.paste(txt2, (w - 4 - txt2.width, 36), txt2)

    # sorriso curto embaixo
    d.arc([18, 62, 46, 82], 20, 160, fill=CREAM, width=2)
    return img.resize((w * SCALE, h * SCALE), Image.NEAREST)


def make_card_back():
    w, h = 64, 90
    base, light = (150, 36, 52), (196, 66, 82)
    img = Image.new("RGB", (w, h), OUTLINE)
    d = ImageDraw.Draw(img)
    d.rectangle([1, 1, w - 2, h - 2], fill=CREAM)
    d.rectangle([4, 4, w - 5, h - 5], fill=base)
    lattice(d, (6, 6, w - 6, h - 6), 8, light)
    d.rectangle([0, 0, w - 1, 5], fill=OUTLINE)
    d.rectangle([0, h - 6, w - 1, h - 1], fill=OUTLINE)
    d.rectangle([0, 0, 5, h - 1], fill=OUTLINE)
    d.rectangle([w - 6, 0, w - 1, h - 1], fill=OUTLINE)
    d.rectangle([1, 1, w - 2, h - 2], outline=OUTLINE)
    d.rectangle([2, 2, w - 3, h - 3], outline=CREAM, width=2)
    d.rectangle([4, 4, w - 5, h - 5], outline=OUTLINE)
    # emblema central
    d.polygon([(32, 26), (48, 45), (32, 64), (16, 45)], fill=CREAM, outline=OUTLINE)
    d.polygon([(32, 31), (43, 45), (32, 59), (21, 45)], fill=base)
    draw_spade(d, 32, 44, 6, CREAM)
    return img.resize((w * SCALE, h * SCALE), Image.NEAREST)


def make_chip_face(base, ring, mood):
    size = 64
    img = Image.new("RGB", (size, size), base)
    d = ImageDraw.Draw(img)
    d.ellipse([1, 1, size - 2, size - 2], fill=OUTLINE)
    d.ellipse([3, 3, size - 4, size - 4], fill=base)
    # marcas brancas do aro
    for i in range(8):
        a = i * math.tau / 8
        cx, cy = 32 + math.cos(a) * 27, 32 + math.sin(a) * 27
        _circle(d, cx, cy, 3.2, CREAM)
    d.ellipse([11, 11, size - 12, size - 12], fill=ring, outline=OUTLINE, width=1)
    # olhos
    for ex in (23, 41):
        d.ellipse([ex - 6, 21, ex + 6, 35], fill=(252, 252, 248), outline=OUTLINE)
        _circle(d, ex + (1 if mood == "angry" else 0), 29, 3, OUTLINE)
        d.point((ex - 2, 26), fill=(255, 255, 255))
    if mood == "happy":
        d.arc([22, 34, 42, 46], 15, 165, fill=OUTLINE, width=2)
        d.rectangle([15, 38, 17, 39], fill=(255, 150, 150))
        d.rectangle([47, 38, 49, 39], fill=(255, 150, 150))
    else:
        # sobrancelhas bravas + boca com dentes
        d.line([(15, 17), (29, 24)], fill=OUTLINE, width=3)
        d.line([(49, 17), (35, 24)], fill=OUTLINE, width=3)
        d.rectangle([20, 41, 44, 51], fill=OUTLINE)
        for tx in range(22, 44, 5):
            d.polygon([(tx, 41), (tx + 3, 41), (tx + 1.5, 46)], fill=CREAM)
    return img.resize((size * SCALE, size * SCALE), Image.NEAREST)


# ----------------------------------------------------------------------------
# Geometria
# ----------------------------------------------------------------------------
def pbr(name, image=None, color=None, metallic=0.0, rough=0.75):
    kw = dict(name=name, metallicFactor=metallic, roughnessFactor=rough, doubleSided=False)
    if image is not None:
        kw["baseColorTexture"] = image
        # leve emissão com a própria arte: o creme não vira cinza na sombra do cenário
        kw["emissiveTexture"] = image
        kw["emissiveFactor"] = [0.55, 0.55, 0.55]
    else:
        kw["baseColorFactor"] = [int(c) for c in color] + [255]
        kw["emissiveFactor"] = [round(c / 255 * 0.4, 3) for c in color]
    return trimesh.visual.material.PBRMaterial(**kw)


def textured(mesh, uv, material):
    mesh.visual = trimesh.visual.TextureVisuals(uv=uv, material=material)
    return mesh


def solid(mesh, material):
    mesh.visual = trimesh.visual.TextureVisuals(material=material)
    return mesh


def fan(center, ring, expected_normal):
    """Triangula uma tampa convexa em leque e garante a normal esperada."""
    verts = np.vstack([center, ring])
    faces = [[0, 1 + i, 1 + (i + 1) % len(ring)] for i in range(len(ring))]
    faces = np.array(faces)
    a, b, c = verts[faces[0]]
    if np.dot(np.cross(b - a, c - a), expected_normal) < 0:
        faces = faces[:, ::-1]
    return verts, faces


def disc(radius, x, sign):
    """Tampa circular da ficha (plano YZ) olhando para +X (sign=1) ou -X."""
    steps = 32
    ring = []
    uvs = []
    for i in range(steps):
        a = math.tau * i / steps
        sy = radius * math.sin(a)
        sz = (-1 if sign > 0 else 1) * radius * math.cos(a)
        ring.append((x, sy, sz))
        uvs.append((0.5 + math.cos(a) * 0.5, 0.5 + math.sin(a) * 0.5))
    ring = np.array(ring)
    verts, faces = fan(np.array([x, 0.0, 0.0]), ring, np.array([sign, 0.0, 0.0]))
    uv = np.vstack([[0.5, 0.5], uvs])
    return trimesh.Trimesh(verts, faces, process=False), uv


def build_chip(name, radius, thick, face_img, base, notch, spikes=0):
    scene = trimesh.Scene()
    lift = trimesh.transformations.translation_matrix([0, radius, 0])
    face_mat = pbr(f"{name}_face", face_img, rough=0.55)

    for sign, node in ((1, "FaceR"), (-1, "FaceL")):
        mesh, uv = disc(radius, sign * thick / 2, sign)
        textured(mesh, uv, face_mat)
        scene.add_geometry(mesh, node_name=node, geom_name=node, transform=lift)

    # nó "Rim": aro + marcas + espinhos giram juntos
    scene.graph.update(frame_to="Rim", frame_from=scene.graph.base_frame, matrix=lift)

    steps = 32
    sv, sf = [], []
    for i in range(steps):
        a0, a1 = math.tau * i / steps, math.tau * (i + 1) / steps
        p = lambda a, x: (x, radius * math.sin(a), radius * math.cos(a))
        k = len(sv)
        sv += [p(a0, -thick / 2), p(a1, -thick / 2), p(a1, thick / 2), p(a0, thick / 2)]
        sf += [[k, k + 1, k + 2], [k, k + 2, k + 3]]
    band = trimesh.Trimesh(np.array(sv), np.array(sf), process=False)
    band.fix_normals()
    solid(band, pbr(f"{name}_rim", color=base, rough=0.6))
    scene.add_geometry(band, node_name="RimBand", geom_name="RimBand", parent_node_name="Rim")

    notches = []
    for i in range(8):
        a = i * math.tau / 8
        box = trimesh.creation.box(extents=(thick * 1.04, radius * 0.42, radius * 0.1))
        T = trimesh.transformations.rotation_matrix(-a, [1, 0, 0])
        box.apply_transform(T)
        box.apply_translation([0, radius * math.sin(a) * 0.995, radius * math.cos(a) * 0.995])
        notches.append(box)
    notch_mesh = trimesh.util.concatenate(notches)
    solid(notch_mesh, pbr(f"{name}_notch", color=notch, rough=0.5))
    scene.add_geometry(notch_mesh, node_name="RimNotches", geom_name="RimNotches", parent_node_name="Rim")

    if spikes:
        cones = []
        for i in range(spikes):
            a = i * math.tau / spikes + math.pi / spikes
            cone = trimesh.creation.cone(radius=radius * 0.16, height=radius * 0.42, sections=8)
            # cone nasce com o ápice em +Z: leva para +Y e depois gira até a direção radial
            cone.apply_transform(trimesh.transformations.rotation_matrix(-math.pi / 2, [1, 0, 0]))
            cone.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2 - a, [1, 0, 0]))
            direction = np.array([0, math.sin(a), math.cos(a)])
            cone.apply_translation(direction * radius * 0.92)
            cones.append(cone)
        spike_mesh = trimesh.util.concatenate(cones)
        solid(spike_mesh, pbr(f"{name}_spike", color=(60, 44, 52), metallic=0.4, rough=0.45))
        scene.add_geometry(spike_mesh, node_name="RimSpikes", geom_name="RimSpikes", parent_node_name="Rim")
    return scene


def export(scene, path):
    scene.export(str(path))
    print("ok", path.relative_to(ROOT))


def main():
    back = make_card_back()
    faces = {
        "spades": make_suit_face("spades", "A", SPADE, (234, 226, 206)),
        "clubs": make_suit_face("clubs", "A", CLUB, (232, 228, 204)),
        "diamonds": make_suit_face("diamonds", "A", DIAMOND, (226, 230, 232)),
        "joker": make_joker_face(),
    }
    for key, img in faces.items():
        out = UI / f"card_{key}.png"
        img.resize((256, 360), Image.NEAREST).save(out)
        print("ok", out.relative_to(ROOT))

    small = make_chip_face((52, 108, 198), (86, 146, 232), "happy")
    boss = make_chip_face((196, 74, 38), (232, 112, 56), "angry")
    export(build_chip("chip_small", 0.28, 0.12, small, (44, 92, 170), CREAM), ENEMIES / "chip_small.glb")
    export(build_chip("chip_boss", 0.44, 0.2, boss, (168, 58, 30), CREAM, spikes=10), ENEMIES / "chip_boss.glb")

    # folha de contato para conferir as artes rapidamente
    sheet = Image.new("RGB", (512 * 5 + 60, 720 + 20), (30, 34, 40))
    x = 10
    for img in list(faces.values()) + [back]:
        sheet.paste(img, (x, 10))
        x += 522
    sheet.save("/tmp/balatro_cards_sheet.png")
    sheet2 = Image.new("RGB", (512 * 2 + 30, 512 + 20), (30, 34, 40))
    sheet2.paste(small, (10, 10))
    sheet2.paste(boss, (532, 10))
    sheet2.save("/tmp/balatro_chips_sheet.png")


if __name__ == "__main__":
    main()
