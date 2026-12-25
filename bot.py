"""Bot tu choi mini game xep trai cay trong cua so "ToW". Chi dung thu vien chuan (Windows).

    python bot.py --dry          chi doc ban va in nuoc goi y, khong dung chuot
    python bot.py                tu choi; giu ESC de dung
    python bot.py --moves 3      choi 3 nuoc roi dung
"""
import argparse
import ctypes
import json
import operator
import os
import time
from ctypes import wintypes

COLS, ROWS = 10, 8
LENGTHS = {"kiwi": 1, "mang": 1, "grape": 2, "star": 2, "dragon": 3, "mango": 3, "cuke": 4, "banana": 4, "empty": 1}
FRACS = [0.25, 0.42, 0.58, 0.75]
# Toa do do tren vung client chuan 1155x623. Co cua so khac: UI game (Unity) co deu theo
# trung binh nhan 2 chieu va neo o giua -> xem Screen.at()
BASE_W, BASE_H = 1155, 623
BX, BY, CW, CH = 190, 75, 68.7, 44.5
PREVIEW_COL = 11.2          # cot xem truoc, tinh theo don vi o
REFRESH_XY = (1011, 210)
REMATCH_XY = (530, 455)
WAND_XY = (1010, 143)
CLOSE_XY = (1103, 25)       # nut X cua mini game
# nut de vao lai mini game khi bi vang ra man hinh the gioi (tam nut, toa do chuan)
ICONS = {"top": (941, 97),          # Fruit Pop tren hang icon
         "menu": (685, 150),        # Fruit Pop trong bang icon da bung (ban do thu gon menu)
         "chevron": (940, 83),      # nut mui ten de bung bang icon
         "popup_x": (793, 198),    # nut X cua bang moi vao doi che ban choi
         "top2": (1014, 105)}      # Fruit Pop khi co them hang icon su kien
DANGER = 7                  # qua lan toi cot thu may (tinh tu phai) thi duoc dung dua phep
BAD_FIT = 60                # sai lech mau trung binh toi da moi kenh
CLEAN_FIT = 44              # tren muc nay thuong la co dong thong bao chay de len ban -> cho no troi qua
GOOD_FIT = 30    # khop te hon muc nay thi thu them ti le kia
FULL = (1 << ROWS) - 1
HERE = os.path.dirname(os.path.abspath(__file__))


# ---------------- luat choi ----------------
# piece = (col 1..10, top 0..7, length, type, bonus_xoa_het)
def mask(p):
    return ((1 << p[2]) - 1) << p[1]


def settle(pieces):
    """Dong nuoc day moi qua sang phai het muc co the."""
    out, occ = [], [0] * (COLS + 2)
    for p in sorted(pieces, key=lambda p: -p[0]):
        c, m = p[0], mask(p)
        while c < COLS and not occ[c + 1] & m:
            c += 1
        occ[c] |= m
        out.append((c,) + p[1:])
    # qua o trai co the mo duong cho qua khac: lap den khi on dinh
    moved = True
    while moved:
        moved = False
        for i, p in enumerate(out):
            c, m = p[0], mask(p)
            if c < COLS and not occ[c + 1] & m:
                occ[c] &= ~m
                occ[c + 1] |= m
                out[i] = (c + 1,) + p[1:]
                moved = True
    return out, occ


def resolve(pieces):
    """Don cot day (combo). Tra ve (pieces, so cot, so dot, xoa_het, so o da xoa)."""
    pieces, occ = settle(pieces)
    cols = waves = cells = 0
    while True:
        full = {c for c in range(1, COLS + 1) if occ[c] == FULL}
        if not full:
            return pieces, cols, waves, False, cells
        cols += len(full)
        waves += 1
        if any(p[4] and p[0] in full for p in pieces):
            return [], cols, waves, True, cells + sum(p[2] for p in pieces)
        cells += ROWS * len(full)
        pieces, occ = settle([p for p in pieces if p[0] not in full])


def moves(pieces):
    occ = [0] * (COLS + 1)
    for p in pieces:
        occ[p[0]] |= mask(p)
    for i, (c, top, ln, kind, bonus) in enumerate(pieces):
        free = occ[c] & ~mask(pieces[i])
        for step in (-1, 1):
            nt = top + step
            while 0 <= nt <= ROWS - ln and not free & (((1 << ln) - 1) << nt):
                new = pieces[:]
                new[i] = (c, nt, ln, kind, bonus)
                yield (pieces[i], nt), new
                nt += step


