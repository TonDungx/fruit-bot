"""Tao templates.json tu anh chup man hinh da gan nhan. Chay 1 lan (can Pillow): python learn.py <thu muc anh>"""
import json
import sys

from PIL import Image

from bot import FRACS, ICONS, LENGTHS, icon_points

# file: (x0, y0, cell_w, cell_h), [(col, top, type)]
BOARDS = {
    "9.webp": ((61, 57, 68.4, 44.5), [
        (5, 1, "grape"), (6, 1, "star"), (7, 2, "mang"), (8, 2, "mang"), (9, 2, "cuke"), (10, 1, "grape"),
        (10, 3, "grape"), (10, 5, "dragon"), (4, 4, "star"), (5, 4, "star"), (4, 6, "star"), (5, 6, "star"),
        (6, 3, "dragon"), (7, 3, "banana"), (6, 7, "kiwi"), (6, 8, "kiwi"), (7, 7, "grape"), (8, 3, "star"),
        (8, 5, "kiwi"), (8, 6, "star"), (9, 6, "mang")]),
    "8.webp": ((79, 47, 68.5, 44.4), [
        (4, 1, "grape"), (5, 1, "star"), (6, 1, "star"), (7, 2, "mang"), (7, 3, "mang"), (8, 2, "mang"),
        (9, 2, "star"), (10, 1, "kiwi"), (10, 2, "cuke"), (4, 4, "star"), (5, 4, "star"), (6, 4, "dragon"),
        (7, 4, "grape"), (8, 3, "banana"), (9, 5, "kiwi"), (3, 6, "star"), (4, 6, "star"), (5, 6, "mang"),
        (6, 7, "kiwi"), (6, 8, "kiwi"), (7, 7, "grape"), (8, 7, "grape"), (9, 6, "star"), (10, 6, "mang"),
        (10, 7, "mang")]),
    "2.png": ((136, 64, 56, 36), [(4, 2, "mango")]),
}


def sample(im, geo, col, row):
    x0, y0, cw, ch = geo
    out = []
    for fy in FRACS:
        for fx in FRACS:
            out.extend(im.getpixel((int(x0 + (col - 1 + fx) * cw), int(y0 + (row - 1 + fy) * ch))))
    return out


templates = {}
for name, (geo, pieces) in BOARDS.items():
    im = Image.open(sys.argv[1] + "/" + name).convert("RGB")
    used = set()
    for col, top, kind in pieces:
        cells = [sample(im, geo, col, top + i) for i in range(LENGTHS[kind])]
        templates.setdefault(kind, []).append(cells)
        used.update((col, top + i) for i in range(LENGTHS[kind]))
    if name != "2.png":
        for col in range(1, 11):
            for row in range(1, 9):
                if (col, row) not in used:
                    templates.setdefault("empty", []).append([sample(im, geo, col, row)])
templates["empty"] = templates["empty"][::4]    # nuoc: lay thua la du, doc nhanh hon
# ban sap thua: vien ban nhap nhay do, them mau o nuoc o hang/cot ngoai (cac o trong cua red*.png)
RED_EMPTY = {1: (1, 2, 3, 4, 5, 6, 7, 8), 2: (1,), 3: (1,), 6: (1,), 7: (1,), 8: (1,), 9: (8,), 10: (8,)}
for i in range(6):
    im = Image.open(sys.argv[1] + "/red%d.png" % i).convert("RGB")
    w, h = im.size
    k = h / 623      # cua so rong: game co gian theo chieu cao
    geo = (w / 2 + (190 - 577.5) * k, h / 2 + (75 - 311.5) * k, 68.7 * k, 44.5 * k)
    for col, rows in RED_EMPTY.items():
        for row in rows:
            one = [sample(im, geo, col, row)]
            if one not in templates["empty"]:
                templates["empty"].append(one)
# cot xem truoc co nen be, can mau rieng (kiwi/mang cut tren nen be de bi doc thanh o trong)
CLIENT, CROP = (190, 75, 68.7, 44.5), (40, 5, 68.7, 44.5)
PREVIEWS = {
    "9.webp": (BOARDS["9.webp"][0], [(3, "banana")]),
    "8.webp": (BOARDS["8.webp"][0], [(2, "star"), (4, "dragon"), (8, "mang")]),
    "live.png": (CLIENT, [(1, "grape"), (3, "mang"), (5, "dragon"), (8, "mang")]),
    "m4.png": (CROP, [(1, "kiwi"), (2, "kiwi"), (4, "banana")]),
    "m6.png": (CROP, [(1, "kiwi"), (2, "star"), (5, "dragon")]),
}
def window(w, h):
    """Luoi ban cho anh chup ca vung client co w x h (cung cong thuc Screen.at)."""
    k = (w / 1155 * h / 623) ** 0.5
    return w / 2 + (190 - 577.5) * k, h / 2 + (75 - 311.5) * k, 68.7 * k, 44.5 * k


PREVIEWS["p_cuke.png"] = (window(*Image.open(sys.argv[1] + "/p_cuke.png").size), [(1, "dragon"), (5, "cuke")])
PREVIEWS["p_mango.png"] = (window(*Image.open(sys.argv[1] + "/p_mango.png").size), [(1, "star"), (3, "star"), (6, "mango")])
PREVIEWS["p_kiwi.png"] = (window(1029, 614), [(1, "mang"), (2, "star"), (4, "grape"), (6, "mang"), (8, "kiwi")])
preview = {}
for name, (geo, pieces) in PREVIEWS.items():
    im = Image.open(sys.argv[1] + "/" + name).convert("RGB")
    used = set()
    for top, kind in pieces:
        preview.setdefault(kind, []).append([sample(im, geo, 11.2, top - 1 + i + 1) for i in range(LENGTHS[kind])])
        used.update(range(top, top + LENGTHS[kind]))
    preview.setdefault("empty", []).extend([sample(im, geo, 11.2, r)] for r in range(1, 9) if r not in used)
preview["empty"] = preview["empty"][::2]
templates["preview"] = preview
# cac nut ngoai man hinh the gioi (de biet khi nao bi vang ra va bam gi de vao lai)
templates["icons"] = {}
for name, source in (("top", "p_world.png"), ("menu", "p_farm.png"), ("chevron", "p_farm.png")):
    im = Image.open(sys.argv[1] + "/" + source).convert("RGB")
    w, h = im.size
    k = (w / 1155 * h / 623) ** 0.5
    templates["icons"][name] = [v for x, y in icon_points(*ICONS[name])
                                for v in im.getpixel((int(w / 2 + (x - 577.5) * k), int(h / 2 + (y - 311.5) * k)))]
# mau chup o cua so rong: ti le theo chieu cao
for name, source in (("top2", "p_world2.png"), ("popup_x", "p_invite.png")):
    im = Image.open(sys.argv[1] + "/" + source).convert("RGB")
    w, h = im.size
    templates["icons"][name] = [v for x, y in icon_points(*ICONS[name])
                                for v in im.getpixel((int(w / 2 + (x - 577.5) * h / 623), int(h / 2 + (y - 311.5) * h / 623)))]
with open("templates.json", "w") as f:
    json.dump(templates, f, separators=(",", ":"))
print({k: len(v) for k, v in templates.items() if k not in ("preview", "icons")}, {k: len(v) for k, v in preview.items()})
