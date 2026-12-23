"""Ghi lai cac cu bam cua nguoi dung trong cua so game de hoc cach mo lai mini game (can Pillow).

    python record.py        chay, roi tu mo mini game bang tay; tu dung khi doc duoc ban

Chi ghi khi cua so game dang o tren cung. Ket qua: rec/clicks.txt va rec/<n>.png (man hinh ngay truoc cu bam).
"""
import os
import time

from PIL import Image

import bot

OUT = os.path.join(bot.HERE, "rec")


def to_base(screen, x, y):
    """Nguoc cua Screen.at(): toa do client -> toa do chuan 1155x623."""
    k = (screen.w / bot.BASE_W * screen.h / bot.BASE_H) ** 0.5
    return round((x - screen.w / 2) / k + bot.BASE_W / 2), round((y - screen.h / 2) / k + bot.BASE_H / 2)


def main(timeout=600):
    screen, templates = bot.Screen("ToW"), bot.load_templates()
    os.makedirs(OUT, exist_ok=True)
    log = open(os.path.join(OUT, "clicks.txt"), "w")
    end, n, down, frame, grabbed = time.time() + timeout, 0, False, None, 0
    print("Dang ghi. Ban mo mini game di (ESC de dung).", flush=True)
    while time.time() < end and not screen.stop_requested():
        time.sleep(0.02)
        if not screen.active():
            continue
        if screen.resized():
            screen = bot.Screen("ToW")
        pressed = bool(screen.u.GetAsyncKeyState(0x01) & 0x8000)
        if not pressed and time.time() - grabbed > 0.3:
            screen.grab()
            frame, grabbed = (screen.w, screen.h, bytes(screen.buf)), time.time()
            if n and screen.read(templates)[2] < bot.BAD_FIT:
                print("Da thay ban mini game, ket thuc ghi.")
                break
        if pressed and not down and frame:
            point = bot.wintypes.POINT()
            screen.u.GetCursorPos(bot.ctypes.byref(point))
            x, y = point.x - screen.x, point.y - screen.y
            if 0 <= x < screen.w and 0 <= y < screen.h:
                n += 1
                Image.frombuffer("RGB", frame[:2], frame[2], "raw", "BGRX", 0, 1).save(os.path.join(OUT, "%d.png" % n))
                log.write("%d %s\n" % (n, to_base(screen, x, y)))
                log.flush()
                print("bam #%d tai %s" % (n, to_base(screen, x, y)), flush=True)
        down = pressed
    print("Ghi duoc %d cu bam." % n)


if __name__ == "__main__":
    main()