def push(pieces, preview):
    """Hang cho dich vao ban 1 cot. None = tran ban (thua)."""
    shifted = [(p[0] - 1,) + p[1:] for p in pieces]
    if any(p[0] < 1 for p in shifted):
        return None
    return resolve(shifted + [(COLS,) + p[1:] for p in preview])


def evaluate(pieces):
    if not pieces:
        return 0
    occ = [0] * (COLS + 1)
    for p in pieces:
        occ[p[0]] |= mask(p)
    width = COLS + 1 - min(p[0] for p in pieces)
    holes = sum(ROWS - bin(occ[c]).count("1") for c in range(COLS + 2 - width, COLS + 1))
    value = -4 * width ** 2 - 2 * sum(p[2] for p in pieces) - holes
    return value - (1000 if width >= COLS else 0)


def gain(cols, waves, wipe, cells):
    return 40 * cols + 30 * max(0, waves - 1) + (300 + 5 * cells if wipe else 0)


def best_move(pieces, preview, depth=4, beam=80):
    return search(pieces, preview, depth, beam)[1]


def search(pieces, preview, depth, beam):
    """Beam search: nuoc 1 biet hang cho, cac nuoc sau coi nhu khong co qua moi.
    Tra ve (diem, nuoc dau tien)."""
    frontier = [(0, pieces, None)]
    best = None
    for d in range(depth):
        nxt, seen = [], set()
        for score, state, first in frontier:
            for mv, moved in moves(state):
                after, cols, waves, wipe, cells = resolve(moved)
                s = score + gain(cols, waves, wipe, cells)
                if d == 0:
                    pushed = push(after, preview)
                    if pushed is None:
                        continue
                    after, c2, w2, wipe2, cells2 = pushed
                    s += gain(c2, w2, wipe2, cells2)
                key = (tuple(sorted(after)), first or mv)
                if key not in seen:
                    seen.add(key)
                    nxt.append((s, after, first or mv))
        if not nxt:
            break
        nxt.sort(key=lambda n: n[0] + evaluate(n[1]), reverse=True)
        frontier = nxt[:beam]
        best = frontier[0]
    return (best[0] + evaluate(best[1]), best[2]) if best else (-10 ** 9, None)


def split(pieces, i):
    """Dua phep: qua thu i vo thanh cac kiwi 1 o (chua xac nhan voi qua co bonus nen bo qua)."""
    col, top, ln = pieces[i][:3]
    return pieces[:i] + pieces[i + 1:] + [(col, r, 1, "kiwi", False) for r in range(top, top + ln)]


def width_of(pieces):
    return COLS + 1 - min((p[0] for p in pieces), default=COLS + 1)


def wand_move(pieces, preview):
    """Qua nen vo bang dua phep. Dung khi vo ra loi lon (xoa ca ban), khi qua day ma vo thi do hon,
    va luon dung khi sap tran (rong >= 9) hoac het nuoc an toan. None = khong can."""
    base, mv = search(pieces, preview, 2, 30)
    width = width_of(pieces)
    best = None
    for i, p in enumerate(pieces):
        if p[2] > 1 and not p[4]:
            after, cols, waves, wipe, cells = resolve(split(pieces, i))
            bonus = gain(cols, waves, wipe, cells)
            value = (search(after, preview, 2, 30)[0] + bonus, evaluate(after) + bonus)    # y sau: hoa khi deu chet
            if best is None or value > best[0]:
                best = (value, i)
    if best is None:
        return None
    better = best[0][0] - base
    if better >= 250 or (width >= DANGER and better > 0) or width >= 9 or mv is None:
        return best[1]
    return None


# ---------------- doc man hinh ----------------
def load_templates():
    with open(os.path.join(HERE, "templates.json")) as f:
        board = json.load(f)
    return {"preview": board.pop("preview"), "icons": board.pop("icons"), "board": board}


def dist(a, b):
    return sum(map(abs, map(operator.sub, a, b))) / len(a)


def is_flat(sample):
    """Nen be cua cot xem truoc phang tron (bien do mau ~3), co qua thi > 60."""
    return sum(max(sample[c::3]) - min(sample[c::3]) for c in range(3)) / 3 < 25


def read_column(cells, templates, preview=False):
    """Chia 8 o cua 1 cot thanh cac qua/o trong bang quy hoach dong."""
    best = [(0.0, [])] + [None] * len(cells)
    memo = {}

    def d(i, sample):
        key = (i, id(sample))
        if key not in memo:
            memo[key] = dist(cells[i], sample)
        return memo[key]

    for i in range(len(cells)):
        if best[i] is None:
            continue
        for kind, samples in templates.items():
            ln = LENGTHS[kind]
            if i + ln > len(cells):
                continue
            if preview and kind == "empty" and not is_flat(cells[i]):
                continue
            cost = min(sum(d(i + k, t[k]) for k in range(ln)) for t in samples)
            total = best[i][0] + cost
            if best[i + ln] is None or total < best[i + ln][0]:
                best[i + ln] = (total, best[i][1] + [(i, ln, kind, cost / ln)])
    return best[len(cells)][1]


class Screen:
    def __init__(self, title):
        self.u, self.g = ctypes.windll.user32, ctypes.windll.gdi32
        # per-monitor: man hinh phu khac % scale thi toa do van dung
        self.u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
        for f in (self.u.GetDC, self.g.CreateCompatibleDC, self.g.CreateDIBSection, self.g.SelectObject,
                  self.u.FindWindowW, self.u.GetForegroundWindow):
            f.restype = ctypes.c_void_p
        self.hwnd = self.u.FindWindowW(None, title)
        if not self.hwnd:
            raise SystemExit("Khong thay cua so " + title)
        h = ctypes.c_void_p(self.hwnd)
        self.u.ShowWindow(h, 9)
        self.u.SetForegroundWindow(h)
        time.sleep(0.3)
        rect, origin = wintypes.RECT(), wintypes.POINT()
        self.u.GetClientRect(h, ctypes.byref(rect))
        self.u.ClientToScreen(h, ctypes.byref(origin))
        self.x, self.y, self.w, self.h = origin.x, origin.y, rect.right, rect.bottom
        self.k = self.h / BASE_H    # game co gian theo chieu cao; read() thu cach kia neu khong khop
        self.cache = {}
        self.screen = ctypes.c_void_p(self.u.GetDC(None))
        self.dc = ctypes.c_void_p(self.g.CreateCompatibleDC(self.screen))
        header = (ctypes.c_int32 * 11)(40, self.w, -self.h, 1 | 32 << 16, 0, 0, 0, 0, 0, 0, 0)
        bits = ctypes.c_void_p()
        bmp = self.g.CreateDIBSection(self.dc, header, 0, ctypes.byref(bits), None, 0)
        self.g.SelectObject(self.dc, ctypes.c_void_p(bmp))
        self.buf = (ctypes.c_ubyte * (self.w * self.h * 4)).from_address(bits.value)

    k = None    # ti le giao dien; None = trung binh nhan cua rong va cao

    def resized(self):
        rect = wintypes.RECT()
        self.u.GetClientRect(ctypes.c_void_p(self.hwnd), ctypes.byref(rect))
        return (rect.right, rect.bottom) != (self.w, self.h)

    def active(self):
        return self.u.GetForegroundWindow() == self.hwnd

    def grab(self):
        self.g.BitBlt(self.dc, 0, 0, self.w, self.h, self.screen, self.x, self.y, 0x00CC0020)

    def pixel(self, x, y):
        i = (y * self.w + x) * 4
        return self.buf[i + 2], self.buf[i + 1], self.buf[i]

    def point(self, col, row):
        """Toa do client cua diem (col, row) tinh theo o, col bat dau tu 1."""
        return self.at(BX + (col - 1) * CW, BY + row * CH)

    def at(self, x, y):
        k = self.k or (self.w / BASE_W * self.h / BASE_H) ** 0.5
        return int(self.w / 2 + (x - BASE_W / 2) * k), int(self.h / 2 + (y - BASE_H / 2) * k)

    def cell(self, col, row):
        out = []
        for fy in FRACS:
            for fx in FRACS:
                out.extend(self.pixel(*self.point(col + fx, row + fy)))
        return out

    def has_wipe_icon(self, col, top):
        """Huy hieu tron mau cam o goc tren phai qua."""
        hits = 0
        for fy in (0.16, 0.24, 0.32, 0.40):
            for fx in (0.72, 0.78, 0.84, 0.90):
                r, g, b = self.pixel(*self.point(col + fx, top + fy))
                hits += r > 205 and 90 < g < 185 and b < 90
        return hits >= 3

    def read(self, templates):
        """Tra ve (pieces, preview, do khop te nhat)."""
        state = self.read_once(templates)
        if state[2] < GOOD_FIT:
            return state
        # cua so rong thi game co gian theo chieu cao, khong theo trung binh nhan: lay cach khop hon
        old = self.k
        self.k = None if old else self.h / BASE_H
        other = self.read_once(templates)
        if other[2] < state[2]:
            return other
        self.k = old
        return state

    def read_once(self, templates):
        self.grab()
        pieces, preview, worst = [], [], 0.0
        for col in list(range(1, COLS + 1)) + [PREVIEW_COL]:
            cells = tuple(tuple(self.cell(col, r)) for r in range(ROWS))
            if cells not in self.cache:     # cot khong doi thi khoi nhan dang lai
                known = templates["board"]
                if col == PREVIEW_COL:      # nen be: uu tien mau rieng, thieu loai nao thi muon mau ban
                    known = dict(known, **templates["preview"])
                self.cache[cells] = read_column(cells, known, col == PREVIEW_COL)
            found = self.cache[cells]
            for top, ln, kind, fit in found:
                worst = max(worst, fit)
                if kind == "empty":
                    continue
                if col == PREVIEW_COL:
                    preview.append((0, top, ln, kind, False))
                else:
                    bonus = kind not in ("mango", "banana") and self.has_wipe_icon(col, top)
                    pieces.append((col, top, ln, kind, bonus))
        return sorted(pieces), preview, worst

    # ---------------- chuot ----------------
    def mouse(self, x, y):
        self.u.SetCursorPos(self.x + x, self.y + y)
        self.u.mouse_event(0x0001, 0, 0, 0, 0)

    def drag(self, x, y0, y1):
        self.mouse(x, y0)
        time.sleep(0.03)
        self.u.mouse_event(0x0002, 0, 0, 0, 0)
        time.sleep(0.05)
        for i in range(1, 11):
            self.mouse(x, y0 + (y1 - y0) * i // 10)
            time.sleep(0.01)
        time.sleep(0.05)
        self.u.mouse_event(0x0004, 0, 0, 0, 0)
        # tha chuot ra ngoai ban de con tro khong che o
        time.sleep(0.02)
        self.mouse(int(0.02 * self.w), int(0.6 * self.h))

    def click(self, x, y):
        self.mouse(*self.at(x, y))
        time.sleep(0.03)
        self.u.mouse_event(0x0002, 0, 0, 0, 0)
        time.sleep(0.03)
        self.u.mouse_event(0x0004, 0, 0, 0, 0)

    def click_cell(self, col, top):
        x, y = self.point(col + 0.5, top + 0.5)
        self.mouse(x, y)
        time.sleep(0.03)
        self.u.mouse_event(0x0002, 0, 0, 0, 0)
        time.sleep(0.05)
        self.u.mouse_event(0x0004, 0, 0, 0, 0)
        time.sleep(0.05)
        self.mouse(int(0.02 * self.w), int(0.6 * self.h))

    def stop_requested(self):
        return bool(self.u.GetAsyncKeyState(0x1B) & 0x8000)


def wait_stable(screen, templates, timeout=8.0):
    """Cho het hieu ung: 3 lan doc lien tiep giong nhau."""
    end, last, same = time.time() + timeout, None, 0
    while time.time() < end:
        state = screen.read(templates)
        same = same + 1 if last and state[:2] == last[:2] else 0
        last = state
        if same >= 2 and state[2] < CLEAN_FIT:
            return state
        time.sleep(0.1)
    return last if same >= 2 and last[2] < BAD_FIT else None    # het gio: chap nhan ban hoi nhoe


SCORE_BOX = (285, 514, 470, 550)    # vung so "Current Score", toa do chuan


def glyphs(on, w, h):
    """Tach anh nhi phan thanh tung chu so, moi so thu ve luoi 6x9 (chuoi 0/1)."""
    out, x = [], 0
    while x < w:
        x0 = x
        while x < w and any(on(x, y) for y in range(h)):
            x += 1
        if x - x0 > 3:
            rows = [y for y in range(h) if any(on(i, y) for i in range(x0, x))]
            y0, gh, gw = rows[0], rows[-1] - rows[0] + 1, x - x0
            if gh > 15:     # bo dom sang nho
                out.append("".join("1" if on(x0 + (2 * i + 1) * gw // 12, y0 + (2 * j + 1) * gh // 18) else "0"
                                   for j in range(9) for i in range(6)))
        x += 1
    return out


def score_mask(screen):
    x0, y0, x1, y1 = SCORE_BOX

    def on(x, y):
        r, g, _ = screen.pixel(*screen.at(x0 + x, y0 + y))
        return r > 200 and g > 160
    return on, x1 - x0, y1 - y0


def read_score(screen, digits):
    """Diem hien tai tren man hinh, None neu khong doc chac."""
    screen.grab()
    text = ""
    for glyph in glyphs(*score_mask(screen)):
        dist_, digit = min((sum(a != b for a, b in zip(glyph, t)), d) for d, t in digits)
        if dist_ > 8:
            return None
        text += digit
    return int(text) if text else None


def icon_points(cx, cy):
    return [(cx - 16.5 + 6.6 * i, cy - 15 + 6 * j) for i in range(6) for j in range(6)]


def recover(screen, templates, timeout=90):
    """Bi vang khoi ban choi: Rematch khi het van; ra man hinh the gioi thi bam Fruit Pop (bung menu neu can)."""
    end = time.time() + timeout
    while time.time() < end and screen.active() and not screen.stop_requested():
        screen.grab()
        r, _, b = screen.pixel(*screen.at(*REMATCH_XY))
        for k in (None, screen.h / BASE_H):     # hai cach tinh ti le, xem read()
            screen.k = k
            seen = {name: dist(tuple(v for p in icon_points(*xy) for v in screen.pixel(*screen.at(*p))),
                               templates["icons"][name]) for name, xy in ICONS.items()}
            name = next((n for n in ("popup_x", "top", "top2", "menu") if seen[n] < 30), None)
            if name or seen["chevron"] < 35:
                break
        if name:
            print("Dong bang moi vao doi" if name == "popup_x" else "Ngoai mini game -> mo Fruit Pop (%s)" % name)
            screen.click(*ICONS[name])
        elif seen["chevron"] < 35:
            print("Menu dang thu gon -> bung ra")
            screen.click(*ICONS["chevron"])
            time.sleep(1.5)
            continue
        elif b > 180 and r < 170:
            print("Het van -> Rematch")
            screen.click(*REMATCH_XY)
        else:
            time.sleep(2)           # dang Loading / popup
            if screen.read(templates)[2] < BAD_FIT:
                return True
            continue
        time.sleep(4)
        return True
    return False


def describe(mv):
    (col, top, _, kind, bonus), nt = mv
    return "cot %d: %s%s hang %d -> %d" % (col, kind, " (xoa het)" if bonus else "", top + 1, nt + 1)


def show(pieces, preview):
    grid = [["."] * 12 for _ in range(ROWS)]
    for c, top, ln, kind, bonus in pieces + [(12,) + p[1:] for p in preview]:
        for r in range(top, top + ln):
            grid[r][c - 1] = kind[:5] + ("*" if bonus else "")
    for row in grid:
        print(" ".join("%-6s" % x for x in row[:10]), "|", row[11])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true", help="khong dung chuot")
    ap.add_argument("--moves", type=int, default=10000)
    ap.add_argument("--title", default="ToW")
    ap.add_argument("--debug", action="store_true", help="in ban khi lech mo phong")
    ap.add_argument("--target", type=int, help="dat diem nay thi dung, vd 60000")
    ap.add_argument("--until", help="gio dung, vd 13:30")
    args = ap.parse_args()
    templates, screen = load_templates(), Screen(args.title)
    with open(os.path.join(HERE, "digits.json")) as f:
        digits = json.load(f)
    after, fails, wand_ok = None, 0, True
    for n in range(1, args.moves + 1):
        if args.until and time.strftime("%H:%M") >= args.until.zfill(5):
            print("Dung: den gio " + args.until)
            break
        t0 = time.time()
        if n % 20 == 0:
            wand_ok = True          # qua thuong cho them luot dua phep, thu lai
        if screen.resized() and screen.active():    # nguoi dung doi co cua so giua chung
            screen, after = Screen(args.title), None
        state = after or wait_stable(screen, templates)   # dung lai ban vua doc sau nuoc truoc
        after = None
        if state is None:
            # co --until: tu mo lai mini game / van moi roi choi tiep den gio
            if args.until and recover(screen, templates):
                fails, wand_ok = 0, True
                continue
            print("Dung: khong doc duoc ban (popup / het van / qua la).")
            break
        if args.target and (read_score(screen, digits) or 0) >= args.target:
            time.sleep(1)       # doc lai lan nua cho chac, khong dung vi doc nham
            score = read_score(screen, digits)
            if score and score >= args.target:
                print("Dung: dat %d diem" % score)
                break
        pieces, preview, worst = state
        i = wand_move(pieces, preview) if wand_ok and not args.dry else None
        if i is not None and screen.active() and not screen.stop_requested():
            col, top, _, kind, _ = pieces[i]
            expected = resolve(split(pieces, i))[0]
            screen.click(*WAND_XY)
            time.sleep(0.4)
            screen.click_cell(col, top)
            time.sleep(0.5)
            after = wait_stable(screen, templates)
            wand_ok = bool(after) and after[0] != pieces    # het luot / khong an thi thoi dung
            print("dua phep: cot %d %s hang %d -> %s" % (col, kind, top + 1, "ok" if wand_ok else "khong an"))
            if wand_ok and sorted(p[:4] for p in expected) != [p[:4] for p in after[0]]:
                print("  (dua phep khac mo phong)")
                if args.debug:
                    show(pieces, preview)
                    show(after[0], after[1])
            if not wand_ok:
                after = None
            continue
        t1 = time.time()
        mv = best_move(pieces, preview)
        t2 = time.time()
        if args.dry:
            show(pieces, preview)
        print("#%d doc %.2fs, tinh %.2fs, khop %.0f | %s" % (n, t1 - t0, t2 - t1, worst,
                                                         describe(mv) if mv else "het nuoc an toan"))
        if args.dry:
            break
        if screen.stop_requested() or not screen.active():
            print("Dung: ESC hoac game mat focus.")
            break
        if mv is None:              # het dua phep: xao lai ban; qua thuong co the cong them luot nen khong dem
            screen.click(*REFRESH_XY)
            time.sleep(1.5)
            after = wait_stable(screen, templates)
            if after and after[0] != pieces:
                print("refresh: xao lai ban")
                continue
            after = None
            # co --until: keo 1 nuoc bat ky cho tran ban, ra man Rematch roi choi van moi
            last = wait_stable(screen, templates) if args.until else None
            if last and best_move(last[0], last[1]) is None:
                key = next((k for k, _ in moves(last[0])), None)
                if key and screen.active() and not screen.stop_requested():
                    (col, top, _, _, _), nt = key
                    x, y0 = screen.point(col + 0.5, top + 0.5)
                    screen.drag(x, y0, screen.point(col + 0.5, nt + 0.5)[1])
                    print("het duong: ket thuc van, choi van moi")
                    time.sleep(5)
                    if recover(screen, templates):
                        wand_ok = True
                        continue
            elif last:
                continue
            print("Dung: het nuoc an toan, het dua phep va refresh.")
            break
        (col, top, ln, _, _), nt = mv
        x, y0 = screen.point(col + 0.5, top + 0.5)      # nam giua o dau cua qua
        _, y1 = screen.point(col + 0.5, nt + 0.5)
        moved = next(m for k, m in moves(pieces) if k == mv)
        expected = push(resolve(moved)[0], preview)
        again = screen.read(templates)      # doc lai ngay truoc khi keo (~0.1s)
        if again[:2] != (pieces, preview):
            print("  (ban doi trong luc tinh, tinh lai)")
            continue
        frame = bytes(screen.buf)
        screen.drag(x, y0, y1)
        time.sleep(0.25)
        after = wait_stable(screen, templates)
        if after and after[0] == pieces:
            fails += 1          # game con dang chay hieu ung thi bo qua thao tac: cho roi keo lai
            if fails >= 3:
                print("Keo 3 lan khong an (ban khong doi), dung lai.")
                break
            after = None
            time.sleep(1)
            continue
        fails = 0
        bad = False
        if after and expected and sorted(p[:4] for p in expected[0]) != [p[:4] for p in after[0]]:
            print("  (ban thuc te khac mo phong)")
            bad = True
            if args.debug:
                with open(os.path.join(HERE, "miss_%d.raw" % n), "wb") as f:    # anh truoc khi keo
                    f.write(b"%d %d\n" % (screen.w, screen.h) + frame)
                for name, b, pv in (("truoc", pieces, preview), ("mo phong", expected[0], []), ("thuc te", after[0], after[1])):
                    print("  --", name)
                    show(b, pv)
        if bad:
            after = None                    # doc lai tu dau, khong dung lai ban vua doc


if __name__ == "__main__":
    main()
