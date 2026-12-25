"""Làng Quê - bản 0.1. Chạy: pip install kivy && python main.py"""
import json
import math
import os
import random

from kivy.config import Config
Config.set("input", "mouse", "mouse,disable_multitouch")
Config.set("graphics", "width", "1280")
Config.set("graphics", "height", "720")

from kivy.app import App
from kivy.core.audio import SoundLoader
from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.core.text import Label as CoreLabel
from kivy.core.window import Window
from kivy.graphics.texture import Texture
from kivy.graphics import (ClearBuffers, ClearColor, Fbo, Color, Ellipse, Line, PopMatrix, PushMatrix,
                           Rectangle, Mesh, RoundedRectangle, Scale, Translate, Triangle)
from kivy.uix.widget import Widget

W, H = 1280, 720          # khung hình ảo, tự co giãn theo màn hình
PHONG = (-120, 1760)      # giới hạn trong nhà
CHU_KY = 4800             # cảnh ao và chợ lặp lại sau mỗi đoạn này
AO = (500, 1200)          # vị trí ao trong một đoạn
CHO = 1800                # vị trí chợ trong một đoạn
NPC = CHO + 160           # Cô Ba đứng cạnh sạp
HOI_THOAI = {"ban1": (390, 350, 500, 55), "banhet": (390, 280, 500, 55), "dong": (390, 210, 500, 55)}
TOC_DO = 280

# tên, độ hiếm, tỉ lệ, giá mỗi kg, kg min, kg max, độ khó, màu
RIENG = ("Lươn", "Cá nóc", "Rùa", "Cá đuối", "Cá sấu hỏa tiễn", "Cá sấu")
CA = [
    ("Cá rô đồng", "Thường", 30, 60000, 0.1, 0.5, 1.0, (.8, .8, .8)),
    ("Cá diếc", "Thường", 24, 50000, 0.2, 0.8, 1.2, (.8, .8, .8)),
    ("Cá trê", "Khá", 11, 70000, 0.3, 2.0, 1.7, (.4, .9, .4)),
    ("Lươn", "Khá", 8, 130000, 0.2, 1.5, 1.8, (.4, .9, .4)),
    ("Cá nóc", "Khá", 6, 90000, 0.3, 2.5, 1.9, (.4, .9, .4)),
    ("Cá lóc", "Hiếm", 7, 120000, 0.5, 3.5, 2.3, (.4, .7, 1)),
    ("Cá tai tượng", "Hiếm", 5, 110000, 1.0, 6.0, 2.4, (.4, .7, 1)),
    ("Cá lăng", "Sử thi", 3.5, 180000, 1.0, 8.0, 3.0, (.8, .5, 1)),
    ("Rùa", "Sử thi", 2.5, 150000, 2.0, 30.0, 3.0, (.8, .5, 1)),
    ("Cá đuối", "Sử thi", 2, 100000, 8.0, 80.0, 3.4, (.8, .5, 1)),
    ("Cá chép vàng", "Huyền thoại", 1, 500000, 2.0, 6.0, 3.8, (1, .8, .2)),
    ("Cá sấu hỏa tiễn", "Huyền thoại", .8, 200000, 10.0, 90.0, 4.0, (1, .8, .2)),
    ("Cá hải tượng", "Huyền thoại", .6, 160000, 30.0, 150.0, 4.1, (1, .8, .2)),
    ("Cá sấu", "Thần thoại", .3, 250000, 40.0, 250.0, 4.4, (1, .3, .25))
]


def tien(n):
    return f"{n:,}".replace(",", ".") + " VNĐ"


BAT_NHA_CHOI = True       # đổi thành False để tắt các trò cá cược
NHA = 1600                # cửa nhà chơi trong mỗi đoạn làng
BAN = {350: "Bầu Cua", 750: "Tài Xỉu", 1150: "Baccarat", 1550: "Bài Cào"}
CUOC = (1000, 5000, 10000, 50000)
LINH_VAT = ("Bầu", "Cua", "Tôm", "Cá", "Gà", "Nai")
MAU_LV = ((.3, .6, .2), (.85, .3, .1), (.95, .45, .35), (.15, .45, .75), (.75, .55, .05), (.55, .32, .15))


def bo_bai(n):
    return random.sample([(r, s) for r in range(1, 14) for s in range(4)], n)


def diem(bai):
    return sum(min(r, 10) for r, s in bai) % 10


def chia_baccarat():
    c = bo_bai(6)
    con, cai, rut = c[:2], c[2:4], c[4:]
    if diem(con) < 8 and diem(cai) < 8:
        la3 = None
        if diem(con) <= 5:
            con.append(rut.pop())
            la3 = min(con[2][0], 10) % 10
        d = diem(cai)
        if la3 is None:
            can = d <= 5
        else:
            can = (d <= 2 or (d == 3 and la3 != 8) or (d == 4 and 2 <= la3 <= 7)
                   or (d == 5 and 4 <= la3 <= 7) or (d == 6 and la3 in (6, 7)))
        if can:
            cai.append(rut.pop())
    return con, cai


def suc_bai_cao(bai):
    return 10 if all(r > 10 for r, s in bai) else diem(bai)     # 10 = ba tiên


class NhaChoi:
    """Phần ngôi nhà và 4 trò chơi."""
    trong, x_ngoai, tien_cho, lac_t, tro, kq = False, 0, 0, 0, "", None
    sau, thang, trung = 9, False, frozenset()
    T, nan, keo_bai, lich = 0, (0, 0, 0), None, {}

    def gan_nha(self):
        return BAT_NHA_CHOI and not self.trong and abs(self.x_nv % CHU_KY - NHA) < 80

    def ban_gan(self):
        return next((ten for x, ten in BAN.items() if abs(self.x_nv - x) < 130), None)

    def vao_nha(self):
        self.x_ngoai, self.x_nv, self.trong, self.hold = self.x_nv, 60.0, True, None
        self.say("Chọn một bàn để chơi. Ra ngoài ở cửa bên trái.")

    def tuong_tac_nha(self):
        ten = self.ban_gan()
        if ten:
            self.state, self.tro, self.kq, self.chon = "ban", ten, None, set()
            self.thang, self.trung = False, set()
            self.cuoc, self.msg_t = CUOC[0], 0
        elif self.x_nv < 100:
            self.x_nv, self.trong = self.x_ngoai, False
            self.save()
        else:
            self.say("Hãy đến gần một bàn hoặc cửa ra")

    def bam_ban(self, viec, gt):
        if viec == "dong":
            if self.lac_t <= 0:
                self.state = "di"
            return
        if viec == "lat":
            self.nan = [1, 1, 1]
        if self.lac_t > 0:
            return
        if viec == "cuoc":
            self.cuoc = gt
        elif viec == "chon":
            if self.tro == "Bầu Cua":
                self.chon ^= {gt}                     # được đặt nhiều cửa
            else:
                self.chon = {gt}
            self.kq, self.trung, self.thang = None, set(), False
        elif viec == "choi":
            self.choi()

    def choi(self):
        self.thang, self.trung = False, set()
        if self.tro != "Bài Cào" and not self.chon:
            self.kq = ("Hãy chọn cửa đặt trước",)
            return
        tong_cuoc = self.cuoc * (len(self.chon) if self.tro == "Bầu Cua" else 1)
        if self.money < tong_cuoc:
            self.kq = ("Không đủ tiền. Đi câu cá kiếm thêm nhé!",)
            return
        cua = next(iter(self.chon), None)
        nhan, xx, hang = 0, [], []
        if self.tro == "Bầu Cua":
            xx = [random.randrange(6) for _ in range(3)]
            nhan = sum(self.cuoc * (1 + xx.count(i)) for i in self.chon if i in xx)
            chu = "Ra: " + ", ".join(LINH_VAT[i] for i in xx)
            self.trung = set(xx)
        elif self.tro == "Tài Xỉu":
            xx = [random.randint(1, 6) for _ in range(3)]
            t = sum(xx)
            ra = "Bão" if len(set(xx)) == 1 else "Tài" if t >= 11 else "Xỉu"
            nhan = self.cuoc * 2 if cua == ra else 0
            chu = f"Tổng {t} - {ra}"
            self.trung = {ra}
        elif self.tro == "Baccarat":
            con, cai = chia_baccarat()
            a, b = diem(con), diem(cai)
            ra = "Con" if a > b else "Cái" if b > a else "Hòa"
            if cua == ra:
                nhan = int(self.cuoc * {"Con": 2, "Cái": 1.95, "Hòa": 9}[ra])
            elif ra == "Hòa":
                nhan = self.cuoc
            hang = [(f"Con: {a}", con), (f"Cái: {b}", cai)]
            chu = f"Kết quả: {ra}"
            self.trung = {ra}
        else:
            c = bo_bai(6)
            ta, ho = c[:3], c[3:]
            a, b = suc_bai_cao(ta), suc_bai_cao(ho)
            nhan = self.cuoc * 2 if a > b else self.cuoc if a == b else 0
            ten = lambda v: "Ba tiên" if v == 10 else f"{v} nút"
            hang = [(f"Bạn: {ten(a)}", ta), (f"Nhà cái: {ten(b)}", ho)]
            chu = "Bạn thắng" if a > b else "Hòa" if a == b else "Nhà cái thắng"
        lai = nhan - tong_cuoc
        chu += f"  |  {'+' if lai >= 0 else '-'}{tien(abs(lai))}"
        self.money -= tong_cuoc
        self.thang = nhan > tong_cuoc
        self.T = 5.6 if xx else self.lap_lich(hang)
        self.tien_cho, self.lac_t = nhan, self.T       # trả thưởng khi mở bát
        self.kq = (chu, xx, hang)
        self.save()

    def cap_nhat_ban(self, dt):
        self.sau += dt
        if self.lac_t > 0:
            self.lac_t -= dt
            if self.tro == "Bài Cào" and min(self.nan) < 1:
                self.lac_t = max(self.lac_t, self.T - 3.0)    # chờ nặn xong
            if self.lac_t <= 0:
                self.money += self.tien_cho
                self.tien_cho, self.sau = 0, 0
                self.chon = set()
                self.save()

    def nut(self, x, y, w, h, chu, viec, gt=None, sang=False, mau=(.62, .4, .2)):
        self.box((1, .82, .3) if sang else (.3, .18, .08), x - 3, y - 3, w + 6, h + 6, 12)
        self.box(mau, x, y, w, h, 10)
        self.text(chu, x + w / 2, y + h / 2, 22)
        if sang:
            nhip = .5 + .5 * math.sin(self.clock * 7)
            Color(0, 1, 1, .35 + .3 * nhip)
            Line(rounded_rectangle=(x - 7, y - 7, w + 14, h + 14, 16), width=5 + nhip * 3)
            Color(1, 1, 1)
            Line(rounded_rectangle=(x - 5, y - 5, w + 10, h + 10, 14), width=2.5)
            self.oval((1, 1, 1), x + w - 18, y + h - 18, 32, 32)
            self.oval((.05, .7, .2), x + w - 15, y + h - 15, 26, 26)
            self.line((1, 1, 1), [x + w - 9, y + h - 2, x + w - 4, y + h - 8, x + w + 6, y + h + 5], 2.5)
        self.ui_ban.append((x, y, w, h, viec, gt))

    def icon(self, i, x, y, k):
        """Hình bầu, cua, tôm, cá, gà, nai; k là tỉ lệ."""
        def o(c, dx, dy, w, h):
            self.oval(c, x + (dx - w / 2) * k, y + (dy - h / 2) * k, w * k, h * k)

        def l(c, pts, w=2):
            self.line(c, [(x if n % 2 == 0 else y) + v * k for n, v in enumerate(pts)], w * k)

        do, nau = (.86, .2, .1), (.62, .38, .18)
        if i == 0:
            o((.3, .65, .2), 0, -10, 38, 36); o((.38, .74, .24), 0, 13, 24, 24); l(nau, [0, 24, 5, 33])
        elif i == 1:
            for s in (-1, 1):
                for d in (-14, -5, 4):
                    l(do, [s * 14, d, s * 29, d - 7])
                l(do, [s * 14, 6, s * 24, 17], 3); o(do, s * 24, 22, 15, 17); o((0, 0, 0), s * 6, 12, 5, 6)
            o(do, 0, -3, 38, 28)
        elif i == 2:
            tom = (.96, .46, .32)
            for dx, dy, r in ((16, 10, 22), (4, 14, 21), (-9, 9, 19), (-15, -3, 16), (-11, -15, 13)):
                o(tom, dx, dy, r, r)
            l(tom, [-11, -18, 4, -27], 3); l(tom, [18, 14, 33, 30], 1); o((0, 0, 0), 20, 13, 5, 5)
        elif i == 3:
            xanh = (.15, .5, .85)
            self.tri(xanh, x - 14 * k, y, x - 33 * k, y + 17 * k, x - 33 * k, y - 17 * k)
            o(xanh, 3, 0, 46, 28); o((.75, .9, 1), 3, -6, 32, 10); o((1, 1, 1), 16, 4, 9, 9); o((0, 0, 0), 17, 4, 4, 4)
        elif i == 4:
            vang = (.93, .68, .12)
            for d in (2, 10, 18):
                l((.2, .35, .2), [-12, 0, -30, d], 3)
            o(vang, -3, -5, 36, 30); o(vang, 13, 13, 21, 21); o(do, 12, 26, 13, 11); o((0, 0, 0), 17, 16, 4, 4)
            self.tri((.95, .45, .05), x + 22 * k, y + 16 * k, x + 33 * k, y + 11 * k, x + 22 * k, y + 8 * k)
            l(nau, [-6, -19, -6, -30]); l(nau, [4, -19, 4, -30])
        else:
            for s in (-1, 1):
                l((.4, .24, .1), [s * 7, 10, s * 17, 31], 2.5); l((.4, .24, .1), [s * 13, 22, s * 26, 25])
                o(nau, s * 18, 5, 17, 10)
                o((0, 0, 0), s * 6, 2, 5, 6)
            o(nau, 0, -4, 28, 36); o((.95, .82, .62), 0, -16, 18, 13); o((0, 0, 0), 0, -13, 7, 5)

    def chat(self, s, x, y, r):
        """Chất bài: 0 bích, 1 chuồn, 2 cơ, 3 rô."""
        mau = (.82, .08, .1) if s > 1 else (.08, .08, .12)
        if s == 3:
            self.tri(mau, x - r, y, x, y + r * 1.4, x + r, y)
            self.tri(mau, x - r, y, x, y - r * 1.4, x + r, y)
        elif s == 1:
            for dx, dy in ((0, .55), (-.6, -.3), (.6, -.3)):
                self.oval(mau, x + (dx - .55) * r, y + (dy - .55) * r, r * 1.1, r * 1.1)
            self.tri(mau, x, y, x - r * .4, y - r * 1.3, x + r * .4, y - r * 1.3)
        else:
            d = 1 if s == 2 else -1
            for dx in (-.5, .5):
                self.oval(mau, x + (dx - .56) * r, y + (d * .35 - .56) * r, r * 1.12, r * 1.12)
            self.tri(mau, x - r * 1.03, y + d * r * .15, x + r * 1.03, y + d * r * .15, x, y - d * r * 1.2)
            if s == 0:
                self.tri(mau, x, y, x - r * .4, y - r * 1.4, x + r * .4, y - r * 1.4)

    def la_bai(self, x, y, r, s, lat):
        """lat: 0 là úp, 1 là ngửa (x là tâm lá bài)."""
        w = max(4, 68 * abs(math.cos(lat * math.pi)))
        x0 = x - w / 2
        self.box((0, 0, 0, .3), x0 + 4, y - 5, w, 100, 8)
        self.box((1, 1, .97), x0, y, w, 100, 8)
        if lat < .5:
            self.box((.62, .08, .12), x0 + w * .07, y + 5, w * .86, 90, 6)
            self.box((.95, .75, .3), x0 + w * .2, y + 15, w * .6, 70, 5)
            self.box((.62, .08, .12), x0 + w * .27, y + 21, w * .46, 58, 4)
        elif w > 55:
            mau = (.82, .08, .1) if s > 1 else (.08, .08, .12)
            chu = {1: "A", 11: "J", 12: "Q", 13: "K"}.get(r, str(r))
            self.text(chu, x0 + 18, y + 80, 26, mau)
            self.chat(s, x0 + 17, y + 57, 7)
            self.chat(s, x + 9, y + 30, 16)

    def xuc_xac(self, x, y, v):
        self.box((0, 0, 0, .3), x - 35, y - 42, 76, 76, 16)
        self.box((.82, .78, .7), x - 38, y - 38, 76, 76, 16)
        self.box((1, .99, .95), x - 36, y - 33, 72, 70, 14)
        if self.tro == "Bầu Cua":
            self.icon(v, x, y + 1, .95)
            return
        cham = {1: (4,), 2: (0, 8), 3: (0, 4, 8), 4: (0, 2, 6, 8), 5: (0, 2, 4, 6, 8), 6: (0, 2, 3, 5, 6, 8)}[v]
        for c in cham:
            r = 20 if v == 1 else 13
            self.oval((.82, .08, .08) if v in (1, 4) else (.1, .1, .15),
                      x + (c % 3 - 1) * 20 - r / 2, y + 2 + (c // 3 - 1) * 20 - r / 2, r, r)

    def lap_lich(self, hang):
        """Mỗi lá: (lúc chia, lúc lật); None là chờ người chơi tự nặn."""
        self.lich, self.nan, self.keo_bai = {}, [0, 0, 0], None
        if self.tro == "Bài Cào":
            for i in range(3):
                self.lich[0, i] = (.3 + i * .9, None)
                self.lich[1, i] = (.75 + i * .9, 3.0 + (.6, 1.7, 3.3)[i])
            return 7.6
        for n, (k, i) in enumerate(((0, 0), (1, 0), (0, 1), (1, 1))):
            self.lich[k, i] = (.3 + n * .55, (2.8, 4.6, 3.6, 5.4)[n])
        t = 6.3
        for k, (_, bai) in enumerate(hang):
            if len(bai) == 3:                         # lá thứ ba: chờ lâu hơn
                self.lich[k, 2] = (t + .3, t + 1.8)
                t += 2.6
        return t + .6

    def dang_nan(self):
        return (self.tro == "Bài Cào" and self.lac_t > 0 and self.T - self.lac_t >= 2.99
                and min(self.nan) < 1)

    def chia_hieu_ung(self, hang):
        tuoi = self.T - self.lac_t if self.lac_t > 0 else 99
        self.box((.12, .06, .04), 603, 395, 74, 104, 8)
        for k in range(3):
            self.la_bai(W / 2 - k * 3, 400 + k * 3, 1, 0, 0)
        for k, (nhan, bai) in enumerate(hang):
            x0 = 260 + k * 530
            self.box((0, 0, 0, .25), x0 - 70, 302, 330, 140, 16)
            da_lat = []
            for i, (r, s) in enumerate(bai):
                chia, lat = self.lich[k, i]
                if tuoi <= chia:
                    continue
                bay = min(1, (tuoi - chia) / .45)
                bay = bay * (2 - bay)
                x = W / 2 + (x0 + i * 76 - W / 2) * bay
                y = 400 - 80 * bay
                if lat is None:                       # bài của người chơi
                    p = self.nan[i] if self.lac_t > 0 else 1
                    self.la_bai(x, y, r, s, 1 if p > 0 else 0)
                    if 0 < p < 1:
                        self.box((.62, .08, .12), x - 34, y + p * 100, 68, (1 - p) * 100, 6)
                        self.line((.95, .75, .3), [x - 34, y + p * 100, x + 34, y + p * 100], 2.5)
                    if self.dang_nan() and p < 1:
                        self.ui_ban.append((x - 34, y, 68, 100, "nan", i))
                else:
                    f = min(1, max(0, (tuoi - lat) / .6))
                    cho = 0 < lat - tuoi < .8          # lá sắp lật thì rung và phát sáng
                    if cho:
                        x += math.sin(self.clock * 45) * 3
                        self.box((1, .85, .2, .7), x - 40, y - 6, 80, 112, 12)
                    p = f
                    self.la_bai(x, y, r, s, f)
                if p >= 1:
                    da_lat.append((r, s))
            if self.lac_t <= 0:
                self.text(nhan, x0 + 95, 465, 25, (1, .9, .45))
            else:
                ten = "Bạn" if self.tro == "Bài Cào" and k == 0 else nhan.split(":")[0]
                self.text(f"{ten}: {diem(da_lat) if da_lat else '?'}", x0 + 95, 465, 25, (1, 1, 1))
        if self.dang_nan():
            self.text("Kéo từng lá lên để nặn bài", W / 2, 290, 24, (1, .95, .6))

    def bat_dia(self, xx):
        tuoi = self.T - self.lac_t if self.lac_t > 0 else 99
        lac = tuoi < 2.4
        rung = math.sin(self.clock * 38) * (6 + tuoi * 7) if lac else 0
        nhay = abs(math.sin(self.clock * 19)) * 18 if lac else 0
        self.oval((0, 0, 0, .3), 480, 282, 320, 70)
        self.oval((.93, .95, .98), 480 + rung, 292, 320, 72)
        self.oval((.2, .4, .75), 496 + rung, 300, 288, 54)
        self.oval((.93, .95, .98), 510 + rung, 306, 260, 44)
        if not lac:
            for i, v in enumerate(xx):
                self.xuc_xac(550 + i * 90, 365, v)
        mo = min(1, max(0, (tuoi - 3.4) / 2.2))       # hé bát từ từ
        if mo < 1:
            x = W / 2 + rung + mo * mo * 320
            y, a = 322 + nhay + mo * 25, min(1, (1 - mo) * 4)
            for c, w, h in (((.12, .25, .55, a), 290, 270), ((.2, .42, .78, a), 266, 250)):
                Color(*c)
                Ellipse(pos=(x - w / 2, y - h / 2), size=(w, h), angle_start=-90, angle_end=90)
            self.oval((.95, .78, .3, a), x - 145, y - 14, 290, 28)
            self.oval((.12, .25, .55, a), x - 45, y + 113, 90, 26)
            self.line((1, 1, 1, .4 * a), [x - 95, y + 35, x - 75, y + 80, x - 35, y + 108], 4)
        if self.lac_t > 0 and xx:
            chu = "Đang lắc..." if lac else "Nín thở..." if tuoi < 3.4 else "Mở từ từ..."
            self.text(chu, W / 2, 288, 26, (1, .95, .6))

    def kich_tinh(self):
        """Viền đỏ đập theo nhịp tim khi chờ, chữ lớn khi có kết quả."""
        if self.lac_t > 0:
            nhip = max(0, math.sin(self.clock * 8)) ** 4
            Color(1, .15, .1, .25 + .6 * nhip)
            Line(rounded_rectangle=(136, 164, 1008, 468, 24), width=4 + nhip * 6)
        elif self.thang is not None and self.kq and len(self.kq) > 1 and self.sau < 2.2:
            to = int(44 + 26 * max(0, 1 - self.sau * 3))
            chu, mau = ("THẮNG RỒI!", (1, .85, .2)) if self.thang else ("TIẾC QUÁ!", (.85, .85, .9))
            self.box((0, 0, 0, .65), 440, 355, 400, 90, 30)
            self.text(chu, W / 2, 400, to, mau)

    def draw_ban(self):
        self.ui_ban = []
        xong = self.lac_t <= 0
        self.box((0, 0, 0, .55), 0, 0, W, H)
        self.box((.3, .13, .05), 120, 148, 1040, 500, 34)
        self.box((.95, .75, .3), 130, 158, 1020, 480, 28)
        nen = {"Bầu Cua": (.07, .38, .2), "Tài Xỉu": (.45, .06, .08),
               "Baccarat": (.05, .2, .4), "Bài Cào": (.24, .1, .34)}[self.tro]
        self.box(nen, 136, 164, 1008, 468, 24)
        self.oval((1, 1, 1, .06), 240, 230, 800, 320)
        for k in range(30):                           # viền đèn nhấp nháy
            sang = (int(self.clock * 4) + k) % 3 == 0
            self.oval((1, 1, .8) if sang else (.75, .5, .15), 150 + k * 33.5, 636, 10, 10)
        self.box((.95, .75, .3), 500, 575, 280, 50, 25)
        self.text(self.tro.upper(), W / 2, 600, 30, (.35, .08, .05))
        self.nut(1070, 578, 55, 42, "X", "dong", mau=(.7, .15, .1))
        trung = self.trung if xong else set()
        nhay = int(self.clock * 6) % 2 == 0
        if self.tro == "Bầu Cua":
            for i, ten in enumerate(LINH_VAT):
                x = 165 + i * 162
                self.nut(x, 478, 140, 90, "", "chon", i, i in self.chon or (i in trung and nhay),
                         (1, .93, .72))
                self.icon(i, x + 70, 530, 1)
                self.text(ten, x + 70, 491, 20, MAU_LV[i])
        elif self.tro != "Bài Cào":
            ds = (("Tài", "TÀI 11-17"), ("Xỉu", "XỈU 4-10")) if self.tro == "Tài Xỉu" else (
                ("Con", "CON x2"), ("Hòa", "HÒA x9"), ("Cái", "CÁI x1.95"))
            vi_tri = (185, 885) if self.tro == "Tài Xỉu" else (185, 540, 895)
            for x, (gt, ten) in zip(vi_tri, ds):
                mau = {"Tài": (.75, .12, .1), "Xỉu": (.12, .12, .16), "Con": (.15, .35, .8),
                       "Hòa": (.15, .55, .25), "Cái": (.75, .12, .1)}[gt]
                y = 370 if self.tro == "Tài Xỉu" else 505
                self.nut(x, y, 200, 100 if y == 370 else 60, ten, "chon", gt,
                         gt in self.chon or (gt in trung and nhay), mau)
        else:
            self.text("Ba tiên lớn nhất, sau đó đến 9 nút", W / 2, 540, 22)
        kq = self.kq or ("",)
        xx, hang = kq[1:] if len(kq) > 1 else ([], [])
        if self.tro in ("Bầu Cua", "Tài Xỉu"):
            self.bat_dia(xx)
        else:
            self.chia_hieu_ung(hang)
        if xong and kq[0]:
            self.box((0, 0, 0, .6), 340, 270, 600, 36, 18)
            self.text(kq[0], W / 2, 288, 24, (.6, 1, .6) if self.thang else (1, .95, .7))
        for i, v in enumerate(CUOC):                  # phỉnh cược
            x = 270 + i * 90
            mau = ((.2, .45, .85), (.15, .6, .3), (.8, .15, .15), (.45, .2, .6))[i]
            self.nut(x, 176, 72, 72, "", "cuoc", v, v == self.cuoc, nen)
            self.oval(mau, x, 176, 72, 72)
            Color(1, 1, 1, .9)
            Line(circle=(x + 36, 212, 29), width=2, dash_length=6, dash_offset=5)
            self.text(f"{v // 1000}K", x + 36, 212, 22)
        choi = "LẮC" if self.tro in ("Bầu Cua", "Tài Xỉu") else "CHIA BÀI"
        if self.dang_nan():
            self.nut(690, 184, 300, 58, "LẬT HẾT", "lat", mau=(.85, .25, .1))
        else:
            self.nut(690, 184, 300, 58, choi if xong else "...", "choi", mau=(.85, .25, .1))
        self.kich_tinh()
        if xong and self.thang and self.sau < 2.2:    # mưa xu khi thắng
            for k in range(36):
                x = 180 + k * 137 % 920
                y = 660 - (self.sau * 330 + k * 61 % 240)
                if y > 180:
                    w = 6 + abs(math.sin(self.clock * 9 + k)) * 18
                    self.oval((.75, .5, .05), x - w / 2, y - 2, w, 24)
                    self.oval((1, .86, .3), x - w / 2 + 1, y, w - 2, 20)


NGAY = 900                # 1 ngày trong game = 15 phút ngoài đời
DINH = 2200               # cửa đình làng
# giờ, trời trên, trời dưới, lớp phủ ánh sáng
_DEM = ((.02, .04, .14), (.1, .14, .32), (.02, .03, .18, .55))
_NGAY = ((.3, .6, .92), (1, .89, .72), (1, .8, .5, 0))
MOC = ((0, *_DEM), (4.5, *_DEM), (6, (.36, .46, .76), (1, .66, .46), (1, .5, .3, .14)),
       (8, *_NGAY), (16, *_NGAY), (18, (.27, .25, .55), (1, .47, .2), (.85, .3, .1, .22)),
       (19.5, *_DEM), (24, *_DEM))


class Troi:
    """Ngày đêm và đình làng."""
    gio, ngay, loc, cung_t, chao_t = 0.0, 1, 0.0, 0, 0
    ngay_cung = 0

    def gio_game(self):
        return (6 + self.gio / NGAY * 24) % 24

    def troi_qua(self, dt):
        self.gio += dt
        self.loc = max(0, self.loc - dt)
        self.cung_t -= dt
        self.chao_t -= dt
        if self.gio >= NGAY:
            self.gio -= NGAY
            self.ngay += 1
            self.chao_t = 5
            self.save()

    def mau_troi(self):
        h = self.gio_game()
        for a, b in zip(MOC, MOC[1:]):
            if a[0] <= h <= b[0]:
                f = (h - a[0]) / (b[0] - a[0])
                return [[u + (v - u) * f for u, v in zip(p, q)] for p, q in zip(a[1:], b[1:])]

    def ve_troi(self):
        tren, duoi, _ = self.mau_troi()
        self.box(duoi, 0, 0, W, H)
        Color(*tren)
        Rectangle(texture=self.fade_tex, pos=(0, 280), size=(W, H - 280))
        h = self.gio_game()
        if 5.5 <= h <= 18.5:                          # mặt trời mọc, lặn sau núi
            f = (h - 5.5) / 13
            x, y = 80 + 1120 * f, 340 + 280 * math.sin(math.pi * f)
            cam = 1 - math.sin(math.pi * f)
            for r, a in ((105, .08), (75, .16), (44, 1)):
                self.oval((1, .93 - cam * .4, .55 - cam * .35, a), x - r, y - r, 2 * r, 2 * r)

    def ve_dem(self):
        """Phủ ánh sáng theo giờ, rồi vẽ sao, trăng, đèn và đom đóm."""
        tren, _, phu = self.mau_troi()
        self.box(phu, 0, 0, W, H)
        dem = max(0, min(1, (phu[3] - .15) / .4))
        if dem <= 0:
            return
        for k in range(60):
            r = 2 + k % 3
            a = dem * (.5 + .5 * math.sin(self.clock * 2 + k))
            self.oval((1, 1, .9, a), k * 211 % W, 525 + k * 97 % 190, r, r)
        f = ((self.gio_game() - 18) % 24) / 12
        x, y = 100 + 1080 * f, 520 + 110 * math.sin(math.pi * min(1, f))
        self.oval((.8, .85, 1, .15 * dem), x - 65, y - 65, 130, 130)
        self.oval((.96, .96, .86, dem), x - 32, y - 32, 64, 64)
        for dx, dy, r in ((-12, 6, 14), (8, -12, 18), (10, 10, 8)):
            self.oval((.8, .8, .74, dem), x + dx - r / 2, y + dy - r / 2, r, r)
        goc = W / 2 - self.cam()
        den = [(400 + d, 284) for d in (-60, 60)] + [(1600 + d, 284) for d in (-60, 60)]
        den += [(n + d, 308) for n in (400, 1600) for d in (-115, 115)]
        den += [(n + d, 284) for n in (NHA_MINH, NHA_BA) for d in (-60, 60)]
        den += [(DINH - 75, 300), (DINH + 75, 300), (CHO, 320)]
        for wx, wy in den:                            # cửa sổ, đèn lồng sáng
            for r, a in ((60, .1), (34, .18), (12, .7)):
                self.oval((1, .72, .25, a * dem), goc + wx - r, wy - r, 2 * r, 2 * r)
        for k in range(18):                           # đom đóm
            x = goc + 420 + k * 101 % 900 + math.sin(self.clock + k) * 30
            y = 90 + k * 67 % 170 + math.sin(self.clock * 1.7 + k * 2) * 18
            a = dem * max(0, math.sin(self.clock * 3 + k))
            self.oval((.8, 1, .3, a * .25), x - 9, y - 9, 18, 18)
            self.oval((.95, 1, .5, a), x - 3, y - 3, 6, 6)

    def paint_dinh(self):
        x = DINH
        self.box((.55, .53, .5), x - 165, 215, 330, 22)     # nền đá
        self.box((.95, .82, .52), x - 135, 237, 270, 110)
        self.box((.3, .1, .06), x - 40, 237, 80, 88, 4)
        for dx in (-125, -60, 48, 113):
            self.box((.62, .12, .08), x + dx, 237, 14, 110)
        ngoi = (.55, .2, .14)
        for y, rong in ((340, 185), (415, 125)):            # hai tầng mái cong
            self.poly(ngoi, [(x, y + 35), (x - rong - 25, y + 22), (x - rong + 20, y),
                             (x + rong - 20, y), (x + rong + 25, y + 22), (x + rong - 55, y + 60),
                             (x - rong + 55, y + 60), (x - rong - 25, y + 22)])
            self.line((.95, .72, .28), [x - rong - 25, y + 22, x - rong + 20, y, x + rong - 20, y,
                                        x + rong + 25, y + 22], 3)
        self.box((.95, .82, .52), x - 80, 398, 160, 18)
        self.oval((1, .8, .25), x - 14, 472, 28, 28)
        self.box((.45, .08, .05), x - 60, 353, 120, 34, 6)
        self.text("ĐÌNH LÀNG", x, 370, 19, (1, .86, .35))
        for dx in (-75, 75):
            self.oval((.9, .15, .1), x + dx - 11, 288, 22, 26)

    def gan_dinh(self):
        return not self.trong and abs(self.x_nv - DINH) < 80

    def tuong_tac_dinh(self):
        if self.x_nv < 190:
            self.x_nv, self.trong = self.x_ngoai, False
            self.save()
        elif abs(self.x_nv - 640) > 170:
            self.say("Hãy đến trước bàn thờ Ông Tổ")
        elif self.ngay_cung == self.ngay:
            self.say("Hôm nay con đã cúng rồi, mai hãy quay lại")
        else:
            self.loc, self.cung_t, self.ngay_cung = NGAY, 4, self.ngay
            self.save()
            self.say("Ông Tổ ban lộc! Cá hiếm dễ cắn câu gấp 5 lần trong 1 ngày", 5)

    def paint_dinh_trong(self):
        vang, do, go = (.95, .76, .3), (.66, .08, .06), (.3, .11, .05)
        self.grad("vach", (.42, .16, .08), (.2, .06, .04), 0, 200, W, 520)
        for x in range(0, W, 80):                     # vách gỗ
            self.box((0, 0, 0, .18), x + 8, 215, 64, 130, 6)
            self.line((.55, .25, .12, .5), [x, 200, x, 640], 1)
        self.grad("gach", (.34, .14, .09), (.66, .33, .2), 0, 0, W, 200)
        for x in range(-640, 1921, 110):              # gạch Bát Tràng
            self.line((.28, .12, .08), [640 + (x - 640) * 1.5, 0, 640 + (x - 640) * .8, 200], 1.2)
        for y in (40, 90, 135, 172):
            self.line((.28, .12, .08), [0, y, W, y], 1.2)
        self.tri(do, 500, 0, 780, 0, 720, 200)        # chiếu đỏ
        self.tri(do, 500, 0, 720, 200, 560, 200)
        for dx in (-1, 1):
            self.line(vang, [640 + dx * 128, 0, 640 + dx * 74, 200], 3)
        self.box(go, 0, 645, W, 75)                   # xà chạm
        for y in (648, 712):
            self.box(vang, 0, y, W, 5)
        for x in range(30, W, 90):
            for r, c in ((20, vang), (13, go), (6, vang)):
                self.oval(c, x - r, 682 - r, 2 * r, 2 * r)
        for dx in (-1, 1):                            # rèm
            x = 640 + dx * 250
            self.tri(do, x, 645, x - dx * 110, 645, x, 440)
            self.line(vang, [x - dx * 108, 643, x - dx * 45, 570, x, 442], 3)
            self.oval(vang, x - 12, 505, 24, 24)
        self.box(vang, 455, 578, 370, 64, 8)          # hoành phi
        self.box(go, 463, 585, 354, 50, 6)
        self.text("ĐỨC  LƯU  QUANG", 640, 610, 30, (1, .86, .35))
        for r, c in ((112, vang), (102, go), (90, vang), (84, (.45, .04, .03))):
            self.oval(c, 640 - r, 455 - r, 2 * r, 2 * r)
        self.box(vang, 600, 430, 80, 130, 26)         # bài vị
        self.box(do, 608, 438, 64, 114, 20)
        self.text("TỔ", 640, 522, 30, (1, .9, .5))
        self.text("SƯ", 640, 478, 30, (1, .9, .5))
        for x, w, y, h in ((495, 290, 300, 40), (455, 370, 215, 85)):    # hương án hai bậc
            self.box(vang, x - 5, y - 4, w + 10, h + 8, 8)
            self.box(do, x, y, w, h, 6)
        for k in range(5):
            x = 500 + k * 70
            self.oval(vang, x - 22, 235, 44, 44)
            self.oval(do, x - 15, 242, 30, 30)
            self.oval(vang, x - 6, 251, 12, 12)
        self.text("ÔNG TỔ NGHỀ CÁ", 640, 320, 20, (1, .86, .35))
        for x, chu in ((215, "UỐNG NƯỚC NHỚ NGUỒN"), (1065, "ĂN QUẢ NHỚ CÂY TRỒNG")):
            self.box((.2, .06, .03), x - 40, 195, 80, 450)    # cột sơn son
            self.box(do, x - 32, 195, 64, 450)
            self.box((1, .4, .3, .35), x - 22, 195, 10, 450)
            self.box(vang, x - 27, 318, 54, 300, 8)
            self.box(go, x - 22, 323, 44, 290, 6)
            for i, tu in enumerate(chu.split()):
                self.text(tu, x, 586 - i * 52, 17, (1, .86, .35))
            self.box((.62, .6, .55), x - 52, 188, 104, 28, 10)
        for dx in (-1, 1):                            # đôi hạc đứng trên rùa
            x = 640 + dx * 250
            self.oval((.45, .36, .14), x - 40, 200, 80, 34)
            self.oval((.55, .45, .18), x - dx * 48 - 12, 212, 24, 20)
            for k in (-9, 9):
                self.line(vang, [x + k, 228, x + k, 300], 3)
            self.oval(vang, x - 30, 290, 60, 38)
            self.line(vang, [x - dx * 12, 315, x - dx * 30, 355, x - dx * 14, 390], 6)
            self.oval(vang, x - dx * 14 - 11, 382, 22, 20)
            self.line(do, [x - dx * 20, 392, x - dx * 44, 384], 3)
        self.line(go, [300, 215, 335, 330, 370, 215], 8)      # trống
        self.oval(vang, 285, 300, 100, 110)
        self.oval(do, 291, 305, 88, 100)
        self.oval((.9, .78, .55), 305, 320, 60, 70)
        for x in (912, 1000):                         # chuông đồng
            self.line(go, [x, 215, x, 430], 8)
        self.line(go, [900, 430, 1012, 430], 10)
        self.line(vang, [956, 430, 956, 402], 3)
        self.poly((.62, .46, .18), [(956, 405), (932, 395), (924, 320), (914, 300), (998, 300), (988, 320), (980, 395)])
        for y in (325, 365):
            self.line(vang, [924, y, 988, y], 2)
        self.box((.2, .06, .03), 35, 195, 100, 195, 6)
        self.box((.62, .85, .95), 45, 200, 80, 180, 30)
        self.box((.4, .65, .25), 45, 200, 80, 55)
        self.text("CỬA RA", 85, 415, 20, (1, .86, .35))

    def draw_dinh(self):
        t = self.clock
        self.stamp(self.dinh_tex, 0, 0, W, H)
        for k, x in enumerate((130, 385, 895, 1150)):     # đèn lồng
            s = math.sin(t * 1.4 + k) * 5
            self.line((.95, .76, .3), [x, 645, x + s, 600], 1.5)
            self.oval((1, .65, .2, .18), x + s - 48, 526, 96, 96)
            self.oval((.9, .12, .08), x + s - 25, 548, 50, 54)
            self.box((.95, .76, .3), x + s - 13, 540, 26, 9)
            self.line((.95, .76, .3), [x + s, 540, x + s, 515], 2.5)
        for x in (525, 755):                          # nến
            self.box((.95, .76, .3), x - 14, 340, 28, 10)
            self.box((.85, .12, .1), x - 6, 350, 12, 55)
            f = math.sin(t * 13 + x) * 4
            self.oval((1, .6, .1, .2), x - 32, 390, 64, 64)
            self.oval((1, .78, .2), x - 6, 405, 12, 26 + f)
        for x in (572, 708):                          # mâm ngũ quả
            self.oval((.95, .76, .3), x - 36, 340, 72, 18)
            for dx, dy, c in ((-20, 0, (.95, .55, .1)), (4, 0, (.3, .65, .2)), (-8, 17, (.95, .8, .15))):
                self.oval(c, x + dx - 3, 348 + dy, 23, 23)
        self.oval((.8, .62, .2), 605, 338, 70, 45)    # bát hương và khói
        for k, x in enumerate((626, 640, 654)):
            self.line((.6, .15, .1), [x, 378, x, 415], 2)
            self.oval((1, .5, .1), x - 3, 413, 6, 6)
            for n in range(6):
                p = (t * .22 + n / 6 + k * .13) % 1
                sx = x + math.sin(p * 9 + t + k) * 26 * p + (k - 1) * p * 60
                self.oval((.92, .92, .92, .22 * (1 - p)), sx - 4 - p * 7, 415 + p * 150, 7 + p * 14, 7 + p * 14)
        for k, x, lat in ((1, 420, False), (6, 865, True)):     # người đi lễ đang vái
            cui = max(0, math.sin(t * 1.6 + k)) * 9
            self.nguoi(k, x, 178 - cui, lat, self.dan[k])
            tay = x + (-20 if lat else 20)
            self.line((.6, .15, .1), [tay, 245 - cui, tay + (-8 if lat else 8), 290 - cui], 2)
            self.oval((1, .55, .1), tay + (-12 if lat else 4), 287 - cui, 8, 8)
            self.oval((1, .85, .68), tay - 9, 240 - cui, 18, 15)
        self.nguoi(3, 1140, 172, True)                # ông từ
        self.box((0, 0, 0, .55), 1095, 355, 90, 28, 10)
        self.text("Ông Từ", 1140, 369, 17, (1, .9, .5))
        da = self.ngay_cung == self.ngay
        if int(t / 4) % 2 == 0:
            self.bong_noi("Mai con lại đến nhé" if da else "Thắp hương đi con", 1140, 396)

    def hieu_ung_cung(self):
        t = 4 - self.cung_t
        a = min(1, self.cung_t)
        for k in range(16):                           # hào quang
            g = k * math.pi / 8 + t * .5
            self.tri((1, .85, .3, .16 * a), 640, 480, 640 + math.cos(g - .09) * 700, 480 + math.sin(g - .09) * 700,
                     640 + math.cos(g + .09) * 700, 480 + math.sin(g + .09) * 700)
        for k in range(45):                           # cánh sen rơi
            y = 760 - (t * 170 + k * 73) % 640
            x = k * 149 % W + math.sin(t * 2 + k) * 30
            self.oval((1, .66, .76, a), x, y, 13, 9)

    def hud_ngay(self):
        h = self.gio_game()
        buoi = "Sáng" if 5 <= h < 11 else "Trưa" if h < 14 else "Chiều" if 14 <= h < 18 else "Tối"
        buoi = "Tối" if h < 5 else buoi
        self.box((0, 0, 0, .45), 15, 588, 330, 40, 12)
        self.text(f"Ngày {self.ngay} - {int(h):02d}:{int(h % 1 * 6) * 10:02d} {buoi}", 180, 608, 22)
        if self.loc > 0:
            self.box((.6, .1, .05, .85), 15, 540, 330, 40, 12)
            self.text(f"Lộc Ông Tổ x5 - còn {int(self.loc) // 60}:{int(self.loc) % 60:02d}",
                      180, 560, 21, (1, .9, .4))
        if self.chao_t > 0:                           # sang ngày mới
            t = 5 - self.chao_t
            a = min(1, t * 2, self.chao_t)
            self.box((1, .6, .25, .35 * a), 0, 0, W, H)
            y = 250 + min(1, t / 3) * 210
            for k in range(14):
                g = k * math.pi / 7 + t * .4
                self.line((1, .9, .5, .6 * a), [640 + math.cos(g) * 75, y + math.sin(g) * 75,
                                                640 + math.cos(g) * 130, y + math.sin(g) * 130], 5)
            self.oval((1, .86, .35, a), 580, y - 60, 120, 120)
            self.box((0, 0, 0, .6 * a), 390, 250, 500, 110, 26)
            self.text(f"NGÀY {self.ngay}", 640, 325, 48, (1, .9, .45, a))
            self.text("Ò ó o... trời sáng rồi!", 640, 275, 24, (1, 1, 1, a))


NHA_MINH, NHA_BA = 2650, 3200   # cửa hai ngôi nhà mới
CAY_XOAI, CHO_CANH = 1850, 2070
TIEN_TIEM = 200000              # tiền tiêm phòng dại khi bị chó cắn
TRAI_MOI_NGAY = 10


class Vuon:
    """Nhà của mình, vườn xoài nhà ông Ba và con chó canh."""
    pha, pha_t, pha_dai, cho_x, hai_t = "quay", 3, 3, CHO_CANH, 0
    xoai_ngay, xoai_con = 0, TRAI_MOI_NGAY

    def vao(self, noi):
        self.x_ngoai, self.x_nv, self.trong, self.hold = self.x_nv, 150.0, noi, None
        if noi == "vuon":
            self.pha, self.pha_t, self.pha_dai, self.cho_x = "quay", 4, 4, CHO_CANH
            if self.xoai_ngay != self.ngay:
                self.xoai_ngay, self.xoai_con = self.ngay, TRAI_MOI_NGAY
            self.say("Chó quay đi thì bước. Nó ngoảnh lại thì ĐỨNG YÊN!", 5)

    def ra_ngoai(self):
        self.x_nv, self.trong, self.state = self.x_ngoai, False, "di"
        self.save()

    def tuong_tac_vuon(self):
        if self.x_nv < 240:
            self.ra_ngoai()
        elif self.trong == "nha_minh":
            self.say("Nhà của bạn. Sẽ có thêm nhiều việc để làm ở đây!")
        elif abs(self.x_nv - CAY_XOAI) > 150:
            self.say("Hãy lại gần cây xoài")
        elif self.pha == "nhin":
            self.bi_phat_hien()
        elif self.xoai_con <= 0:
            self.say("Hết xoài chín rồi, mai quay lại nhé")
        elif self.hai_t <= 0:
            kg = round(random.uniform(.2, .9), 2)
            self.bag.append({"ten": "Xoài", "hiem": "Trái cây", "kg": kg, "db": "",
                             "gia": int(kg * 60000 // 1000 * 1000)})
            self.xoai_con -= 1
            self.hai_t = .7
            self.save()
            self.say(f"Hái được xoài {kg} kg (còn {self.xoai_con} trái)")

    def bi_phat_hien(self):
        self.state, self.pha = "bi_can", "duoi"
        self.say("GÂU GÂU! Chó phát hiện ra bạn!", 3)

    def cap_nhat_vuon(self, dt, di):
        self.hai_t -= dt
        if self.trong != "vuon":
            return
        if self.pha == "duoi":
            self.cho_x = max(self.x_nv + 60, self.cho_x - 850 * dt)
            if self.cho_x <= self.x_nv + 60:
                self.pha, self.pha_t = "can", 1.3
            return
        self.pha_t -= dt
        if self.pha == "can":
            if self.pha_t <= 0:
                mat = min(self.money, TIEN_TIEM)
                self.money -= mat
                self.ra_ngoai()
                self.say(f"Bị chó cắn! Tiêm phòng dại hết {tien(mat)}", 5)
            return
        if self.pha_t <= 0:                           # quay đi -> sắp ngoảnh -> nhìn
            self.pha = {"quay": "nghi", "nghi": "nhin", "nhin": "quay"}[self.pha]
            self.pha_t = self.pha_dai = {"quay": random.uniform(1.8, 4), "nghi": .8,
                                         "nhin": random.uniform(1.5, 3)}[self.pha]
        # có 0.2 giây để kịp dừng chân
        if (self.pha == "nhin" and di and self.state == "di" and self.x_nv > 240
                and self.pha_dai - self.pha_t > .2):
            self.bi_phat_hien()

    def cay_xoai(self, x, cao, trai):
        self.oval((0, 0, 0, .2), x - 110, 182, 220, 34)
        self.poly((.45, .29, .14), [(x, 260), (x - 34, 195), (x - 16, 215), (x - 18, 200 + cao * .5),
                                    (x + 14, 200 + cao * .5), (x + 16, 215), (x + 36, 195), (x - 34, 195)])
        self.line((.6, .42, .22), [x - 6, 215, x - 9, 200 + cao * .5], 3)
        for dx in (-85, 80):
            self.line((.4, .25, .12), [x, 200 + cao * .42, x + dx, 200 + cao * .76], 9)
        tan = ((-118, .76, 80), (112, .76, 82), (-60, 1.0, 92), (64, 1.02, 90), (0, .82, 108), (2, 1.2, 76))
        for lop, mau in enumerate(((.09, .3, .14), (.17, .45, .17), (.3, .6, .2))):
            for dx, dy, r in tan:
                r2 = r * (1 - lop * .2)
                self.oval(mau, x + dx - r2 - lop * 7, 200 + cao * dy - r2 * .72 + lop * 11, r2 * 2, r2 * 1.45)
        for dx, dy, r in tan:                                # lá xoài dài
            for n in range(12):
                lx = x + dx + (n * 53 % 140 - 70) * r / 90
                ly = 200 + cao * dy + (n * 37 % 96 - 48) * r / 90
                d = 1 if n % 2 else -1
                self.tri((.45, .72, .24) if n % 3 else (.24, .52, .18), lx, ly, lx + d * 14, ly + 2, lx + d * 22, ly - 17)
        for n in range(trai):
            self.ve_xoai(x - 135 + n * 67 % 270, 200 + cao * .6 + n * 41 % 85, 40)

    def ve_xoai(self, x, y, s):
        self.line((.35, .3, .1), [x, y + s * .75, x + s * .05, y + s * .42], 1.5)
        self.oval((.8, .45, .03), x - s * .4, y - s * .52, s * .82, s * 1.02)
        self.oval((1, .72, .08), x - s * .37, y - s * .46, s * .74, s * .94)
        self.oval((1, .86, .2), x - s * .3, y - s * .28, s * .52, s * .68)
        self.oval((.95, .4, .15, .45), x, y - s * .2, s * .3, s * .5)
        self.oval((1, .98, .75, .85), x - s * .2, y + s * .08, s * .15, s * .24)
        self.tri((.3, .6, .2), x + s * .04, y + s * .5, x + s * .45, y + s * .75, x + s * .3, y + s * .45)

    def hoa(self, x, y, mau):
        self.line((.2, .5, .18), [x, y - 16, x, y], 2)
        for dx, dy in ((-5, 0), (5, 0), (0, 5), (0, -5)):
            self.oval(mau, x + dx - 4.5, y + dy - 4.5, 9, 9)
        self.oval((1, .85, .15), x - 3, y - 3, 6, 6)

    def paint_vuon(self):
        self.grad("trovuon", (1, .9, .68), (.38, .68, .96), 0, 250, 2200, 470)
        for x in range(0, 2400, 330):
            self.oval((.52, .72, .66), x - 260, 160, 520, 320)
        for x in range(100, 2400, 270):
            self.oval((.36, .6, .38), x - 190, 180, 380, 220)
        self.nha(1330)                                       # nhà ông Ba phía sau vườn
        for x in (330, 850, 1650):
            self.cay_chuoi(x, x % 7)
        for x in range(0, 2200, 34):                         # hàng rào tre
            self.line((.78, .62, .28), [x, 222, x, 318 + x % 3 * 6], 8)
            self.line((.95, .82, .45), [x - 2, 226, x - 2, 312], 1.5)
        for y in (246, 294):
            self.line((.52, .36, .16), [0, y, 2200, y], 5)
        self.grad("datvuon", (.22, .45, .15), (.56, .76, .28), 0, 0, 2200, 226)
        self.box((.62, .45, .27), 0, 146, 2200, 54, 20)
        self.box((.82, .66, .42), 0, 153, 2200, 40, 16)
        for i in range(60):                                  # đá lát
            self.oval((.7, .62, .5), i * 38 + i % 3 * 5, 162 + i * 7 % 20, 24, 10)
        for i in range(230):
            x, y = i * 97 % 2200, i * 53 % 130
            self.line((.18, .46, .13), [x - 7, y + 11, x, y, x + 2, y + 14, x, y, x + 8, y + 9], 1)
            if i % 6 == 0:
                self.hoa(x + 14, y + 18, ((1, .5, .65), (1, .96, .96), (.95, .35, .2))[i % 3])
        for x, c in ((560, 2), (1080, 3), (1520, 2)):
            self.cay_xoai(x, 190 + c * 15, c)
        for x, r in ((300, 40), (356, 30), (1760, 36)):      # chum nước
            self.oval((.5, .27, .14), x - r, 196, r * 2, r * 2.2)
            self.oval((.68, .4, .2), x - r * .7, 210, r * .6, r * 1.3)
            self.oval((.3, .16, .08), x - r * .75, 190 + r * 2, r * 1.5, r * .5)
        for dx in (40, 190):                                 # cổng tre
            self.box((.5, .32, .14), dx, 180, 18, 210, 6)
        for k in range(14):
            self.oval((.2, .55, .2), 30 + k * 13, 398 + k % 3 * 7, 34, 22)
            self.oval((.95, .2, .55), 36 + k * 13, 404 + k % 4 * 8, 13, 13)
        self.box((.5, .2, .08), 55, 344, 140, 40, 10)
        self.text("CỔNG RA", 125, 364, 22, (1, .9, .5))
        self.box((.72, .45, .2), 2100, 178, 100, 80, 6)      # chuồng Cậu Vàng
        self.tri((.66, .2, .12), 2082, 252, 2150, 318, 2218, 252)
        self.oval((.14, .07, .04), 2124, 150, 52, 76)
        self.box((.98, .9, .65), 2105, 236, 90, 24, 6)
        self.text("CẬU VÀNG", 2150, 248, 14, (.4, .15, .05))

    def buom(self, goc):
        t = self.clock
        for k in range(6):
            x = goc + 260 + k * 330 + math.sin(t * .7 + k) * 120
            y = 230 + k % 3 * 55 + math.sin(t * 2 + k * 2) * 30
            w = 4 + abs(math.sin(t * 14 + k)) * 11
            c = ((1, .8, .1), (1, .45, .6), (.5, .75, 1))[k % 3]
            self.oval(c, x - w, y, w, 13)
            self.oval(c, x, y, w, 13)
            self.line((.2, .1, .05), [x, y, x, y + 14], 2)

    def draw_vuon(self):
        goc, t = W / 2 - self.cam(), self.clock
        if self.trong == "nha_minh":
            self.stamp(self.nhaminh_tex, 0, 0, W, H)
            self.grad("tivi", (.15, .4, .7), (.55, .85, .98), 876, 322, 138, 92)
            self.oval((1, .85, .3), 890 + (t * 30) % 100, 370, 20, 20)
            for k in range(3):                               # khói trà
                p = (t * .4 + k / 3) % 1
                self.oval((1, 1, 1, .5 * (1 - p)), 686 + math.sin(p * 8 + k) * 9, 322 + p * 70, 7 + p * 12, 7 + p * 12)
            for k in range(3):                               # quạt quay
                g = t * 14 + k * 2.09
                self.line((.25, .6, .75), [805, 330, 805 + math.cos(g) * 30, 330 + math.sin(g) * 30], 10)
            self.line((.3, .3, .34), [805, 200, 805, 330], 6)
            self.oval((.9, .9, .9), 797, 322, 16, 16)
            tho = math.sin(t * 2) * 3                        # mèo ngủ
            self.line((.9, .55, .15), [1000, 90, 1040, 85, 1052, 108], 9)
            self.oval((.95, .62, .2), 930, 75, 90, 45 + tho)
            self.oval((.97, .68, .26), 912, 82, 45, 40)
            for dx in (0, 24):
                self.tri((.95, .62, .2), 915 + dx, 112, 920 + dx, 134, 931 + dx, 116)
                self.line((.3, .15, .05), [920 + dx * .7, 101, 928 + dx * .7, 101], 2)
            self.text("z z z", 965, 140 + math.sin(t) * 6, 18, (.4, .25, .15))
            return
        self.stamp(self.vuon_tex, goc, 0, 2200, 720)
        self.cay_xoai(goc + CAY_XOAI, 265, self.xoai_con)
        for k in range(3):                                   # gà mổ thóc
            x = goc + 420 + k * 460 + math.sin(t * .6 + k * 2) * 60
            mo = max(0, math.sin(t * 5 + k)) * 16
            self.line((.95, .6, .1), [x, 112, x, 96], 2)
            self.tri((.2, .3, .2), x - 16, 122, x - 44, 148, x - 22, 112)
            self.oval((.96, .93, .86) if k % 2 else (.85, .45, .15), x - 25, 106, 48, 34)
            self.oval((.96, .93, .86) if k % 2 else (.85, .45, .15), x + 12, 130 - mo, 24, 24)
            self.oval((.9, .1, .08), x + 20, 150 - mo, 11, 10)
            self.tri((.98, .65, .1), x + 34, 144 - mo, x + 45, 140 - mo, x + 34, 136 - mo)
            self.oval((0, 0, 0), x + 26, 142 - mo, 4, 4)
        self.buom(goc)

    def dau_cho(self, hx, hy, d, kieu, k=1.0):
        """Đầu Cậu Vàng. kieu: quay (ngủ), nghi, nhin, duoi/can."""
        vang, dam, kem, den = (1, .76, .3), (.82, .5, .16), (1, .94, .78), (.16, .08, .05)

        def o(c, x, y, w, h):
            self.oval(c, hx + (x - w / 2) * k, hy + (y - h / 2) * k, w * k, h * k)

        def l(c, pts, w):
            self.line(c, [(hx if i % 2 == 0 else hy) + v * k for i, v in enumerate(pts)], w * k)

        for m in (-1, 1):                                    # tai tam giác bo tròn
            for c, co in ((dam, 1), ((1, .62, .62), .55)):
                cx, cy = m * 24, 25
                pts = [(cx - m * 16, cy - 6), (cx + m * 14, cy + 30), (cx + m * 14, cy - 12)]
                self.tri(c, *[n for px, py in pts for n in
                              (hx + (cx + (px - cx) * co) * k, hy + (cy + (py - cy) * co) * k)])
        o(vang, 0, 2, 76, 68)
        o(kem, d * 6, -15, 52, 34)                           # mõm
        for m in (-1, 1):
            x, y = d * 6 + m * 16, 8
            o((1, .5, .5, .55), d * 4 + m * 27, -8, 15, 9)   # má hồng
            o(kem, x, y + 16, 11, 7)                         # chấm lông mày
            if kieu == "quay":
                l(den, [x - 7, y, x, y - 4, x + 7, y], 1.6)
            else:
                o(den, x, y, 15, 17)
                o((1, 1, 1), x + d * 2 + 2, y + 4, 6, 6)
                o((1, 1, 1), x + d * 2 - 3, y - 4, 3, 3)
            if kieu in ("duoi", "can"):
                l(den, [x - m * 9, y + 10, x + m * 8, y + 17], 2)
        if kieu in ("duoi", "can"):
            o((.45, .08, .08), d * 8, -23, 22, 17)
            for m in (-1, 1):
                o((1, 1, 1), d * 8 + m * 6, -17, 5, 7)
        elif kieu != "quay":
            o((1, .45, .52), d * 9, -26, 13, 17)             # lè lưỡi
        o(den, d * 10, -8, 16, 11)
        o((1, 1, 1, .7), d * 10 - 3, -6, 5, 3)
        l(den, [d * 10 - 9, -18, d * 10, -14, d * 10 + 9, -18], 1.4)

    def bao_cho(self):
        """Khung báo Cậu Vàng luôn hiện, kể cả khi chó ở ngoài màn hình."""
        chu, mau = {"quay": ("đang ngủ gật - ĐI ĐI!", (.15, .55, .2)), "nghi": ("sắp ngoảnh lại...", (.9, .55, .05)),
                    "nhin": ("ĐANG NHÌN - ĐỨNG YÊN!", (.85, .08, .08))}.get(self.pha, ("đang rượt bạn!", (.85, .08, .08)))
        self.box((1, .9, .55), 396, 596, 488, 76, 24)
        self.box(mau, 400, 600, 480, 68, 21)
        self.dau_cho(446, 630, 0, self.pha, .68)
        self.text("Cậu Vàng", 660, 650, 20, (1, .92, .5))
        self.text(chu, 660, 619, 24)

    def ve_cho(self):
        """Chó quay mặt sang trái là đang nhìn mình."""
        x = self.cho_x - self.cam() + W / 2
        chay = self.pha in ("duoi", "can")
        d = -1 if chay or self.pha == "nhin" else 1
        nhun = abs(math.sin(self.clock * 18)) * 14 if chay else 0
        y = 165 + nhun
        vang, dam, kem = (1, .76, .3), (.82, .5, .16), (1, .94, .78)
        self.oval((0, 0, 0, .25), x - 62, 156, 124, 18)
        vay = math.sin(self.clock * (3 if self.pha == "quay" else 10)) * 7
        duoi = [x - d * 42, y + 48, x - d * 70, y + 66, x - d * 72 + vay, y + 92, x - d * 54 + vay, y + 96]
        self.line(vang, duoi, 9)                             # đuôi cuộn vẫy
        self.oval(kem, duoi[-2] - 9, duoi[-1] - 9, 18, 18)
        for dx, c in ((-36, dam), (20, dam), (-20, vang), (36, vang)):
            b = math.sin(self.clock * 18 + dx) * 12 if chay else 0
            self.line(c, [x + dx, y + 36, x + dx + b, y + 8], 9)
            self.oval(kem, x + dx + b - 11, y - 4, 22, 17)   # bàn chân
        self.oval(vang, x - 56, y + 18, 112, 66)             # thân mũm mĩm
        self.oval(kem, x + d * 18 - 27, y + 22, 54, 38)      # bụng
        hx, hy = x + d * 42, y + 80 + (math.sin(self.clock * 40) * 3 if self.pha == "nghi" else 0)
        self.box((.88, .14, .12), hx - 27, hy - 39, 54, 13, 6)   # vòng cổ
        self.dau_cho(hx, hy, d, self.pha)
        self.oval((1, .85, .25), hx + d * 6 - 8, hy - 48, 16, 16)  # lục lạc
        chu = {"quay": "z z z", "nghi": "?!", "nhin": "ĐỨNG YÊN!"}.get(self.pha, "GÂU GÂU!")
        mau = (.2, .55, .2) if self.pha == "quay" else (.95, .6, .1) if self.pha == "nghi" else (.85, .1, .08)
        self.box(mau, x - 80, y + 140, 160, 40, 16)
        self.text(chu, x, y + 160, 22)


TIEM_XE, TIEM_CAM = 3900, 4400
XE = {"xedap": ("Xe đạp cổ", 800000, 1.6, (.12, .3, .24)),
      "honda67": ("Honda 67", 8000000, 2.4, (.72, .08, .08)),
      "dream": ("Honda Dream", 15000000, 2.9, (.36, .08, .2))}


class Tiem:
    """Cô Ba, tiệm xe, tiệm cầm đồ, balo và phương tiện."""
    di_xe, tab, trang = None, 0, 0

    def nut_ui(self, x, y, w, h, chu, ham, sang=False, size=21):
        self.box((.95, .72, .25) if sang else (.62, .42, .22), x, y, w, h, 12)
        self.text(chu, x + w / 2, y + h / 2, size, (.2, .08, .02) if sang else (1, 1, 1))
        self.ui.append((x, y, w, h, ham))

    def lat_chon(self, c):
        i = next((i for i, v in enumerate(self.chon) if v is c), None)
        self.chon.append(c) if i is None else self.chon.pop(i)

    def chon_het(self):
        self.chon = [] if len(self.chon) == len(self.bag) else list(self.bag)

    def ban_chon(self):
        if not self.chon:
            self.say("Cô Ba: Con chạm vào món muốn bán đã")
            return
        tong = sum(c["gia"] for c in self.chon)
        for c in self.chon:
            self.bag.remove(c)
            if c is self.hold:
                self.hold = None
        self.money += tong
        self.say(f"Cô Ba mua {len(self.chon)} món: +{tien(tong)}")
        self.chon, self.trang = [], 0
        self.save()

    def mua(self, k):
        ten, gia = XE[k][:2]
        if k in self.xe:
            self.di_xe = k
        elif self.money < gia:
            self.say(f"Chưa đủ tiền mua {ten}")
            return
        else:
            self.money -= gia
            self.xe.append(k)
            self.di_xe = k
            self.say(f"Đã mua {ten}! Bấm ĐÓNG rồi chạy thử", 4)
        self.save()

    def cam_xe(self, k):
        gia = XE[k][1] * 6 // 10
        self.xe.remove(k)
        self.money += gia
        if self.di_xe == k:
            self.di_xe = None
        self.say(f"Đã bán {XE[k][0]}: +{tien(gia)}")
        self.save()

    def chon_xe(self, k):
        self.di_xe = None if self.di_xe == k else k
        self.save()

    def cam_ca(self, c):
        self.hold, self.mo_balo = None if c is self.hold else c, False

    def mo_tab(self, t):
        self.tab, self.trang = t, 0

    def luoi_do(self, chon, ham):
        so = max(1, (len(self.bag) + 9) // 10)
        self.trang %= so
        for i, c in enumerate(self.bag[::-1][self.trang * 10:][:10]):
            self.nut_ui(305 + i % 2 * 338, 448 - i // 2 * 52, 332, 46,
                        f"{c['ten']} {c['kg']}kg - {tien(c['gia'])}", lambda c=c: ham(c), chon(c), 17)
        if so > 1:
            self.nut_ui(840, 508, 135, 34, f"Trang {self.trang + 1}/{so} >",
                        lambda: setattr(self, "trang", self.trang + 1), size=17)

    def the_xe(self, ds, chu, ham):
        for i, k in enumerate(ds):
            x = 305 + i * 228
            self.box((1, .93, .75), x, 235, 214, 250, 16)
            self.ve_xe(k, x + 107, 370, 1, 0)
            self.text(XE[k][0], x + 107, 455, 22, (.3, .1, .05))
            self.text(tien(XE[k][1]), x + 107, 330, 19, (.1, .4, .15))
            self.nut_ui(x + 17, 250, 180, 48, chu(k), lambda k=k: ham(k), k == self.di_xe, 17)

    def draw_bang(self):
        self.ui = []
        if not (self.mo_balo or self.state in ("noi", "xe", "cam", "be", "rau")):
            return
        self.box((.95, .76, .3), 286, 166, 708, 440, 22)
        self.box((.35, .2, .1), 292, 172, 696, 428, 18)
        vang = (1, .9, .5)
        if self.mo_balo:
            self.nut_ui(305, 548, 330, 42, "ĐỒ TRONG BALO", lambda: self.mo_tab(0), self.tab == 0)
            self.nut_ui(645, 548, 330, 42, "PHƯƠNG TIỆN", lambda: self.mo_tab(1), self.tab == 1)
            if self.tab == 0:
                self.luoi_do(lambda c: c is self.hold, self.cam_ca)
                self.text(f"{len(self.bag)} món - {tien(sum(c['gia'] for c in self.bag))}", W / 2, 200, 22, vang)
            elif self.xe:
                self.the_xe(self.xe, lambda k: "CẤT XE" if k == self.di_xe else "LÊN XE", self.chon_xe)
            else:
                self.text("Chưa có xe. Ghé Tiệm Xe ở cuối làng nhé!", W / 2, 370, 24)
        elif self.state == "noi":
            self.text("Cô Ba: Con muốn bán món nào?", W / 2, 575, 26, vang)
            self.luoi_do(lambda c: any(v is c for v in self.chon), self.lat_chon)
            self.nut_ui(305, 182, 250, 50, "CHỌN / BỎ TẤT CẢ", self.chon_het)
            tong = sum(c["gia"] for c in self.chon)
            self.nut_ui(565, 182, 410, 50, f"BÁN {len(self.chon)} MÓN - {tien(tong)}", self.ban_chon, bool(self.chon))
        elif self.state == "xe":
            self.text("TIỆM XE CHÚ TƯ - xe cũ còn ngon!", W / 2, 565, 28, vang)
            self.the_xe(list(XE), lambda k: "LÊN XE" if k in self.xe else "MUA", self.mua)
        else:
            self.text("CẦM ĐỒ BÀ NĂM - thu lại 60% giá", W / 2, 565, 28, vang)
            if self.xe:
                self.the_xe(self.xe, lambda k: "BÁN " + tien(XE[k][1] * 6 // 10), self.cam_xe)
            else:
                self.text("Con chưa có chiếc xe nào để bán", W / 2, 370, 24)

    def ve_xe(self, k, x, y, d, quay):
        mau, den, bac = XE[k][3], (.08, .06, .06), (.8, .82, .85)

        def l(c, w, *p):
            self.line(c, [x + v * d if i % 2 == 0 else y + v for i, v in enumerate(p)], w)

        for wx in (-48, 48):
            Color(*den)
            Line(circle=(x + wx * d, y, 24), width=2 if k == "xedap" else 5)
            for i in range(3):
                g = -quay * d + i * 1.047
                c, v = math.cos(g) * 21, math.sin(g) * 21
                l(bac, 1, wx - c, -v, wx + c, v)
        if k == "xedap":
            l(mau, 3, -48, 0, -8, 0, 26, 36, -22, 36, -48, 0)
            l(mau, 3, -8, 0, -24, 46)
            l(mau, 3, 48, 0, 24, 52, 14, 58)
            l(den, 6, -34, 48, -14, 48)
            l(bac, 2, -66, 28, -34, 28)
        else:
            l(bac, 7, -54, -10, -6, -6)                      # ống pô
            l((.5, .52, .56), 17, -10, 5, 8, 5)              # máy
            l(mau, 15, -44, 25, -6, 24, 8, 34, 30, 40)
            l(den, 11, -46, 40, -4, 40)                      # yên
            l(bac, 5, 48, 0, 30, 52, 18, 60)
            self.oval((1, .92, .55), x + 34 * d - 9, y + 40, 18, 18)
            if k == "dream":
                l(mau, 13, 24, 44, 34, 16, 20, 2)            # yếm
                l((.95, .8, .4), 2, -40, 25, -8, 25)
            else:
                self.oval(mau, x + 6 * d - 20, y + 28, 40, 24)   # bình xăng 67
                l(bac, 3, 0, 42, 16, 42)

    def paint_tiem(self):
        for x, ten, mau in ((TIEM_XE, "TIỆM XE CHÚ TƯ", (.12, .38, .6)), (TIEM_CAM, "CẦM ĐỒ BÀ NĂM", (.55, .12, .4))):
            self.box((.98, .86, .58), x - 160, 215, 320, 180)
            self.box((.3, .16, .08), x - 140, 215, 280, 140)
            self.box((.45, .42, .4), x - 172, 205, 344, 18, 6)
            for k in range(8):
                c = mau if k % 2 == 0 else (1, .95, .85)
                self.box(c, x - 172 + k * 43, 360, 43, 34)
                self.oval(c, x - 172 + k * 43, 345, 43, 30)
            self.box((.95, .76, .3), x - 130, 398, 260, 50, 12)
            self.box(mau, x - 124, 403, 248, 40, 9)
            self.text(ten, x, 423, 22, (1, .95, .6))
        self.ve_xe("honda67", TIEM_XE - 70, 250, 1, .4)
        self.ve_xe("xedap", TIEM_XE + 75, 250, -1, 0)
        for i in range(12):                                   # kệ đồ cầm
            x, y = TIEM_CAM - 120 + i % 4 * 70, 232 + i // 4 * 40
            self.box((.7, .5, .25), x - 8, y - 4, 56, 5)
            self.oval(((.95, .75, .2), (.4, .7, .9), (.85, .3, .3))[i % 3], x + 6, y, 26, 26)

    def draw_pho(self, goc):
        t = self.clock
        for x, k in ((TIEM_XE, 2), (TIEM_CAM, 5)):
            sx = goc + x
            self.nguoi(k, sx + 5, 190)
            for i in range(11):                               # cờ dây phấp phới
                fx, fy = sx - 180 + i * 36, 488 - math.sin(i / 10 * math.pi) * 22
                c = ((.95, .25, .2), (1, .82, .2), (.2, .65, .85))[i % 3]
                self.tri(c, fx, fy, fx + 24, fy, fx + 12 + math.sin(t * 4 + i) * 6, fy - 26)
                self.line((.3, .2, .1), [fx - 6, fy, fx + 30, fy], 1)
        for k, (xe, v) in enumerate((("xedap", 90), ("dream", 170))):   # người đi đường
            x = (t * v + k * 2000) % (CHU_KY + 600) - 300
            self.stamp(self.dan[1 + k * 2], goc + x - 60, 222, 120, 172)
            self.ve_xe(xe, goc + x, 210, 1, t * v / 24)
        for i in range(14):                                   # lá rơi
            p = (t * .12 + i * .137) % 1
            x = (i * 263 + t * 25 + math.sin(t * 2 + i) * 30) % W
            self.oval((.55, .75, .2) if i % 2 else (.95, .7, .2), x, 620 - p * 440, 12, 7)
        self.buom(goc + 1400)


DO_CAU = {"can": ("Cần câu", ("Cần tre", "Cần trúc", "Cần carbon", "Cần rồng vàng"), (100000, 500000, 2000000), "Thanh kéo rộng hơn, cá khó sổng"),
          "moi_cau": ("Mồi câu", ("Cơm nguội", "Trùn đất", "Trứng kiến", "Mồi gia truyền"), (50000, 300000, 1200000), "Cá hiếm dễ cắn câu hơn")}
# tên, giá hạt, số ngày, giá bán, màu
RAU = (("Rau muống", 5000, 1, 20000, (.25, .65, .25)), ("Cà chua", 15000, 2, 60000, (.9, .2, .15)),
       ("Dưa hấu", 30000, 3, 150000, (.1, .45, .2)))


class Them:
    """Đồ câu, nhiệm vụ Cô Ba, giường ngủ, bể cá, vườn rau."""
    can, moi_cau, nv_ngay, o_dat = 0, 0, 0, 0

    def nang_cap(self, k):
        cap = getattr(self, k)
        if cap >= 3:
            return
        gia = DO_CAU[k][2][cap]
        if self.money < gia:
            self.say("Chưa đủ tiền nâng cấp")
            return
        self.money -= gia
        setattr(self, k, cap + 1)
        self.say(f"Đã có {DO_CAU[k][1][cap + 1]}!")
        self.save()

    def don_hang(self):
        """3 đơn mỗi ngày, cùng một ngày thì không đổi."""
        if self.nv_ngay != self.ngay:
            self.nv_ngay, self.nv_xong = self.ngay, []
        r = random.Random(self.ngay)
        ds = [r.choice([c for c in CA if c[1] == h]) for h in ("Thường", "Khá", "Hiếm")]
        return [(c[0], int(c[3] * (c[4] + c[5]) / 2 // 1000 * 1000) + thuong) for c, thuong in zip(ds, (30000, 80000, 250000))]

    def giao(self, i):
        ten, tra = self.don_hang()[i]
        co = [c for c in self.bag if c["ten"] == ten]
        if i in self.nv_xong or not co:
            self.say("Cô Ba: Đơn này xong rồi" if i in self.nv_xong else f"Cô Ba: Con chưa có {ten}")
            return
        c = min(co, key=lambda c: c["gia"])
        self.bag.remove(c)
        if c is self.hold:
            self.hold = None
        self.money += tra
        self.nv_xong.append(i)
        self.say(f"Giao {ten}: +{tien(tra)}")
        self.save()

    def tha_ca(self, c):
        if len(self.be) >= 6:
            self.say("Bể đầy rồi (tối đa 6 con)")
            return
        self.bag.remove(c)
        if c is self.hold:
            self.hold = None
        self.be.append(c)
        self.save()

    def vot_ca(self, i):
        self.bag.append(self.be.pop(i))
        self.save()

    def trong_rau(self, k):
        ten, gia = RAU[k][:2]
        if self.money < gia:
            self.say("Chưa đủ tiền mua hạt giống")
            return
        self.money -= gia
        self.dat[self.o_dat] = [k, self.ngay]
        self.state = "di"
        self.say(f"Đã gieo {ten}")
        self.save()

    def cham_o(self, i):
        o = self.dat[i]
        if o is None:
            self.o_dat, self.state = i, "rau"
            return
        ten, _, ngay, gia, _ = RAU[o[0]]
        con = o[1] + ngay - self.ngay
        if con > 0:
            self.say(f"{ten}: còn {con} ngày nữa. Ngủ để qua ngày!")
            return
        self.bag.append({"ten": ten, "hiem": "Nông sản", "kg": round(random.uniform(.5, 2), 2), "gia": gia, "db": ""})
        self.dat[i] = None
        self.say(f"Thu hoạch {ten}!")
        self.save()

    def cho_dung(self):
        x = self.x_nv
        if x < 240: return "RA NGOÀI"
        if 290 <= x <= 500: return "ĐI NGỦ"
        if 580 <= x <= 860: return "BỂ CÁ"
        if 1480 <= x <= 2120: return "LÀM VƯỜN"
        return "TƯƠNG TÁC"

    def o_gan(self):
        return min(3, max(0, round((self.x_nv - 1560) / 160)))

    def trong_nha(self):
        viec = self.cho_dung()
        if viec == "RA NGOÀI":
            self.ra_ngoai()
        elif viec == "ĐI NGỦ":
            if 6 <= self.gio_game() < 18:
                self.say("Trời còn sáng, sau 18:00 mới ngủ được")
                return
            self.loc = max(0, self.loc - (NGAY - self.gio))
            self.gio, self.ngay, self.chao_t = 0, self.ngay + 1, 5
            self.save()
        elif viec == "BỂ CÁ":
            self.state, self.trang = "be", 0
        elif viec == "LÀM VƯỜN":
            self.cham_o(self.o_gan())
        else:
            self.say("Đi hết nhà về bên phải là ra vườn rau")

    def tab_cho(self):
        for i, chu in enumerate(("BÁN HÀNG", "ĐỒ CÂU", "NHIỆM VỤ")):
            self.nut_ui(305 + i * 227, 548, 216, 42, chu, lambda i=i: self.mo_tab(i), self.tab == i)

    def draw_bang(self):
        cho = self.state == "noi" and not self.mo_balo
        if cho and self.tab == 0:
            super().draw_bang()
            self.box((.35, .2, .1), 300, 545, 680, 50)
            self.tab_cho()
            return
        if not (cho or (self.state in ("be", "rau") and not self.mo_balo)):
            super().draw_bang()
            return
        self.ui = []
        vang = (1, .9, .5)
        self.box((.95, .76, .3), 286, 166, 708, 440, 22)
        self.box((.35, .2, .1), 292, 172, 696, 428, 18)
        if cho:
            self.tab_cho()
        if cho and self.tab == 1:
            for i, (k, (loai, ten, gia, mo_ta)) in enumerate(DO_CAU.items()):
                y, cap = 390 - i * 160, getattr(self, k)
                self.box((1, .93, .75), 305, y, 670, 140, 16)
                self.text(f"{loai}: {ten[cap]}", 325, y + 108, 26, (.3, .1, .05), False)
                self.text(mo_ta, 325, y + 72, 18, (.4, .25, .1), False)
                for n in range(3):
                    self.oval((.95, .65, .1) if n < cap else (.7, .62, .5), 325 + n * 34, y + 20, 26, 26)
                self.nut_ui(720, y + 25, 235, 56, "TỐI ĐA" if cap == 3 else f"MUA {ten[cap + 1]}\n{tien(gia[cap])}",
                            lambda k=k: self.nang_cap(k), cap < 3 and self.money >= gia[min(cap, 2)], 17)
        elif cho:
            for i, (ten, tra) in enumerate(self.don_hang()):
                y, xong = 425 - i * 100, i in self.nv_xong
                self.box((.75, .9, .65) if xong else (1, .93, .75), 305, y, 670, 88, 16)
                self.draw_fish(385, y + 44, 100, ten, 1)
                self.text(f"Cần 1 {ten}", 460, y + 58, 23, (.3, .1, .05), False)
                self.text(f"Thưởng {tien(tra)}", 460, y + 27, 19, (.1, .4, .15), False)
                self.nut_ui(810, y + 18, 150, 52, "XONG" if xong else "GIAO", lambda i=i: self.giao(i),
                            not xong and any(c["ten"] == ten for c in self.bag), 20)
            self.text("Đơn mới mỗi ngày. Giao con rẻ nhất cùng loại.", W / 2, 195, 19, vang)
        elif self.state == "be":
            self.text(f"BỂ CÁ {len(self.be)}/6 - chạm để thả vào hoặc vớt ra", W / 2, 578, 23, vang)
            for i, c in enumerate(self.be):
                self.nut_ui(305 + i % 3 * 226, 500 - i // 3 * 50, 218, 44, f"Vớt {c['ten']}", lambda i=i: self.vot_ca(i), True, 17)
            hiem = [c for c in self.bag if c["hiem"] in ("Hiếm", "Sử thi", "Huyền thoại", "Thần thoại")]
            so = max(1, (len(hiem) + 7) // 8)
            self.trang %= so
            for i, c in enumerate(hiem[self.trang * 8:][:8]):
                self.nut_ui(305 + i % 2 * 338, 370 - i // 2 * 52, 332, 46, f"Thả {c['ten']} {c['kg']}kg", lambda c=c: self.tha_ca(c), size=17)
            if so > 1:
                self.nut_ui(565, 178, 150, 34, f"Trang {self.trang + 1}/{so} >", lambda: setattr(self, "trang", self.trang + 1), size=17)
            if not hiem:
                self.text("Câu được cá Hiếm trở lên thì thả vào đây nhé", W / 2, 300, 21)
        else:
            self.text("CHỌN HẠT GIỐNG", W / 2, 565, 28, vang)
            for k, (ten, gia, ngay, ban, mau) in enumerate(RAU):
                x = 305 + k * 228
                self.box((1, .93, .75), x, 235, 214, 270, 16)
                self.oval(mau, x + 67, 390, 80, 80)
                self.oval((1, 1, 1, .35), x + 82, 438, 24, 16)
                self.text(ten, x + 107, 365, 22, (.3, .1, .05))
                self.text(f"{ngay} ngày - bán {tien(ban)}", x + 107, 328, 15, (.1, .4, .15))
                self.nut_ui(x + 17, 250, 180, 48, f"GIEO {tien(gia)}", lambda k=k: self.trong_rau(k), self.money >= gia, 16)

    def draw_vuon(self):
        if self.trong != "nha_minh":
            super().draw_vuon()
            return
        h = self.gio_game()
        dem = h >= 18 or h < 6
        PushMatrix()
        Translate(W / 2 - self.cam(), 0, 0)
        trai = self.cam() - W / 2                    # chỉ vẽ nửa đang nhìn thấy
        if trai + W > 1280:
            self.ve_vuon_sau(dem)
        if trai < 1280:
            self.ve_trong_nha(dem)
        PopMatrix()

    # ---------- nhà mình: phần đứng yên được nướng sẵn thành ảnh ----------
    def paint_nha(self, dem):
        go, go2, go3 = (.25, .12, .05), (.46, .24, .1), (.66, .41, .2)
        vang, do = (.95, .76, .32), (.7, .1, .07)
        self.grad("voi", (.9, .74, .46), (.98, .89, .65), 0, 250, 1280, 470)     # tường vôi vàng
        for i in range(60):                                                      # vệt vôi cũ
            self.oval((.7, .5, .25, .08), i * 211 % 1250, 300 + i * 97 % 280, 30 + i % 4 * 14, 12 + i % 3 * 6)
        # nền gạch tàu, hẹp dần về phía tường
        self.box((.5, .22, .13), 0, 0, 1280, 250)
        ys = (0, 75, 135, 182, 220, 250)
        for r in range(5):
            y0, y1 = ys[r], ys[r + 1]
            k0, k1 = 1 - y0 / 600, 1 - y1 / 600
            for c in range(-9, 9):
                a, b = c * 130, (c + 1) * 130
                mau = (.72, .34, .2) if (r + c) % 2 else (.66, .29, .17)
                self.poly(mau, [(640 + a * k0 + 2, y0 + 2), (640 + b * k0 - 2, y0 + 2),
                                (640 + b * k1 - 2, y1 - 1), (640 + a * k1 + 2, y1 - 1)])
        self.box((.35, .17, .09), 0, 246, 1280, 14)
        # mái ngói, rui mè nhìn từ trong
        self.box((.42, .17, .1), 0, 628, 1280, 92)
        for y in (650, 678, 706):
            for x in range(-10, 1290, 34):
                self.oval((.55, .24, .14), x + (y // 28 % 2) * 17, y - 12, 34, 24)
        for x in range(40, 1280, 110):
            self.box(go2, x, 628, 14, 92)
        self.box(go, 0, 610, 1280, 26)
        self.box(go3, 0, 614, 1280, 4)
        for x in (0, 236, 540, 884, 1122):                                       # cột gỗ, chân đá
            self.box(go, x, 250, 24, 362)
            self.box(go3, x + 6, 250, 5, 362)
            self.box((.62, .6, .55), x - 5, 232, 34, 24, 8)
        # cửa trước hai cánh, câu đối
        self.box(go, 52, 185, 146, 320, 8)
        for x in (60, 127):
            self.box(go2, x, 192, 63, 300, 4)
            for y, h in ((208, 110), (335, 140)):
                self.box(go, x + 8, y, 47, h, 6)
                self.box(go3, x + 12, y + 4, 39, h - 8, 4)
        for x in (113, 133):
            self.oval(vang, x, 318, 14, 14)
        for x, chu in ((28, "PHÚC\nLỘC\nĐẦY\nNHÀ"), (202, "AN\nKHANG\nVẠN\nSỰ")):
            self.box(do, x, 335, 32, 165, 4)
            self.text(chu, x + 16, 417, 10, vang)
        self.box(do, 80, 520, 90, 42, 6)
        self.text("NHÀ TÔI", 125, 541, 18, vang)
        # nón lá treo tường
        self.line(go, [235, 560, 262, 535], 1.5)
        self.tri((.9, .8, .52), 212, 470, 312, 470, 262, 535)
        for d in (16, 32, 48):
            self.line((.68, .55, .3), [212 + d * .77, 470 + d, 312 - d * .77, 470 + d], 1)
        # cửa sổ song gỗ
        self.box(go, 320, 392, 180, 165, 8)
        self.grad("sodem" if dem else "songay", (.16, .2, .42) if dem else (.82, .93, .98),
                  (.03, .05, .17) if dem else (.42, .7, .97), 332, 404, 156, 141)
        self.oval((.98, .96, .8) if dem else (1, .85, .3), 434, 492, 34, 34)
        for x in (352, 388, 470):                                                # tàu chuối ngoài cửa
            self.oval((.08, .2, .15) if dem else (.25, .55, .22), x - 30, 395, 64, 44 + x % 3 * 16)
        for x in range(360, 488, 31):
            self.box(go2, x, 404, 7, 141)
        for x in (290, 500):                                                     # cánh cửa mở
            self.box(go2, x, 392, 30, 165, 3)
            for y in range(404, 545, 18):
                self.box(go, x + 4, y, 22, 6)
        # giường tre, chiếu, mùng vén
        self.line((.9, .92, .95, .8), [285, 372, 505, 372], 2)
        for x, d in ((285, 1), (505, -1)):
            self.line(go3, [x, 182, x, 376], 9)
            self.poly((.95, .97, 1, .55), [(x, 372), (x + d * 46, 372), (x + d * 12, 285), (x + d * 30, 240), (x, 240)])
            self.box((.85, .35, .4), x - 3, 281, 24 if d == 1 else 6, 8, 3)
        self.box(go2, 285, 214, 222, 24, 5)
        for x in (290, 488):
            self.box(go, x, 178, 14, 40)
        self.box((.86, .76, .44), 292, 236, 208, 14, 4)                          # chiếu cói
        for x in range(300, 496, 14):
            self.line((.65, .25, .2, .7), [x, 237, x, 249], 1)
        self.box((.95, .93, .86), 298, 249, 58, 24, 10)                          # gối
        self.box((.14, .4, .46), 368, 248, 128, 30, 12)                          # mền hoa
        for x in range(384, 490, 26):
            self.oval((.95, .62, .66), x - 7, 255, 14, 14)
            self.oval(vang, x - 3, 259, 6, 6)
        # hoành phi và bể cá trên tủ gỗ
        self.box(vang, 610, 540, 220, 56, 8)
        self.box(do, 617, 546, 206, 44, 5)
        self.text("ĐỨC LƯU QUANG", 720, 568, 20, vang)
        self.box(go, 572, 180, 296, 100, 8)
        for x in (586, 724):
            self.box(go2, x, 192, 130, 74, 6)
            self.box(go3, x + 12, 204, 106, 50, 6)
            self.oval(vang, x + 59, 223, 12, 12)
        self.box(go, 566, 276, 308, 232, 12)
        self.grad("nuoc", (.03, .27, .43), (.36, .79, .86), 578, 288, 284, 208)
        self.box((.86, .73, .47), 578, 288, 284, 24)
        for i in range(11):
            self.oval((.55, .55, .6) if i % 2 else (.76, .65, .54), 584 + i * 25, 297 + i % 3 * 4, 22, 13)
        for x, c in ((612, (.95, .4, .45)), (826, (.95, .6, .2))):
            for d in (-18, 0, 18):
                self.line(c, [x, 305, x + d, 335, x + d * 1.5, 352], 5)
        self.box(vang, 562, 504, 316, 12, 6)
        # bàn thờ gia tiên
        self.box(go, 930, 490, 170, 110, 6)
        self.box(do, 938, 498, 154, 94, 4)
        self.text("TỔ TIÊN", 1015, 570, 18, vang)
        self.box(vang, 988, 505, 54, 48, 3)
        self.box((.9, .86, .76), 993, 509, 44, 40)
        self.oval(go2, 1004, 526, 22, 22)
        self.poly(go2, [(1000, 510), (1030, 510), (1022, 528), (1008, 528)])
        for x, chu in ((912, "ƠN\nCHA\nNHƯ\nNÚI"), (1118, "NGHĨA\nMẸ\nNHƯ\nSÔNG")):
            self.box(do, x - 17, 400, 34, 180, 4)
            self.text(chu, x, 490, 10, vang)
        self.box(go, 918, 370, 194, 18, 4)                                       # mặt tủ thờ
        self.box(go2, 928, 190, 174, 182)
        for x in (938, 1020):
            self.box(go, x, 205, 72, 150, 6)
            self.oval(vang, x + 20, 262, 32, 32)
            self.oval(go, x + 26, 268, 20, 20)
        for x in (928, 1088):
            self.box(go, x, 180, 14, 20)
        self.box((.75, .58, .22), 996, 388, 38, 28, 8)                           # lư hương
        for x in (1005, 1015, 1025):
            self.line((.6, .2, .1), [x, 414, x, 448], 2)
            self.oval((1, .5, .1), x - 3, 446, 6, 6)
        for x in (950, 1080):                                                    # đèn thờ
            self.box((.75, .58, .22), x - 7, 388, 14, 30, 4)
            self.oval((1, .72, .2), x - 6, 418, 12, 20)
        self.oval((.7, .5, .3), 1040, 388, 46, 14)                               # mâm quả
        for x, y, c in ((1042, 396, (1, .6, .1)), (1058, 396, (.3, .6, .2)), (1070, 397, (.9, .2, .15)), (1054, 409, (1, .82, .2))):
            self.oval(c, x, y, 17, 17)
        # lu nước, gáo dừa
        self.oval((.45, .22, .12), 872, 180, 50, 72)
        self.oval((.3, .14, .08), 880, 236, 34, 14)
        self.line(go3, [896, 243, 920, 266], 4)
        # cửa sau ra vườn
        self.box(go, 1152, 180, 128, 330, 8)
        self.grad("vuondem" if dem else "vuonngay", (.2, .36, .2), (.1, .15, .35) if dem else (.65, .87, 1),
                  1166, 180, 114, 316)
        for i in range(7):
            self.oval((.1, .26, .16) if dem else (.28, .6, .24), 1172 + i * 31 % 80, 250 + i * 19 % 60, 40, 22)
        self.box(go2, 1150, 180, 22, 316, 3)
        self.text("RA VƯỜN >", 1216, 540, 19, go)

    def paint_sau(self, dem):
        PushMatrix()
        Translate(-1280, 0, 0)
        self.grad("troi_dem" if dem else "troi_ngay", (.18, .22, .42) if dem else (.98, .9, .75),
                  (.02, .04, .14) if dem else (.35, .66, .95), 1280, 250, 1280, 470)
        self.oval((.98, .96, .8) if dem else (1, .86, .3), 2300, 560, 75, 75)
        for i in range(30 if dem else 0):
            self.oval((1, 1, 1, .8), 1300 + i * 197 % 1240, 430 + i * 73 % 260, 4, 4)
        for i in range(5):
            self.oval((.34, .57, .45), 1180 + i * 300, 150, 420, 250 + i % 2 * 50)
        for i in range(14):                                  # lũy tre
            x = 1310 + i * 95
            self.line((.3, .48, .16), [x, 290, x + i % 3 * 6 - 6, 455 + i * 37 % 60], 5)
            for k in range(5):
                self.oval((.3, .58 + k % 2 * .08, .2), x - 45 + k * 17, 430 + i * 37 % 60 + k * 31 % 40, 48, 16)
        self.box((.42, .68, .26), 1280, 0, 1280, 300)        # cỏ
        for i in range(90):
            x, y = 1290 + i * 137 % 1260, 10 + i * 53 % 270
            self.line((.3, .55, .18), [x - 5, y + 9, x, y, x + 5, y + 11], 1.2)
        for x in range(1290, 2560, 46):                      # hàng rào tre
            self.box((.78, .6, .28), x, 270, 13, 85, 6)
        for y in (295, 330):
            self.box((.62, .45, .2), 1280, y, 1280, 8)
        for i in range(9):                                   # đường đá
            self.oval((.75, .72, .65), 1290 + i * 95, 95 + i % 2 * 12, 72, 30)
        for i in range(24):                                  # hoa
            x, y = 1300 + i * 53, 252 + i * 29 % 30
            self.line((.2, .48, .18), [x, y - 14, x, y + 8], 2)
            c = ((1, .45, .55), (1, .85, .2), (1, 1, 1), (.75, .5, .95))[i % 4]
            for dx, dy in ((-6, 0), (6, 0), (0, 6), (0, -6)):
                self.oval(c, x + dx - 5, y + 8 + dy - 5, 10, 10)
            self.oval((1, .7, .1), x - 4, y + 4, 8, 8)
        self.text("VƯỜN RAU NHÀ MÌNH", 1800, 390, 24, (1, .95, .7))
        for i in range(4):                                   # luống đất
            x = 1560 + i * 160
            self.box((.55, .34, .16), x - 72, 158, 144, 62, 18)
            self.box((.3, .17, .08), x - 62, 172, 124, 48, 16)
        self.line((.45, .6, .25), [1345, 230, 1352, 430], 18)    # cây chuối
        for dx, dy in ((-75, 20), (-55, 75), (15, 90), (70, 50), (75, -5)):
            x, y = 1352 + dx, 430 + dy
            self.line((.2, .55, .2), [1352, 430, (1352 + x) / 2, y + 18, x, y], 14)
        self.oval((.72, .68, .6), 2215, 120, 320, 140)           # ao sen
        self.oval((.22, .55, .7), 2232, 132, 286, 116)
        for i in range(5):
            x, y = 2260 + i * 49, 160 + i * 31 % 55
            self.oval((.2, .58, .28), x, y, 46, 20)
            if i % 2 == 0:
                for d in (-9, 0, 9):
                    self.oval((1, .6, .72), x + 15 + d, y + 9 + (d == 0) * 6, 13, 21)
        PopMatrix()

    # ---------- chỉ những thứ chuyển động mới vẽ lại mỗi khung hình ----------
    def ve_trong_nha(self, dem):
        t = self.clock
        self.stamp(self.nha_tex[dem], 0, 0, W, H)
        for i in range(4):                                   # rong
            x = 650 + i * 48
            self.line((.12, .6, .32), [x, 310, x + math.sin(t + i) * 9, 345, x + math.sin(t * 1.3 + i) * 14, 368 + i % 3 * 18], 4)
        for i, c in enumerate(self.be):
            q = t * (.35 + i * .04) + i * 1.9
            self.draw_fish(720 + math.sin(q) * 90, 340 + i * 26 + math.sin(t * 2 + i) * 5, 70, c["ten"], 1 if math.cos(q) > 0 else -1)
        if not self.be:
            self.text("Bể đang chờ cá hiếm...", 720, 450, 18, (1, 1, 1, .8))
        for i in range(6):
            q = (t * .25 + i / 6) % 1
            self.oval((1, 1, 1, .55), 600 + i * 47 % 250, 310 + q * 170, 7, 7)
        self.box((1, 1, 1, .12), 590, 300, 22, 185, 10)
        for k in range(3):                                   # khói nhang
            q = (t * .3 + k / 3) % 1
            self.oval((1, 1, 1, .4 * (1 - q)), 1012 + math.sin(q * 8 + k) * 10, 450 + q * 75, 6 + q * 12, 6 + q * 12)
        tho = math.sin(t * 2) * 2                            # mèo mướp ngủ
        cam, soc = (.92, .6, .25), (.68, .38, .12)
        self.line(cam, [590, 126, 560, 122, 552, 140 + math.sin(t) * 5], 9)
        self.oval((0, 0, 0, .18), 575, 108, 110, 22)
        self.oval(cam, 582, 114, 80, 44 + tho)
        for x in (604, 620, 636):
            self.line(soc, [x, 152 + tho, x - 4, 138], 4)
        self.oval(cam, 642, 116, 46, 40)
        for x in (648, 670):
            self.tri(cam, x, 148, x + 13, 150, x + 6, 168)
        for x in (652, 669):
            self.line((.2, .1, .05), [x, 136, x + 8, 136], 1.5)
        self.text("z", 700, 160 + (t * 12) % 24, 18, (1, 1, 1, .8))
        # lịch treo tường và đồng hồ quả lắc
        self.box((1, .97, .9), 224, 350, 44, 60, 3)
        self.box((.75, .1, .08), 224, 392, 44, 18, 3)
        self.text("NGÀY", 246, 401, 10)
        self.text(str(self.ngay), 246, 372, 24, (.2, .1, .05))
        self.box((.25, .12, .05), 532, 430, 34, 74, 8)
        self.oval((1, .95, .82), 533, 468, 32, 32)
        self.line((.2, .1, .05), [549, 494, 549, 484, 558, 480], 2)
        x = 549 + math.sin(t * 3) * 9
        self.line((.95, .76, .32), [549, 466, x, 442], 2)
        self.oval((.95, .76, .32), x - 6, 434, 12, 12)
        for x in (262, 862 if dem else 1138):                # đèn dầu
            y = 585
            a = (.1 if dem else .03) + math.sin(t * 9 + x) * .008
            for r in (80, 46):
                self.oval((1, .7, .25, a), x - r, y - r, r * 2, r * 2)
            self.line((.2, .1, .05), [x, 612, x, y + 18], 1.5)
            self.oval((.75, .58, .22), x - 15, y - 22, 30, 16)
            self.oval((1, .9, .65, .85), x - 11, y - 14, 22, 30)
            self.oval((1, .55, .1), x - 4, y - 8, 8, 15 + math.sin(t * 11 + x) * 2)

    def ve_vuon_sau(self, dem):
        t = self.clock
        self.stamp(self.sau_tex[dem], 1280, 0, W, H)
        for i in range(0 if dem else 4):                     # mây
            x = 1300 + (i * 330 + t * 14) % 1180
            for dx, dy, r in ((0, 0, 34), (32, 14, 42), (68, 0, 32)):
                self.oval((1, 1, 1, .9), x + dx - r / 2, 540 + i % 2 * 60 + dy, r * 1.5, r)
        for i, o in enumerate(self.dat):                     # luống đất
            x = 1560 + i * 160
            if o is None:
                self.text("đất trống", x, 196, 16, (.95, .85, .65))
                continue
            k, ngay_trong, ngay = o[0], o[1], RAU[o[0]][2]
            lon = min(1, (self.ngay - ngay_trong) / ngay)
            co = .45 + .55 * lon
            for j in (-1, 0, 1):
                bx, sw = x + j * 38, math.sin(t * 2 + i + j) * 4
                cao = (75 if k == 1 else 45) * co
                if k < 2:
                    self.line((.18, .45, .14), [bx, 195, bx + sw, 195 + cao], 3)
                for n in range(4):
                    ly = 195 + (cao * (n + 1) / 4 if k < 2 else n * 5)
                    lx = bx + sw * n / 4 + (-1) ** n * 11 * co
                    self.oval((.24, .66 + n % 2 * .08, .22), lx - 14 * co, ly - 6, 28 * co, 15 * co)
                if lon >= 1 and k == 1:
                    for dx, dy in ((-11, 30), (9, 48)):
                        self.oval((.92, .18, .12), bx + dx + sw - 8, 195 + dy, 17, 17)
                if lon >= 1 and k == 2:
                    self.oval((.1, .42, .18), bx - 21, 178, 42, 32)
                    for dx in (-9, 3):
                        self.line((.55, .8, .35), [bx + dx, 182, bx + dx + 5, 206], 2)
            if lon >= 1:
                self.text("THU HOẠCH!", x, 298 + math.sin(t * 4) * 5, 17, (1, 1, .4))
        if 1480 <= self.x_nv <= 2120:
            x, y = 1560 + self.o_gan() * 160, 140 + math.sin(t * 5) * 3
            self.tri((1, .85, .2), x - 14, y, x + 14, y, x, y + 17)
        for i in range(2):                                   # cá quẫy
            r = (t * .5 + i * .5) % 1
            Color(1, 1, 1, .6 * (1 - r))
            Line(ellipse=(2375 + i * 60 - r * 30, 190 - r * 11, r * 60, r * 22), width=1.2)
        for i in range(3):                                   # đàn gà
            x = 2130 + math.sin(t * .4 + i * 2.1) * 75
            d = 1 if math.cos(t * .4 + i * 2.1) > 0 else -1
            y = 62 + i * 22
            mo = max(0, math.sin(t * 3 + i * 2)) * 11
            c = ((1, .95, .85), (.85, .45, .15), (1, .82, .25))[i]
            for dx in (-6, 8):
                self.line((.9, .55, .1), [x + dx, y + 8, x + dx, y - 6], 2)
            self.oval(c, x - 22, y, 44, 32)
            self.oval(c, x + d * 18 - 11, y + 18 - mo, 22, 22)
            self.tri((.95, .6, .1), x + d * 27, y + 33 - mo, x + d * 27, y + 25 - mo, x + d * 37, y + 28 - mo)
            self.oval((.9, .15, .1), x + d * 18 - 5, y + 37 - mo, 10, 9)
            self.oval((0, 0, 0), x + d * 21 - 2, y + 30 - mo, 4, 4)
        if dem:
            self.box((.02, .04, .18, .42), 1280, 0, 1280, 720)
            for i in range(26):                              # đom đóm
                x = 1310 + i * 151 % 1220 + math.sin(t + i) * 30
                y = 120 + i * 67 % 330 + math.sin(t * 1.7 + i) * 20
                self.oval((.85, 1, .35, .22), x - 10, y - 10, 20, 20)
                self.oval((1, 1, .6), x - 3, y - 3, 6, 6)
        else:
            for i in range(4):                               # bướm
                x = 1500 + i * 260 + math.sin(t * .8 + i) * 90
                y = 370 + math.sin(t * 2.3 + i) * 40
                w = 5 + abs(math.sin(t * 12 + i)) * 11
                for d in (-w, 0):
                    self.oval((1, .65, .15) if i % 2 else (1, .5, .75), x + d, y, w, 17)
                self.line((.2, .1, .05), [x, y, x, y + 16], 2)


class Game(Them, Tiem, Vuon, Troi, NhaChoi, Widget):
    def __init__(self, save_path, **kw):
        super().__init__(**kw)
        self.save_path = save_path
        self.x_nv, self.money, self.bag = 300.0, 0, []
        self.xe, self.chon, self.ui = [], [], []
        self.be, self.dat, self.nv_xong = [], [None] * 4, []
        self.msg, self.msg_t = "Đi sang phải để tìm ao cá!", 4
        self.load()
        self.x_nv = min(max(self.x_nv, 50), CHU_KY - 50)
        self.state = "di"
        self.huong, self.t, self.walk = 1, 0.0, 0.0
        self.clock = 0.0
        self.held = {}            # ngón tay / phím đang giữ -> tên nút
        self.mo_balo = False
        self.moi, self.moi_t = None, 0   # cá vừa câu được
        self.hold = None           # con cá đang cầm
        self.cache = {}
        self.fbos = []
        self.bake_all()
        Window.bind(on_key_down=self.key_down, on_key_up=self.key_up, focus=self.mat_focus)
        Clock.schedule_interval(self.update, 1 / 60)

    # ---------- lưu game ----------
    def load(self):
        if os.path.exists(self.save_path):
            try:
                with open(self.save_path, encoding="utf-8") as f:
                    d = json.load(f)
                self.x_nv, self.money, self.bag = d["x"], d["money"], d["bag"]
                self.xe, self.di_xe = d.get("xe", []), d.get("di_xe")
                self.gio, self.ngay, self.loc = d.get("gio", 0), d.get("ngay", 1), d.get("loc", 0)
                self.ngay_cung = d.get("ngay_cung", 0)
                self.xoai_ngay, self.xoai_con = d.get("xoai", [0, TRAI_MOI_NGAY])
                self.can, self.moi_cau = d.get("can", 0), d.get("moi_cau", 0)
                self.nv_ngay, self.nv_xong = d.get("nv", [0, []])
                self.be, self.dat = d.get("be", []), d.get("dat", [None] * 4)
            except (ValueError, KeyError, TypeError, OSError):
                try:                  # giữ lại file hỏng để còn cứu
                    os.replace(self.save_path, self.save_path + ".hong")
                except OSError:
                    pass
                self.say("Không đọc được file lưu, đã giữ bản sao .hong", 8)

    def save(self):
        tam = self.save_path + ".tmp"
        with open(tam, "w", encoding="utf-8") as f:
            json.dump({"can": self.can, "moi_cau": self.moi_cau, "nv": [self.nv_ngay, self.nv_xong], "be": self.be, "dat": self.dat, "xe": self.xe, "di_xe": self.di_xe, "xoai": [self.xoai_ngay, self.xoai_con], "ngay_cung": self.ngay_cung, "gio": self.gio, "ngay": self.ngay, "loc": self.loc, "x": self.x_ngoai if self.trong else self.x_nv, "money": self.money + self.tien_cho, "bag": self.bag}, f,
                      ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tam, self.save_path)

    def say(self, text, secs=2.5):
        self.msg, self.msg_t = text, secs

    # ---------- điều khiển ----------
    def view(self):
        s = min(self.width / W, self.height / H)
        return s, (self.width - W * s) / 2, (self.height - H * s) / 2

    buttons = {
        "tuongtac": (1090, 30, 150, 120),
        "trai": (40, 30, 150, 120),
        "phai": (210, 30, 150, 120),
        "balo": (1130, 630, 120, 65),
    }

    def on_touch_down(self, touch):
        s, ox, oy = self.view()
        x, y = (touch.x - ox) / s, (touch.y - oy) / s
        name = next((n for n, (bx, by, bw, bh) in self.buttons.items()
                     if bx <= x <= bx + bw and by <= y <= by + bh), "manhinh")
        if self.state == "ban" and name != "tuongtac":
            for bx, by, bw, bh, viec, gt in getattr(self, "ui_ban", []):
                if bx <= x <= bx + bw and by <= y <= by + bh:
                    if viec == "nan":
                        self.nan[gt] = min(1, self.nan[gt] + .2)
                        self.keo_bai = (touch.uid, gt, y, self.nan[gt])
                    else:
                        self.bam_ban(viec, gt)
                    break
            return True
        if (self.mo_balo or self.state in ("noi", "xe", "cam", "be", "rau")) and name not in ("balo", "tuongtac"):
            for bx, by, bw, bh, ham in self.ui:
                if bx <= x <= bx + bw and by <= y <= by + bh:
                    ham()
                    break
            return True
        if self.state == "cho" and not self.mo_balo:
            sx, sy = self.shake
            if math.hypot(x - sx, y - sy) < 60:
                self.wait -= 0.7
                self.new_shake()
                return True
        self.press(touch.uid, name)
        return True

    def on_touch_move(self, touch):
        if self.keo_bai and self.keo_bai[0] == touch.uid:
            _, i, y0, p0 = self.keo_bai
            s, ox, oy = self.view()
            self.nan[i] = min(1, max(self.nan[i], p0 + ((touch.y - oy) / s - y0) / 110))
        return True

    def on_touch_up(self, touch):
        if self.keo_bai and self.keo_bai[0] == touch.uid:
            i = self.keo_bai[1]
            if self.nan[i] > .75:
                self.nan[i] = 1
            self.keo_bai = None
        self.release(touch.uid)
        return True

    KEYS = {97: "trai", 276: "trai", 100: "phai", 275: "phai", 101: "tuongtac",
            32: "tuongtac", 119: "tuongtac", 273: "tuongtac", 98: "balo", 115: "balo", 274: "balo"}
    # vị trí phím trên bàn phím (không đổi theo bộ gõ): A D E W S B
    SCAN = {4: "trai", 7: "phai", 8: "tuongtac", 26: "tuongtac", 22: "balo", 5: "balo"}

    def key_down(self, win, key, scancode=None, *a):
        name = self.SCAN.get(scancode) or self.KEYS.get(key)
        pid = ("phim", scancode or key)
        if name and pid not in self.held:
            self.press(pid, name)

    def key_up(self, win, key, scancode=None, *a):
        self.release(("phim", scancode or key))

    def mat_focus(self, win, co):
        if not co:                # tránh kẹt phím khi chuyển cửa sổ
            self.held.clear()

    def press(self, pid, name):
        self.held[pid] = name
        if name == "balo":
            if self.state == "di":
                self.mo_balo = not self.mo_balo
        elif name == "tuongtac" and not self.mo_balo:
            self.interact()

    def release(self, pid):
        name = self.held.pop(pid, None)
        if name == "tuongtac" and self.state == "nap":
            self.state = "cho"
            self.wait = random.uniform(4, 7)
            self.new_shake()
            self.say(f"Quăng cần! Lực {int(self.power * 100)}%. Bấm LẮC để cá cắn nhanh")

    # ---------- luật chơi ----------
    def bien(self):
        if self.trong == "nha_minh":
            return 0, 2560
        if self.trong == "dinh":
            return 0, W
        if self.trong == "vuon":
            return 0, 2200
        return PHONG if self.trong else (0, CHU_KY)

    def cam(self):
        """Camera theo nhân vật nhưng dừng ở hai mép bản đồ."""
        lo, hi = self.bien()
        return min(max(self.x_nv, lo + W / 2), hi - W / 2)

    def gan_ao(self):
        return AO[0] <= self.x_nv % CHU_KY <= AO[1]

    def gan_cho(self):
        return abs(self.x_nv % CHU_KY - NPC) < 130

    def interact(self):
        if self.state == "ban":
            self.bam_ban("dong", None)
        elif self.state == "di" and self.trong == "nha_minh":
            self.trong_nha()
        elif self.state == "di" and self.trong == "vuon":
            self.tuong_tac_vuon()
        elif self.state == "di" and not self.trong and abs(self.x_nv - NHA_MINH) < 90:
            self.vao("nha_minh")
        elif self.state == "di" and not self.trong and abs(self.x_nv - NHA_BA) < 90:
            self.vao("vuon")
        elif self.state == "di" and self.trong == "dinh":
            self.tuong_tac_dinh()
        elif self.state == "di" and self.gan_dinh():
            self.x_ngoai, self.x_nv, self.trong, self.hold = self.x_nv, 220.0, "dinh", None
            self.say("Đến trước bàn thờ rồi bấm CÚNG")
        elif self.state == "di" and self.trong:
            self.tuong_tac_nha()
        elif self.state == "di" and abs(self.x_nv - TIEM_XE) < 150:
            self.state, self.hold = "xe", None
        elif self.state == "di" and abs(self.x_nv - TIEM_CAM) < 150:
            self.state, self.hold = "cam", None
        elif self.state == "di" and self.gan_nha():
            self.vao_nha()
        elif self.state == "di":
            if self.gan_ao():
                self.hold = None
                self.state, self.t, self.power = "nap", 0, 0
            elif self.gan_cho():
                self.state, self.chon, self.trang, self.tab = "noi", [], 0, 0
            else:
                self.say("Hãy đến ao để câu, hoặc gặp Cô Ba ở chợ để bán cá")
        elif self.state in ("noi", "xe", "cam", "be", "rau"):
            self.state = "di"
        elif self.state == "cho":
            self.state = "di"
            self.say("Đã thu cần")

    def poly(self, color, pts, mode="triangle_fan"):
        Color(*color)
        v = [n for px, py in pts for n in (px, py, 0, 0)]
        Mesh(vertices=v, indices=list(range(len(pts))), mode=mode)

    def bake(self, w, h, paint, scale=1):
        """Vẽ một lần vào ảnh, sau đó chỉ việc dán ảnh ra màn hình."""
        fbo = Fbo(size=(int(w * scale), int(h * scale)))
        with fbo:
            ClearColor(0, 0, 0, 0)
            ClearBuffers()
            Scale(scale, scale, 1)
            paint()
        fbo.draw()
        fbo.add_reload_observer(lambda f: (f.ask_update(), f.draw()))
        self.fbos.append(fbo)
        return fbo.texture

    def stamp(self, tex, x, y, w, h, flip=False):
        Color(1, 1, 1)
        Rectangle(texture=tex, pos=(x, y), size=(w, h),
                  tex_coords=[tex.tex_coords[i] for i in ((2, 3, 0, 1, 6, 7, 4, 5) if flip else range(8))])

    def paint_fish(self, ten):
        # tỉ lệ cao, lưng, bụng, vây, đuôi chẻ, số râu
        if ten in RIENG:
            self.paint_monster(ten)
            return
        cao, lung, bung, vay, che, rau = {
            "Cá tai tượng": (.56, (.35, .33, .3), (.95, .82, .72), (.45, .38, .32), False, 2),
            "Cá hải tượng": (.25, (.15, .25, .24), (.82, .72, .66), (.75, .12, .1), False, 0),
            "Cá rô đồng": (.38, (.2, .27, .1), (.88, .8, .45), (.5, .45, .18), False, 0),
            "Cá diếc": (.42, (.3, .36, .34), (.96, .96, .92), (.62, .6, .5), True, 0),
            "Cá trê": (.22, (.1, .08, .07), (.75, .66, .48), (.24, .18, .13), False, 4),
            "Cá lóc": (.23, (.07, .13, .08), (.9, .88, .68), (.2, .27, .17), False, 0),
            "Cá lăng": (.25, (.22, .26, .36), (.96, .93, .9), (.82, .36, .24), True, 3),
            "Cá chép vàng": (.4, (.85, .36, .02), (1, .92, .5), (.97, .42, .06), True, 2),
        }[ten]
        L, h = 400, 400 * cao

        def p(u, v):
            return 240 + u * L, 140 + v * h

        def spline(keys, u):                          # đường cong mượt
            i = max(1, min(len(keys) - 3, sum(k[0] <= u for k in keys) - 1))
            (u0, a), (u1, b), (u2, c), (u3, d) = keys[i - 1:i + 3]
            t = max(0, min(1, (u - u1) / (u2 - u1)))
            return .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                         + (3 * b - a - 3 * c + d) * t ** 3)

        head = .27 if ten in ("Cá trê", "Cá lăng", "Cá lóc") else .12
        top = [(-.4, .15), (-.32, .14), (-.2, .3), (0, .5), (.2, .47), (.38, head), (.49, .03), (.55, 0)]
        bot = [(-.4, -.15), (-.32, -.14), (-.2, -.32), (0, -.48), (.2, -.42), (.38, -.24), (.49, -.07), (.55, -.1)]
        us = [-.32 + .81 * i / 40 for i in range(41)]
        T = [spline(top, u) for u in us]
        B = [spline(bot, u) for u in us]

        def fin(pts):
            pts = [p(*q) for q in pts]
            self.poly(vay, pts)
            for q in pts[1:]:                         # tia vây
                self.line((0, 0, 0, .25), [*pts[0], *q], .7)

        if che:
            fin([(-.3, 0), (-.54, .72), (-.47, .2), (-.45, 0), (-.47, -.2), (-.54, -.72)])
        else:
            fin([(-.3, 0), (-.34, .16), (-.46, .44), (-.53, .25), (-.55, 0), (-.53, -.25), (-.46, -.44), (-.34, -.16)])
        dai = ten in ("Cá lóc", "Cá trê", "Cá rô đồng")
        a = -.26 if dai else -.12
        fin([(a, .2), (a - .05, .55), (a + .08, .68), (.06, .72), (.17, .66), (.2, .35)])
        fin([(-.14, -.2), (-.27, -.62), (-.17, -.68), (-.04 if dai else -.12, -.62), (0, -.35)])
        for k in range(16):                           # thân chuyển màu lưng -> bụng
            f = k / 16
            m = min(1, max(0, f * 1.5 - .1))
            color = [c1 + (c2 - c1) * m for c1, c2 in zip(lung, bung)]
            self.poly(color, [q for u, t, b in zip(us, T, B) for q in (p(u, t + (b - t) * f), p(u, b))],
                      "triangle_strip")
        if ten in ("Cá lóc", "Cá rô đồng"):
            for i in range(7):
                u = -.27 + i * .075
                self.line((.04, .08, .04, .45), [*p(u, .32), *p(u + .035, .08), *p(u, -.14)], 4)
        if ten in ("Cá diếc", "Cá chép vàng", "Cá rô đồng"):
            for row in range(-3, 4):
                for col in range(12):
                    u, v = -.27 + col * .043 + (row % 2) * .021, row * .105
                    if spline(bot, u) + .08 < v < spline(top, u) - .08:
                        cx, cy = p(u, v)
                        Color(0, 0, 0, .25)
                        Line(circle=(cx, cy, 10, 200, 340), width=1)
                        Color(1, 1, 1, .25)
                        Line(circle=(cx + 2, cy, 9, 220, 320), width=1)
        for edge in (T, B):                           # viền
            self.line((0, 0, 0, .5), [n for u, v in zip(us, edge) for n in p(u, v)], 1.4)
        self.line((1, 1, 1, .45), [*p(-.22, .22), *p(0, .34), *p(.2, .28)], 2.5)   # bóng sáng
        self.line((0, 0, 0, .4), [*p(.29, .34), *p(.23, .04), *p(.28, -.32)], 2)   # mang
        fin([(.22, -.08), (.07, -.16), (.04, -.36), (.12, -.45), (.19, -.3)])
        self.line((.2, .06, .04), [*p(.49, -.05), *p(.4, -.1)], 2.2)
        for i in range(rau):
            s = 1 if i % 2 == 0 else -1
            n = .07 if ten == "Cá chép vàng" else .17 + .05 * (i // 2)
            self.line(vay if ten == "Cá chép vàng" else lung,
                      [*p(.47, -.05), *p(.5, s * .2 - .12), *p(.47 - n, s * (.45 + i * .08) - .2)], 1.8)
        ex, ey = p(.38, .06 if head > .2 else .1)
        for r, c, off in ((13, (.15, .1, .05), 0), (11, (.98, .8, .25), 0), (7, (0, 0, 0), 1), (2.5, (1, 1, 1), 4)):
            self.oval(c, ex + off - r, ey + off - r, r * 2, r * 2)

    def draw_fish(self, x, y, size, ten, d):
        if ten == "Xoài":
            self.ve_xoai(x, y, size * .75)
            return
        mau = next((r[4] for r in RAU if r[0] == ten), None)
        if mau:
            k = min(size, 120) * .6
            self.oval(mau, x - k / 2, y - k / 2, k, k)
            self.oval((.3, .65, .2), x - k / 6, y + k / 3, k / 2, k / 4)
            return
        k = size / 400
        self.stamp(self.fish_tex[ten], x - (240 if d == 1 else 220) * k, y - 140 * k, 460 * k, 280 * k, d != 1)

    def co_ca(self, c):
        return min(30 + 50 * c["kg"] ** .36, 540)

    def ten_ca(self, c):
        return f"{c['ten']} {c['db']}" if c.get("db") else c["ten"]

    def paint_person(self, s, ao, khan, non=True):
        """Nhân vật quay mặt sang phải, chân ở (70, 10). s: độ bước chân."""
        vien, da = (.16, .08, .05), (1, .83, .66)
        for sign, c in ((-1, (.12, .12, .17)), (1, (.22, .22, .3))):
            hip, fx, fy = 70 + sign * 8, 70 + sign * 9 + s * sign, 18 + max(0, s * sign) * .35
            self.line(vien, [hip, 52, fx, fy], 9)
            self.line(c, [hip, 52, fx, fy], 7)
            self.oval(vien, fx - 10, fy - 12, 27, 16)
            self.oval((.45, .28, .15), fx - 8, fy - 10, 23, 12)
        self.line((.3, .15, .1), [52, 86, 45 - s * .3, 60], 6)          # tay sau
        self.box(vien, 43, 42, 54, 66, 18)
        self.box(ao, 46, 45, 48, 60, 16)
        self.box((0, 0, 0, .18), 46, 45, 14, 60, 10)
        self.line(vien, [72, 47, 72, 90], 1)
        for y in (58, 70, 82):
            self.oval((1, .88, .5), 74, y, 5, 5)
        self.line(khan, [55, 103, 71, 87, 87, 103], 5)
        self.line((.15, .15, .15), [61, 97, 66, 92], 1.5)
        self.oval(vien, 39, 96, 62, 62)                                   # tóc
        self.oval((.2, .12, .09), 42, 99, 56, 56)
        self.oval(vien, 50, 98, 50, 50)
        self.oval(da, 52, 100, 46, 46)
        self.oval((.2, .12, .09), 46, 130, 44, 20)                        # tóc mái
        for ex in (71, 87):
            self.oval(vien, ex, 115, 8, 12)
            self.oval((1, 1, 1), ex + 3, 122, 3, 3)
        self.oval((1, .45, .45, .5), 61, 108, 12, 7)
        self.line((.65, .25, .2), [78, 108, 82, 105, 87, 108], 1.3)
        if not non:
            return
        self.tri(vien, 11, 137, 70, 193, 129, 137)                        # nón lá
        self.tri((.88, .73, .44), 16, 139, 70, 189, 124, 139)
        self.tri((.99, .9, .62), 16, 139, 70, 189, 82, 139)
        for k in (1, 2, 3, 4):
            self.line((.72, .56, .3), [16 + k * 10.8, 139 + k * 10, 124 - k * 10.8, 139 + k * 10], 1)

    def paint_dan(self, s, ao, kieu):
        """Dân làng (khác nhân vật chính). kiểu: 0 mũ cối, 1 búi tóc, 2 ria, 3 ông lão, 4 mũ lưỡi trai."""
        vien, da = (.16, .08, .05), ((.93, .72, .54), (1, .85, .72), (.86, .64, .46))[kieu % 3]
        toc = (.85, .85, .86) if kieu == 3 else (.1, .08, .08)
        for sign in (-1, 1):
            fx = 70 + sign * 9 + s * sign
            self.line(vien, [70 + sign * 8, 52, fx, 18], 8)
            self.line((.28, .24, .2), [70 + sign * 8, 52, fx, 18], 6)
            self.oval(vien, fx - 9, 6, 24, 13)
        if kieu == 1:                                 # áo dài
            self.tri(vien, 40, 26, 70, 108, 100, 26)
            self.tri(ao, 45, 29, 70, 103, 95, 29)
        self.box(vien, 45, 44, 50, 62, 12)
        self.box(ao, 48, 47, 44, 56, 10)
        self.line((1, 1, 1, .5), [70, 100, 70, 52], 1.5)
        for dx in (-1, 1):
            self.line(ao, [70 + dx * 22, 94, 70 + dx * 31, 64 - s * dx * .5], 6)
            self.oval(da, 64 + dx * 31, 56 - s * dx * .5, 12, 12)
        if kieu == 1:
            self.oval(toc, 36, 128, 30, 30)
        self.oval(vien, 44, 98, 56, 56)
        self.oval(da, 47, 101, 50, 50)
        self.oval(toc, 45, 132, 52, 24)
        for x in (70, 86):
            self.line(vien, [x - 4, 124, x + 4, 124], 2.2)
            if kieu in (3, 4):                        # kính
                Color(*vien)
                Line(circle=(x, 124, 8), width=1.3)
        self.line((.6, .2, .18), [72, 110, 79, 108, 86, 111], 1.5)
        if kieu in (2, 3):
            self.line(toc, [66, 112, 79, 116, 92, 112], 3.5)
        if kieu == 3:
            self.tri(toc, 66, 108, 92, 108, 79, 84)
        if kieu in (0, 4):                            # mũ
            mu = (.34, .45, .2) if kieu == 0 else (.8, .15, .12)
            Color(*mu)
            Ellipse(pos=(43, 120), size=(58, 58), angle_start=-90, angle_end=90)
            self.box(mu, 40, 145, 74 if kieu == 4 else 64, 7, 3)
            self.oval((1, .85, .2), 68, 156, 9, 9)

    def paint_monster(self, ten):
        o, l, t = self.oval, self.line, self.tri

        def eye(x, y, r=10):
            o((1, .85, .2), x - r, y - r, 2 * r, 2 * r)
            o((0, 0, 0), x - r * .35, y - r * .8, r * .7, r * 1.6)

        if ten == "Rùa":
            da = (.45, .55, .22)
            for x, dx in ((120, -35), (290, 35)):
                l(da, [x, 120, x + dx, 62], 17)
            t(da, 110, 130, 50, 112, 120, 105)
            l(da, [330, 130, 385, 165], 24)
            o(da, 360, 140, 82, 66)
            eye(412, 183)
            l((.2, .25, .1), [400, 156, 440, 166], 2.5)
            for c, w, h in (((.16, .2, .08), 290, 200), ((.36, .4, .14), 270, 180)):
                Color(*c)
                Ellipse(pos=(220 - w / 2, 115 - h / 2), size=(w, h), angle_start=-90, angle_end=90)
            self.box((.72, .6, .25), 80, 102, 280, 24, 12)
            for x, y in ((140, 150), (220, 172), (300, 150), (180, 130), (262, 130)):
                o((.55, .52, .18), x - 27, y - 17, 54, 34)
                o((.3, .33, .1), x - 12, y - 8, 24, 16)
        elif ten == "Cá sấu":
            xanh, bung = (.2, .36, .16), (.72, .74, .42)
            self.poly(xanh, [(150, 140), (100, 175), (18, 190), (50, 160), (90, 122), (150, 108)])
            for x in (160, 280):
                l(xanh, [x, 122, x + 22, 88, x + 44, 86], 12)
            o(xanh, 115, 100, 215, 90)
            self.box(xanh, 290, 138, 165, 34, 16)     # hàm trên
            self.box(bung, 292, 104, 150, 24, 11)     # hàm dưới
            o(bung, 135, 102, 170, 35)
            for x in range(318, 448, 16):
                t((1, 1, .94), x, 140, x + 10, 140, x + 5, 124)
                t((1, 1, .94), x + 8, 126, x + 18, 126, x + 13, 140)
            for x in range(60, 290, 24):              # gai lưng
                y = 182 if x > 130 else 172
                t((.13, .25, .1), x, y - 6, x + 12, y + 18, x + 24, y - 6)
            o(xanh, 290, 150, 48, 45)
            eye(318, 178)
            o(xanh, 425, 158, 30, 24)
        elif ten == "Cá sấu hỏa tiễn":
            nau, sang = (.38, .36, .18), (.86, .82, .6)
            self.poly(nau, [(92, 140), (50, 185), (20, 170), (26, 110), (52, 95)])
            for x in (115, 250):
                t((.55, .35, .15), x, 118, x - 30, 78, x + 35, 112)
            t((.55, .35, .15), 105, 160, 90, 200, 165, 165)
            o(nau, 70, 105, 250, 72)
            o(sang, 90, 107, 210, 32)
            self.box(nau, 285, 138, 170, 22, 10)      # mõm dài
            self.box(sang, 290, 118, 150, 14, 7)
            for x in range(330, 445, 12):
                t((1, 1, .95), x, 140, x + 7, 140, x + 3, 128)
            for i in range(30):
                o((.12, .1, .05), 75 + i * 37 % 220, 138 + i * 13 % 30, 8, 7)
            eye(300, 158, 8)
        elif ten == "Cá đuối":
            nau = (.45, .32, .24)
            l((.3, .2, .15), [150, 140, 80, 132, 20, 155], 7)
            self.poly(nau, [(270, 140), (400, 145), (300, 195), (235, 260), (200, 195),
                            (140, 140), (200, 85), (235, 20), (300, 85), (400, 135)])
            for i in range(24):
                o((.82, .65, .4), 190 + i * 53 % 150, 85 + i * 31 % 100, 13, 10)
            eye(340, 170, 9)
            eye(340, 112, 9)
        elif ten == "Cá nóc":
            vang = (.86, .7, .2)
            t((.7, .5, .1), 140, 140, 70, 195, 70, 85)
            for k in range(20):                       # gai
                a = k * math.pi / 10
                c, s = math.cos(a), math.sin(a)
                t((.45, .33, .1), 235 + c * 100 - s * 10, 140 + s * 100 + c * 10,
                  235 + c * 134, 140 + s * 134, 235 + c * 100 + s * 10, 140 + s * 100 - c * 10)
            o(vang, 125, 30, 220, 220)
            o((1, .96, .82), 145, 34, 185, 105)
            for i in range(14):
                o((.3, .2, .08), 160 + i * 47 % 140, 160 + i * 29 % 70, 15, 13)
            eye(300, 180, 17)
            o((.7, .25, .15), 328, 120, 26, 30)
        else:                                         # lươn
            pts = [n for i in range(41) for n in (35 + i * 10, 140 + math.sin(i / 6) * 38)]
            for w, c in ((21, (.22, .16, .06)), (18, (.55, .4, .12))):
                l(c, pts, w)
            l((.85, .68, .3), [v - (9 if i % 2 else 0) for i, v in enumerate(pts)], 5)
            y = pts[-1]
            o((.55, .4, .12), 410, y - 24, 52, 48)
            eye(442, y + 7, 7)

    def draw_npc(self, x):
        self.oval((0, 0, 0, .25), x - 32, 188, 64, 14)
        self.stamp(self.npc_tex, x - 70, 185 + math.sin(self.clock * 2) * 1.5, 140, 200, True)
        self.box((0, 0, 0, .55), x - 45, 385, 90, 28, 10)
        self.text("Cô Ba", x, 399, 18, (1, .9, .5))

    def new_shake(self):
        self.shake = (random.randint(300, 980), random.randint(280, 560))

    def start_reel(self):
        # quăng càng mạnh, cá hiếm càng dễ cắn
        weights = [c[2] * (1 + self.power * i * 0.2 + self.moi_cau * i * 0.12) for i, c in enumerate(CA)]
        if self.loc > 0:
            weights = [w if c[1] in ("Thường", "Khá") else w * 5 for w, c in zip(weights, CA)]
        self.fish = random.choices(CA, weights)[0]
        self.state, self.t = "keo", 0
        self.bar, self.vel = 0.5, 0.0
        self.pos_ca, self.target, self.doi = 0.5, 0.5, 0.5
        self.progress, self.perfect = 0.3, True
        self.db, self.he_so = random.choices(
            [("", 1), ("KHỔNG LỒ", random.uniform(3, 6)), ("SIÊU KHỔNG LỒ", random.uniform(10, 20))],
            [80, 16, 4] if self.loc > 0 else [91, 7.5, 1.5])[0]
        self.bar_w = 0.34 - self.fish[6] * 0.035 - (0.02 if self.db else 0) + self.can * 0.025

    def reel(self, dt):
        giu = any(n in ("tuongtac", "manhinh") for n in self.held.values())
        self.vel += (2.4 if giu else -2.4) * dt
        self.vel *= max(0, 1 - 2.5 * dt)
        self.bar += self.vel * dt
        half = self.bar_w / 2
        if not half <= self.bar <= 1 - half:
            self.bar = min(max(self.bar, half), 1 - half)
            self.vel *= -0.3
        kho = self.fish[6]
        self.doi -= dt
        if self.doi <= 0:
            self.target = random.uniform(0.03, 0.97)
            self.doi = random.uniform(0.6, 2.2 - kho * 0.35)
        self.pos_ca += (self.target - self.pos_ca) * min(1, dt * (0.8 + kho * 0.6))
        if abs(self.pos_ca - self.bar) <= half:
            self.progress += 0.22 * dt
        elif self.t > 1:          # 1 giây đầu chưa bị trừ
            self.progress -= 0.16 * (1 - self.can * 0.12) * dt
            self.perfect = False
        if self.progress >= 1:
            self.catch()
        elif self.progress <= 0:
            self.state = "di"
            self.say("Cá sổng mất rồi!")

    def catch(self):
        ten, hiem, _, gia_kg, lo, hi, _, _ = self.fish
        kg = round(random.uniform(lo, hi) * self.he_so, 2)
        gia = int(kg * gia_kg * (1.2 if self.perfect else 1) // 1000 * 1000)
        self.bag.append({"ten": ten, "hiem": hiem, "kg": kg, "gia": gia, "db": self.db})
        self.moi, self.moi_t = self.bag[-1], 5
        self.state = "di"
        self.save()
        self.msg_t = 0

    def update(self, dt):
        self.troi_qua(min(dt, 1))     # giờ game theo thời gian thật
        dt = min(dt, 1 / 30)
        self.t += dt
        self.clock += dt
        self.msg_t -= dt
        self.moi_t -= dt
        names = self.held.values()
        move = ("phai" in names) - ("trai" in names)
        if self.state == "di" and move and not self.mo_balo:
            self.huong = move
            nhanh = XE[self.di_xe][2] if self.di_xe and not self.trong else 1
            self.x_nv += move * TOC_DO * nhanh * dt
            self.walk += dt * 10
            lo, hi = self.bien()
            self.x_nv = min(max(self.x_nv, lo + 50), hi - 50)
        self.cap_nhat_ban(dt)
        self.cap_nhat_vuon(dt, move and not self.mo_balo)
        if self.state == "nap":
            self.power = (1 - math.cos(self.t * 3)) / 2
        elif self.state == "cho":
            self.wait -= dt
            if self.wait <= 0:
                self.start_reel()
        elif self.state == "keo":
            self.reel(dt)
        self.draw()

    # ---------- vẽ ----------
    def box(self, color, x, y, w, h, r=0):
        Color(*color)
        if r:
            RoundedRectangle(pos=(x, y), size=(w, h), radius=[r])
        else:
            Rectangle(pos=(x, y), size=(w, h))

    def oval(self, color, x, y, w, h):
        Color(*color)
        # mặc định Kivy chia mỗi hình tròn thành 180 cạnh: hình nhỏ không cần nhiều thế
        Ellipse(pos=(x, y), size=(w, h), segments=max(10, min(64, int(max(w, h) / 3))))

    def tri(self, color, *pts):
        Color(*color)
        Triangle(points=pts)

    def text(self, s, x, y, size=26, color=(1, 1, 1), center=True):
        key = (s, size)
        if key not in self.cache:
            if len(self.cache) > 300:
                self.cache.clear()
            lb = CoreLabel(text=s, font_size=size, bold=True)
            lb.refresh()
            self.cache[key] = lb.texture
        tex = self.cache[key]
        Color(*color)
        Rectangle(texture=tex, size=tex.size,
                  pos=(x - tex.width / 2 if center else x, y - tex.height / 2))

    def lap(self, spacing, parallax=1.0):
        """Trả về (số thứ tự, x trên màn hình) của các vật đang nhìn thấy."""
        cam = self.cam() * parallax
        first = int((cam - W / 2 - 400) // spacing)
        for i in range(first, first + int((W + 800) // spacing) + 2):
            yield i, i * spacing - cam + W / 2

    def grad(self, key, bottom, top, x, y, w, h):
        """Tô chuyển màu dọc."""
        if key not in self.cache:
            tex = Texture.create(size=(1, 64), colorfmt="rgb")
            data = bytes(int(255 * (a + (b - a) * i / 63))
                         for i in range(64) for a, b in zip(bottom, top))
            tex.blit_buffer(data, colorfmt="rgb", bufferfmt="ubyte")
            self.cache[key] = tex
        Color(1, 1, 1)
        Rectangle(texture=self.cache[key], pos=(x, y), size=(w, h))

    def line(self, color, pts, width=2):
        Color(*color)
        Line(points=pts, width=width, cap="round", joint="round")

    def cay_tre(self, x, i):
        for k in range(6):
            bx = x - 60 + k * 24
            top = 390 + (k * 53 + i * 31) % 100
            sway = math.sin(self.clock * 1.3 + k + i) * 7
            lean = (k - 2.5) * 12 + sway
            self.line((.45, .62, .2), [bx, 225, bx + lean * .3, 320, bx + lean, top], 3.5)
            for n in range(1, 5):                     # đốt tre
                yy = 225 + n * 36
                self.line((.25, .4, .12), [bx - 5 + lean * n * .07, yy, bx + 5 + lean * n * .07, yy], 1)
            for n in range(7):                        # lá tre
                lx, ly = bx + lean, top - n * 15
                d = 1 if n % 2 else -1
                self.tri((.2, .52 + n % 3 * .07, .18), lx, ly, lx + d * 46, ly - 8, lx + d * 14, ly + 9)

    def cay_chuoi(self, x, i):
        self.line((.5, .6, .25), [x, 220, x + 6, 310], 8)
        s = math.sin(self.clock + i) * 6
        for dx, dy in ((-80, 15), (-55, 65), (5, 85), (65, 55), (85, 5)):
            tx, ty = x + 6 + dx + s, 310 + dy
            mx, my = x + 6 + dx * .45, 310 + dy * .7
            self.tri((.28, .62, .22), x + 6, 310, mx - 18, my + 16, tx, ty)
            self.tri((.36, .72, .28), x + 6, 310, mx + 18, my - 16, tx, ty)
            self.line((.7, .82, .4), [x + 6, 310, tx, ty], 1)

    def nha(self, x):
        go, go2 = (.36, .18, .08), (.55, .3, .13)
        self.box((.5, .47, .43), x - 132, 215, 264, 24, 4)   # nền đá
        for k in range(9):
            self.line((.36, .34, .31), [x - 132 + k * 33, 216, x - 132 + k * 33, 238], 1)
        self.grad(f"tuong{x}", (.93, .74, .42), (1, .9, .62), x - 112, 237, 224, 110)
        self.box((0, 0, 0, .18), x - 112, 325, 224, 22)      # bóng mái
        self.box(go, x - 30, 237, 60, 82, 4)                 # cửa hai cánh
        for dx in (-26, 2):
            self.box(go2, x + dx, 242, 24, 72, 3)
            self.box(go, x + dx + 5, 250, 14, 24, 2)
        for dx in (-5, 5):
            self.oval((1, .82, .3), x + dx - 3, 274, 6, 6)
        for wx in (x - 78, x + 42):                          # cửa sổ có cánh
            for dx in (-13, 36):
                self.box((.2, .45, .35), wx + dx, 265, 13, 38, 2)
            self.box(go, wx - 2, 263, 40, 42, 3)
            self.box((.99, .82, .38), wx + 3, 268, 30, 32)
            for k in (13, 23):
                self.line(go, [wx + k, 268, wx + k, 300], 1.5)
            self.box((.7, .35, .18), wx - 2, 252, 40, 9, 2)  # bồn hoa
            for k in range(5):
                self.oval((.25, .55, .2), wx + k * 8 - 4, 258, 12, 9)
                self.oval((1, .45, .55) if k % 2 else (1, .9, .3), wx + k * 8 - 1, 262, 6, 6)
        for dx in (-112, -46, 38, 104):                      # cột hiên
            self.box(go, x + dx, 237, 9, 108)
            self.box((.62, .58, .52), x + dx - 3, 236, 15, 9, 2)
        self.poly((.62, .2, .11), [(x, 390), (x - 162, 334), (x - 126, 346), (x - 88, 428),
                                   (x + 88, 428), (x + 126, 346), (x + 162, 334), (x - 162, 334)])
        for row in range(6):                                 # ngói vảy cá
            y, half = 344 + row * 14, 128 - row * 8
            for k in range(int(half * 2 // 17) + 1):
                px = x - half + k * 17 + row % 2 * 8
                self.oval((.76, .3, .15) if (k + row) % 3 else (.7, .25, .12), px - 9, y - 3, 17, 14)
        self.line((.36, .1, .06), [x - 162, 336, x - 126, 345, x + 126, 345, x + 162, 336], 4)
        self.box((.36, .1, .06), x - 94, 424, 188, 11, 5)
        for dx in (-92, 92):
            self.line((.95, .74, .3), [x + dx, 430, x + dx * 1.2, 445], 4)
        self.oval((1, .8, .3), x - 12, 430, 24, 16)
        for lx in (x - 115, x + 115):                        # đèn lồng
            self.line(go, [lx, 338, lx, 320], 1)
            self.oval((.9, .14, .1), lx - 11, 296, 22, 25)
            self.box((1, .8, .25), lx - 7, 293, 14, 4)

    def tile_far(self, sp, color, base, hmin, hvar):
        for i in range(-2, 7):
            h = hmin + (i % 4) * 73 % hvar
            x = i * sp
            self.oval(color, x - sp * .9, base - h, sp * 1.8, h * 2)
            self.oval((1, 1, 1, .08), x - sp * .5, base, sp * .7, h * .8)
        self.box(color, 0, 190, 1600, base - 190)

    def paint_field(self):
        self.grad("ruong", (.5, .66, .16), (.88, .82, .36), 0, 200, 780, 115)
        for row in range(4):
            for i in range(-1, 31):
                x, y = i * 26 + row * 7, 298 - row * 24
                for d in (-8, -2, 4, 9):
                    self.line((.95, .8 - row * .05, .24), [x, y, x + d, y + 15 + row * 3], 1.1)
                self.oval((1, .86, .35), x + 7, y + 12 + row * 3, 6, 8)

    def paint_ground(self):
        for x, cao in ((190, 210), (265, 165), (1390, 230), (2180, 190)):
            self.cay_dua(x, cao)
        for i in range(-1, 7):
            x, k = i * 400, i % 6
            if k % 3 == 0:
                self.cay_tre(x, k)
            elif k % 3 == 1:
                self.nha(x)
            else:
                self.cay_chuoi(x - 40, k)
                self.cay_chuoi(x + 50, k + 3)
        self.grad("co", (.18, .4, .16), (.5, .75, .28), 0, 0, CHU_KY, 232)
        self.dong_rom(1430)
        self.con_trau(1290)
        self.box((.58, .41, .24), 0, 158, CHU_KY, 48)
        self.box((.83, .66, .42), 0, 165, CHU_KY, 38)
        rnd = random.Random(7)
        for _ in range(170):                          # sỏi, cỏ, hoa
            x, y = rnd.uniform(10, CHU_KY - 10), rnd.uniform(5, 138)
            self.oval((.62, .47, .3), x, 168 + y % 30, 8, 4)
            self.line((.2, .48, .15), [x - 7, y + 10, x, y, x + 2, y + 15, x, y, x + 8, y + 9], 1)
            if rnd.random() < .25:
                c = rnd.choice([(1, .95, .4), (1, .62, .78), (.97, .97, 1)])
                for dx, dy in ((-4, 0), (4, 0), (0, 4), (0, -4)):
                    self.oval(c, x + 10 + dx, y + 12 + dy, 7, 7)
                self.oval((.95, .65, .1), x + 11, y + 13, 5, 5)
        for x0 in (0, CHU_KY - 80):
            for y in (215, 245):
                self.line((.55, .38, .18), [x0, y, x0 + 80, y], 5)
            for x in range(x0 + 6, x0 + 80, 22):
                self.line((.65, .46, .22), [x, 195, x, 265], 7)
        self.paint_dinh()
        self.paint_tiem()
        for x, ten in ((NHA_MINH, "NHÀ TÔI"), (NHA_BA, "NHÀ ÔNG BA")):
            self.nha(x)
            self.box((.3, .14, .06), x - 90, 436, 180, 36, 10)
            self.text(ten, x, 454, 21, (1, .9, .5))
        self.cay_chuoi(2900, 2)
        self.cay_xoai(3450, 190, 6)
        a, b = AO
        self.box((.45, .34, .2), a - 52, -30, b - a + 104, 240, 45)
        self.grad("ao", (.04, .24, .38), (.45, .76, .8), a - 40, 0, b - a + 80, 196)
        for k in range(5):
            lx, ly = a + 30 + k * 140, 25 + k % 2 * 50
            self.oval((.11, .38, .22), lx, ly - 4, 78, 27)
            self.oval((.28, .65, .33), lx + 2, ly, 74, 24)
            if k % 2:
                for dx in (-18, 18, -9, 9, 0):
                    self.tri((1, .55 + abs(dx) * .01, .74), lx + 30, ly + 11, lx + 40 + dx, ly + 46, lx + 50, ly + 11)
        for px in range(a - 20, b + 30, 100):
            self.box((.33, .19, .09), px, 110, 14, 62)
            self.line((.48, .3, .15), [px + 7, 200, px + 7, 236], 4)
        self.box((.53, .34, .17), a - 50, 168, b - a + 100, 32)
        self.box((.72, .52, .3), a - 50, 194, b - a + 100, 6)
        for px in range(a - 50, b + 50, 32):
            self.line((.3, .18, .08), [px, 169, px, 199], 1)
        self.line((.68, .47, .26), [a - 45, 234, b + 45, 234], 3)
        cx = CHO
        for px in (cx - 92, cx + 86):
            self.box((.4, .25, .12), px, 210, 8, 145)
        self.box((.55, .35, .17), cx - 100, 208, 200, 65, 4)
        for k in range(7):
            c = ((.95, .4, .15), (.3, .7, .25), (.95, .8, .2))[k % 3]
            self.oval(c, cx - 88 + k * 25, 266, 24, 22)
            self.oval((1, 1, 1, .35), cx - 83 + k * 25, 278, 8, 6)
        for k in range(8):
            c = (.88, .22, .18) if k % 2 == 0 else (1, .94, .82)
            self.box(c, cx - 120 + k * 30, 345, 30, 42)
            self.oval(c, cx - 120 + k * 30, 332, 30, 26)
        self.box((.4, .2, .08), cx - 70, 390, 140, 34, 8)
        self.text("CHỢ QUÊ", cx, 407, 22, (1, .9, .5))

    def cay_dua(self, x, cao):
        top = 225 + cao
        self.line((.45, .3, .18), [x, 220, x + 8, 225 + cao * .4, x + 28, top], 7)
        for k in range(1, 9):
            y = 225 + cao * k / 9
            self.line((.62, .45, .28), [x + k * 3 - 8, y, x + k * 3 + 8, y + 2], 1.2)
        for dx, dy in ((-105, -25), (-85, 35), (-30, 65), (45, 60), (95, 25), (100, -35)):
            pts = [x + 28, top, x + 28 + dx * .55, top + dy + 18, x + 28 + dx, top + dy]
            self.line((.13, .44, .16), pts, 4)
            for n in range(2, 11):                    # lá chét
                t = n / 11
                px = x + 28 + 2 * (1 - t) * t * dx * .55 + t * t * dx
                py = top + 2 * (1 - t) * t * (dy + 18) + t * t * dy
                self.line((.24, .6, .2), [px - 8, py - 22 * (1 - t * .5), px, py, px + 12, py - 20 * (1 - t * .5)], 1.6)
        for dx in (18, 32, 25):
            self.oval((.48, .55, .16), x + dx - 9, top - 22 - dx % 7, 19, 22)

    def dong_rom(self, x):
        self.oval((.8, .6, .2), x - 62, 195, 124, 135)
        self.tri((.9, .72, .28), x - 52, 290, x, 365, x + 52, 290)
        for i in range(36):
            px, py = x - 48 + i * 41 % 96, 215 + i * 29 % 100
            self.line((1, .86, .42), [px, py, px + i % 5 - 2, py + 17], 1)
        self.line((.4, .25, .1), [x, 355, x, 390], 3)

    def con_trau(self, x):
        xam, dam = (.33, .32, .35), (.22, .21, .24)
        for dx in (-48, -24, 24, 46):
            self.box(dam, x + dx, 208, 13, 42, 4)
        self.line(dam, [x - 66, 285, x - 84, 250, x - 82, 232], 3)
        self.oval(xam, x - 72, 232, 142, 78)
        self.oval(xam, x + 42, 252, 58, 52)
        self.oval(dam, x + 76, 250, 30, 28)
        for sign in (-1, 1):                          # sừng cong
            self.line((.85, .8, .68), [x + 68, 298, x + 68 + sign * 34, 310, x + 68 + sign * 40, 334], 4)
        self.oval((0, 0, 0), x + 76, 280, 7, 9)

    def paint_sky(self):
        self.grad("sky", (1, .86, .68), (.3, .6, .92), 0, 250, W, H - 250)
        for r, a in ((95, .1), (70, .2), (46, 1)):
            self.oval((1, .92, .55, a), 920 - r, 560 - r, r * 2, r * 2)

    def paint_cloud(self):
        for c, lift in (((.82, .87, .95), 0), ((1, 1, 1), 7)):
            for x, y, r in ((45, 40, 30), (85, 52, 40), (130, 42, 32), (95, 34, 28)):
                self.oval(c, x - r, y + lift - r * .65, r * 2, r * 1.3)

    def anh(self, ten, mac_dinh):
        """Dùng assets/<ten>.png nếu có, không thì dùng hình vẽ sẵn."""
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", ten + ".png")
        return CoreImage(path).texture if os.path.exists(path) else mac_dinh

    def bake_all(self):
        self.fish_tex = {c[0]: self.bake(460, 280, lambda t=c[0]: self.paint_fish(t), 1.5) for c in CA}
        self.walk_tex = [self.bake(140, 200, lambda i=i: self.paint_person(
            math.sin(i * math.pi / 4) * 15, (.55, .28, .13), (.97, .97, .97)), 2) for i in range(8)]
        self.npc_tex = self.bake(140, 200, lambda: self.paint_dan(0, (.55, .22, .55), 1), 2)
        for i, ten in enumerate(self.fish_tex):      # assets/ca_0.png ... theo thứ tự trong CA
            self.fish_tex[ten] = self.anh(f"ca_{i}", self.fish_tex[ten])
        self.walk_tex = [self.anh(f"nhan_vat_{i}", t) for i, t in enumerate(self.walk_tex)]
        self.npc_tex = self.anh("co_ba", self.npc_tex)
        mau = ((.15, .45, .5), (.7, .15, .2), (.15, .2, .4), (.45, .2, .5), (.3, .45, .2), (.8, .45, .1), (.25, .4, .7))
        self.dan = [self.bake(140, 200, lambda c=c, k=k: self.paint_dan(0, c, k % 5), 2)
                    for k, c in enumerate(mau)]
        self.di_bo = [[self.bake(140, 200, lambda i=i, c=c, k=k: self.paint_dan(
            math.sin(i * math.pi / 4) * 14, c, k), 2) for i in range(8)]
            for c, k in (((.1, .5, .35), 0), ((.9, .35, .5), 1))]
        self.vuon_tex = self.bake(2200, 720, self.paint_vuon)
        self.dinh_tex = self.bake(W, H, self.paint_dinh_trong)
        self.room_tex = self.bake(1880, 720, self.paint_room)
        self.nha_tex = [self.bake(W, H, lambda d=d: self.paint_nha(d), 1.5) for d in (False, True)]
        self.sau_tex = [self.bake(W, H, lambda d=d: self.paint_sau(d), 1.25) for d in (False, True)]
        self.ban_tex = [self.bake(280, 180, lambda i=i: self.paint_table(i), 1.5) for i in range(4)]
        self.cloud_tex = self.bake(180, 110, self.paint_cloud)
        self.fade_tex = Texture.create(size=(1, 64), colorfmt="rgba")
        data = bytes(v for i in range(64) for v in (255, 255, 255, i * 255 // 63))
        self.fade_tex.blit_buffer(data, colorfmt="rgba", bufferfmt="ubyte")
        self.fade_tex.add_reload_observer(lambda t: t.blit_buffer(data, colorfmt="rgba", bufferfmt="ubyte"))
        # (ảnh, rộng, độ trượt)
        self.layers = [
            (self.bake(1520, 500, lambda: self.tile_far(380, (.5, .66, .78), 310, 110, 90)), 1520, .1),
            (self.bake(1080, 420, lambda: self.tile_far(270, (.33, .56, .42), 290, 60, 60)), 1080, .3),
            (self.bake(780, 340, self.paint_field), 780, .55),
            (self.bake(CHU_KY, 530, self.paint_ground), CHU_KY, 1),
        ]

    def paint_room(self):                             # toạ độ ảnh = toạ độ phòng + 120
        rong = 1880
        self.grad("tuong", (.93, .76, .5), (.99, .9, .68), 0, 200, rong, 520)
        self.box((.5, .29, .15), 0, 200, rong, 105)   # ốp gỗ chân tường
        for x in range(0, rong, 70):
            self.line((.36, .2, .1), [x, 205, x, 298], 1.5)
        self.box((.34, .18, .09), 0, 300, rong, 10)
        self.grad("san", (.33, .17, .08), (.6, .38, .2), 0, 0, rong, 200)
        for r, y in enumerate(range(0, 200, 40)):
            self.line((.3, .16, .08), [0, y, rong, y], 1)
            for x in range(r * 70 % 180, rong, 180):
                self.line((.3, .16, .08), [x, y, x, y + 40], 1)
        self.box((.62, .1, .08), 90, 40, 1700, 120, 20)  # thảm đỏ
        self.box((.95, .75, .3), 105, 52, 1670, 96, 14)
        self.box((.66, .13, .1), 111, 57, 1658, 86, 12)
        self.box((.36, .19, .09), 0, 650, rong, 40)   # xà nhà
        for x in (10, 520, 920, 1320, 1840):          # cột
            self.box((.4, .18, .08), x, 200, 30, 450)
            self.box((.62, .32, .15), x + 6, 200, 7, 450)
        for x in (320, 1120, 1720):                   # cửa sổ có rèm
            self.box((.34, .18, .09), x - 80, 500, 160, 130, 6)
            self.grad("cuaso", (.7, .85, .6), (.45, .7, .95), x - 70, 510, 140, 110)
            self.line((.34, .18, .09), [x, 510, x, 620], 4)
            for s in (-1, 1):
                self.tri((.75, .15, .12), x + s * 80, 628, x + s * 24, 628, x + s * 80, 505)
        for x in (720, 1520):                         # tranh đồng quê
            self.box((.85, .65, .2), x - 85, 505, 170, 115, 6)
            self.box((.6, .8, .95), x - 76, 513, 152, 99)
            self.tri((.3, .55, .35), x - 76, 540, x - 20, 590, x + 40, 540)
            self.box((.8, .75, .25), x - 76, 513, 152, 32)
            self.oval((1, .85, .3), x + 36, 570, 26, 26)
        self.box((.34, .16, .08), 50, 200, 120, 200, 8)  # cửa ra
        self.box((.55, .3, .15), 60, 200, 100, 188, 6)
        self.oval((1, .8, .3), 140, 285, 12, 12)
        self.text("CỬA RA", 110, 425, 24, (.35, .1, .05))
        self.box((.38, .18, .08), 1770, 200, 100, 140, 6)  # tủ chè, ấm trà
        self.line((.8, .6, .3), [1820, 205, 1820, 335], 1.5)
        self.oval((.9, .93, .95), 1788, 338, 46, 34)
        self.line((.9, .93, .95), [1830, 352, 1854, 368], 4)
        for x in (220, 920, 1320, 1700):              # chậu cây
            for dx, dy in ((-34, 60), (-16, 90), (4, 100), (24, 82), (36, 55)):
                self.line((.18, .5, .22), [x, 235, x + dx * .5, 235 + dy * .8, x + dx, 235 + dy], 4)
            self.tri((.7, .34, .18), x - 28, 245, x - 17, 200, x + 17, 200)
            self.tri((.7, .34, .18), x - 28, 245, x + 17, 200, x + 28, 245)

    def paint_table(self, i):
        ten = list(BAN.values())[i]
        for x in (40, 222):                           # chân bàn
            self.box((.26, .12, .05), x, 5, 18, 80, 5)
        self.box((.45, .22, .1), 15, 55, 250, 45, 14)
        self.line((.95, .75, .3), [28, 68, 252, 68], 2)
        self.oval((.3, .14, .06), 2, 68, 276, 66)
        self.oval((.95, .76, .3), 8, 76, 264, 56)
        self.oval(((.1, .5, .28), (.65, .12, .12), (.1, .32, .6), (.4, .18, .5))[i], 14, 80, 252, 48)
        if ten == "Bầu Cua":
            for k in range(6):
                x, y = 52 + k % 3 * 38, 88 + k // 3 * 18
                self.box((1, .97, .85), x, y, 34, 16, 3)
                self.oval(MAU_LV[k], x + 10, y + 2, 14, 12)
        if i < 2:                                     # đĩa, bát úp, xúc xắc
            self.oval((.92, .94, .97), 172, 92, 76, 24)
            self.oval((.2, .4, .75), 182, 100, 56, 40)
            self.oval((.6, .75, .95), 196, 126, 20, 9)
            for x in (62, 92, 122) if i else ():
                self.box((1, 1, .96), x, 96, 22, 22, 5)
                self.oval((.8, .1, .1), x + 7, 103, 8, 8)
        else:                                         # bài và xu
            for k in range(5):
                x = 62 + k * 27
                self.box((.2, .1, .1), x - 1, 91, 24, 34, 4)
                self.box((1, 1, .97), x, 92, 22, 32, 3)
                self.oval((.8, .1, .1) if k % 2 else (.1, .1, .1), x + 6, 102, 10, 11)
            for k in range(5):
                self.oval((.7, .5, .1), 206, 90 + k * 6, 30, 13)
                self.oval((1, .83, .3), 207, 92 + k * 6, 28, 10)

    def nguoi(self, k, x, y, flip=False, frame=None):
        tex = self.dan[k] if frame is None else frame
        self.oval((0, 0, 0, .25), x - 32, y + 4, 64, 14)
        self.stamp(tex, x - 70, y + (math.sin(self.clock * 2 + k) * 1.5 if frame is None else 0), 140, 200, flip)

    def bong_noi(self, chu, x, y):
        self.box((1, 1, .95, .95), x - 95, y, 190, 34, 14)
        self.tri((1, 1, .95, .95), x - 8, y + 1, x + 8, y + 1, x, y - 10)
        self.text(chu, x, y + 17, 17, (.2, .1, .05))

    def draw_nha(self):
        goc = W / 2 - self.cam()
        self.stamp(self.room_tex, goc - 120, 0, 1880, 720)
        for k in range(5):                            # đèn lồng đung đưa
            x = goc + 130 + k * 400
            s = math.sin(self.clock * 1.5 + k) * 6
            self.line((.3, .18, .08), [x, 650, x + s, 600], 1.5)
            self.oval((1, .7, .2, .18), x + s - 45, 528, 90, 90)
            self.oval((.88, .14, .1), x + s - 24, 550, 48, 52)
            self.box((1, .8, .25), x + s - 12, 542, 24, 9)
        for i, (bx, ten) in enumerate(BAN.items()):
            x = goc + bx
            if not -250 < x < W + 250:
                continue
            self.nguoi(i, x, 232, i % 2 == 1)         # người cầm cái
            self.stamp(self.ban_tex[i], x - 140, 185, 280, 180)
            self.box((.95, .76, .3), x - 93, 455, 186, 42, 12)
            self.box((.45, .14, .08), x - 89, 459, 178, 34, 9)
            self.text(ten.upper(), x, 476, 23, (1, .9, .5))
            side = -1 if i % 2 else 1
            self.nguoi(4 + i % 3, x + side * 155, 178, side == 1)   # khách
            if int(self.clock / 3 + i) % 4 == 0:
                cau = ("Cua! Cua đi!", "Tài hay xỉu đây?", "Cái thắng rồi!", "Ba tiên nè!")[i]
                self.bong_noi(cau, x + side * 155, 385)
        p = (self.clock * 80) % 3000                  # cô phục vụ đi qua lại
        wx, trai = (60 + p, False) if p < 1500 else (60 + 3000 - p, True)
        self.nguoi(0, goc + wx, 172, trai, self.di_bo[1][int(self.clock * 8) % 8])

    def draw_world(self):
        if self.trong in ("vuon", "nha_minh"):
            self.draw_vuon()
            return
        if self.trong == "dinh":
            self.draw_dinh()
            return
        if self.trong:
            self.draw_nha()
            return
        t = self.clock
        self.ve_troi()
        for i in range(4):
            self.stamp(self.cloud_tex, (i * 420 + t * 9 - self.cam() * .05) % 1600 - 200,
                       500 + i % 3 * 45, 180, 110)
        for i in range(5):
            bx, by = (t * 40 + i * 37) % 1500 - 100, 500 - abs(i - 2) * 18
            f = math.sin(t * 6 + i) * 8
            self.line((1, 1, 1), [bx - 14, by + f, bx, by, bx + 14, by + f], 1.6)
        for tex, w, par in self.layers:
            x = -((self.cam() * par - W / 2) % w)
            while x < W:
                self.stamp(tex, x, 0, w, tex.height)
                x += w
        for i, x in self.lap(CHU_KY):
            for k in range(10):                       # gợn nước
                wx = x + AO[0] + (k * 137 + t * 18) % (AO[1] - AO[0] - 40)
                wy = 15 + k * 41 % 100
                self.line((1, 1, 1, .3), [wx, wy, wx + 34, wy], 1)
            self.draw_npc(x + NPC)
            self.draw_pho(x)
            p = (t * 45) % 1400
            self.nguoi(4, x + 900 + (p if p < 700 else 1400 - p), 186, p >= 700, self.di_bo[0][int(t * 7) % 8])
            if BAT_NHA_CHOI:
                self.box((.55, .12, .08), x + NHA - 85, 432, 170, 36, 10)
                self.text("NHÀ CHƠI", x + NHA, 450, 22, (1, .9, .5))

    def draw_player(self):
        x, y, d = self.x_nv - self.cam() + W / 2, 155 if self.trong in ("dinh", "vuon", "nha_minh", "dong") else 90 if self.trong else 185, self.huong
        moving = self.state == "di" and any(n in ("trai", "phai") for n in self.held.values())
        frame = int(self.walk * 8 / (2 * math.pi)) % 8 if moving else 0
        xe = self.di_xe if not self.trong and self.state not in ("nap", "cho", "keo") else None
        self.oval((0, 0, 0, .25), x - (80 if xe else 34), y - 3, 160 if xe else 68, 16)
        if xe:
            y, frame = y + 30, 0
        y += abs(math.sin(self.walk)) * 4 if moving else math.sin(self.clock * 2) * 1.5
        self.stamp(self.walk_tex[frame], x - 70, y, 140, 200, d != 1)
        busy = self.state in ("nap", "cho", "keo")
        size = self.co_ca(self.hold) if self.hold else 0

        def arm(*pts):
            self.line((.16, .08, .05), list(pts), 8)
            self.line((.58, .3, .15), list(pts), 6)
            self.oval((1, .83, .66), pts[-2] - 7, pts[-1] - 7, 14, 14)

        if size > 130:                                # cá to: giơ qua đầu
            fy = y + 195 + size * .14
            for s in (-1, 1):
                arm(x + s * 18, y + 92, x + s * 65, y + 125, x + s * 58, fy - size * .06)
            self.draw_fish(x, fy, size, self.hold["ten"], d)
        else:
            hand = (x + d * 34, y + 70) if busy or self.hold else (x + d * 14, y + 56)
            if self.hold:
                self.draw_fish(x + d * (30 + size * .3), y + 66, size, self.hold["ten"], d)
            if xe and not self.hold:
                hand = (x + d * 30, y + 60)
            arm(x + d * 10, y + 93, *hand)
        if xe:
            self.ve_xe(xe, x, 209, d, self.walk * 3)
            if moving:
                for k in range(3):                            # khói bụi
                    p = (self.clock * 2 + k / 3) % 1
                    self.oval((.9, .85, .75, .5 * (1 - p)), x - d * (75 + p * 60), 190 + p * 30, 12 + p * 18, 12 + p * 18)
        if self.hold:
            top = y + 200 + (size * .3 if size > 130 else 0)
            self.text(f"{self.ten_ca(self.hold)} {self.hold['kg']} kg", x, min(top, 605), 20, (.1, .1, .1))
        if busy:
            tip = (x + d * 115, y + 170)
            self.line((.42, .24, .08), [x + d * 34, y + 70, x + d * 80, y + 135, *tip], 3)
            if self.state != "nap":
                bx, by = x + d * (130 + self.power * 170), 100 + math.sin(self.clock * 4) * 4
                self.line((1, 1, 1, .8), [*tip, bx, by], 1)
                w = 18 + (self.clock * 30) % 34
                Color(1, 1, 1, .5)
                Line(ellipse=(bx - w, by - w * .3, w * 2, w * .6), width=1)
                self.oval((.95, .95, .95), bx - 9, by - 9, 18, 18)
                self.oval((.92, .12, .1), bx - 9, by - 2, 18, 14)

    def draw_ui(self):
        # tờ tiền xanh + số dư ở góc trên trái
        self.box((0, 0, 0, .45), 15, 635, 330, 65, 14)
        self.box((.2, .6, .35), 28, 648, 74, 40, 4)
        self.oval((.7, .9, .7), 52, 653, 27, 30)
        self.text("VNĐ", 65, 668, 14, (.05, .3, .15))
        self.text(tien(self.money), 115, 668, 28, center=False)
        labels = {"tuongtac": self.nhan_nut(), "trai": "<  TRÁI",
                  "phai": "PHẢI  >", "balo": f"BALO ({len(self.bag)})"}
        for name, (x, y, w, h) in self.buttons.items():
            a = .8 if name in self.held.values() else .45
            self.box((0, 0, 0, .3), x + 3, y - 5, w, h, 26)
            self.box((.98, .8, .42), x, y, w, h, 26)
            self.box((.45, .26, .12, 1 if a > .5 else .88), x + 4, y + 4, w - 8, h - 8, 22)
            self.text(labels[name], x + w / 2, y + h / 2, 24)
        self.text("Bản 4.0", W / 2, 700, 18, (1, 1, 1))
        if self.msg_t > 0:
            self.text(self.msg, W / 2, 565 if self.trong == "vuon" else 600, 28, (.1, .1, .1))
        if self.state == "nap":
            self.box((0, 0, 0, .5), 520, 420, 240, 26, 8)
            self.box((1 - self.power, .9, .2), 524, 424, 232 * self.power, 18)
        elif self.state == "cho":
            sx, sy = self.shake
            self.oval((1, 1, 1, .9), sx - 50, sy - 50, 100, 100)
            self.text("LẮC", sx, sy, 30, (.1, .3, .6))
        elif self.state == "keo":
            x, w = 290, 700
            self.box((0, 0, 0, .7), x - 10, 420, w + 20, 150, 16)
            self.text(f"{'CÁ RẤT TO! ' if self.db else ''}Cá {self.fish[1].lower()} cắn câu! Giữ: sang phải, thả: sang trái",
                      W / 2, 545, 22, self.fish[7])
            self.box((.15, .2, .3), x, 470, w, 50)
            self.box((.9, .9, .9, .65), x + (self.bar - self.bar_w / 2) * w, 470,
                     self.bar_w * w, 50)
            self.box((1, .45, .1), x + self.pos_ca * w - 7, 465, 14, 60, 4)
            self.box((.3, .3, .3), x, 438, w, 16)
            self.box((.3, .9, .3), x, 438, w * max(0, min(1, self.progress)), 16)
        if self.moi and self.moi_t > 0 and self.state == "di" and not self.mo_balo:
            c = self.moi
            self.box((0, 0, 0, .75), 320, 260, 640, 350, 22)
            self.text("BẠN CÂU ĐƯỢC", W / 2, 580, 24, (1, .9, .5))
            self.draw_fish(W / 2, 440, min(460, max(110, self.co_ca(c) * 1.3)), c["ten"], 1)
            self.text(f"{self.ten_ca(c)} ({c['hiem']})", W / 2, 325, 28)
            self.text(f"{c['kg']} kg - {tien(c['gia'])}", W / 2, 288, 24, (.6, 1, .6))
        if self.state == "ban":
            self.draw_ban()
        self.draw_bang()

    def nhan_nut(self):
        if self.state == "nap":
            return "THẢ ĐỂ\nQUĂNG"
        if self.state == "cho":
            return "THU CẦN"
        if self.state == "keo":
            return "GIỮ KÉO"
        if self.state in ("noi", "xe", "cam", "be", "rau"):
            return "ĐÓNG"
        if self.state == "ban":
            return "ĐÓNG"
        if self.trong == "nha_minh":
            return self.cho_dung()
        if self.trong == "vuon":
            if self.x_nv < 240:
                return "RA NGOÀI"
            return "HÁI XOÀI" if self.trong == "vuon" and abs(self.x_nv - CAY_XOAI) <= 150 else "TƯƠNG TÁC"
        if not self.trong and abs(self.x_nv - NHA_MINH) < 90:
            return "VÀO NHÀ"
        if not self.trong and abs(self.x_nv - NHA_BA) < 90:
            return "VÀO VƯỜN"
        if self.trong == "dinh":
            return "RA NGOÀI" if self.x_nv < 190 else ("ĐÃ CÚNG" if self.ngay_cung == self.ngay else "CÚNG") if abs(self.x_nv - 640) <= 170 else "TƯƠNG TÁC"
        if self.gan_dinh():
            return "VÀO ĐÌNH"
        if self.trong:
            return "CHƠI" if self.ban_gan() else "RA NGOÀI" if self.x_nv < 100 else "TƯƠNG TÁC"
        if abs(self.x_nv - TIEM_XE) < 150:
            return "MUA XE"
        if abs(self.x_nv - TIEM_CAM) < 150:
            return "BÁN XE"
        if self.gan_nha():
            return "VÀO NHÀ"
        return "CÂU CÁ" if self.gan_ao() else "NÓI CHUYỆN" if self.gan_cho() else "TƯƠNG TÁC"

    def draw(self):
        s, ox, oy = self.view()
        self.canvas.clear()
        with self.canvas:
            PushMatrix()
            Translate(ox, oy, 0)
            Scale(s, s, 1)
            self.draw_world()
            self.draw_player()
            if self.trong == "vuon":
                self.ve_cho()
                phu = self.mau_troi()[2]
                self.box((*phu[:3], phu[3] * .55), 0, 0, W, H)
                if phu[3] > .3:                       # đom đóm trong vườn
                    for k in range(22):
                        fx = k * 131 % W + math.sin(self.clock + k) * 30
                        fy = 100 + k * 67 % 300 + math.sin(self.clock * 1.7 + k) * 18
                        self.oval((.85, 1, .35, .25), fx - 9, fy - 9, 18, 18)
                        self.oval((1, 1, .6, .9), fx - 3, fy - 3, 6, 6)
            if not self.trong:
                self.ve_dem()
            if self.trong == "dinh" and self.cung_t > 0:
                self.hieu_ung_cung()
            self.draw_ui()
            if self.state != "ban":
                self.hud_ngay()
            if self.trong == "vuon" and not self.mo_balo:
                self.bao_cho()
            PopMatrix()
            Color(0, 0, 0)                            # viền đen nếu khác tỉ lệ
            if ox > 0:
                Rectangle(pos=(0, 0), size=(ox, self.height))
                Rectangle(pos=(self.width - ox, 0), size=(ox, self.height))
            if oy > 0:
                Rectangle(pos=(0, 0), size=(self.width, oy))
                Rectangle(pos=(0, self.height - oy), size=(self.width, oy))


# =============== TUỔI THƠ, GIA ĐÌNH, MÙA, LỄ TẾT, SỔ KỶ NIỆM ===============
NAM = 90                       # 1 năm trong game = 90 ngày
# khóa: (tên, hồi tưởng)
KY_NIEM = {
    "quan": ("Ô ăn quan", "Mấy viên sỏi, vài nét gạch trên sân,\nmà ngồi tới lúc má gọi vẫn chưa chịu về."),
    "dieu": ("Thả diều", "Sợi chỉ căng trên tay, gió đồng lồng lộng.\nHồi đó cứ tưởng diều bay tới được mây."),
    "bep": ("Nhóm bếp củi", "Khói cay xè mắt. Má cười:\n“Lửa cũng phải thương nó mới chịu cháy.”"),
    "nuoc": ("Gánh nước", "Về tới nhà còn có nửa thùng,\nông vẫn khen: “Cháu ông giỏi quá!”"),
    "vit": ("Lùa vịt", "Một con lạc bầy là cả buổi chiều chạy đồng."),
    "com": ("Bữa cơm nhà", "Cá kho, canh chua, đủ mặt cả nhà.\nLớn rồi mới biết bữa đó quý cỡ nào."),
    "mua": ("Tắm mưa", "Chạy chân trần giữa mưa rào,\ntối về hắt hơi mà vẫn cười."),
    "dien": ("Mùa nước nổi", "Xuồng nhỏ len giữa bông điên điển vàng rực."),
    "lua": ("Mót lúa", "Từng bông lúa sót, má dạy: hạt gạo là hạt ngọc."),
    "trungthu": ("Rước đèn", "Đèn ông sao chao nghiêng,\ncả xóm con nít nối đuôi nhau."),
    "tet": ("Tết quê", "Thức canh nồi bánh tét rồi ngủ quên.\nSáng ra thấy bao lì xì dưới gối."),
}
CHUYEN = (
    ("Cây khế", "Người em nghèo chỉ có cây khế.", "Chim lạ ăn khế, hẹn trả bằng vàng.",
     "Em may túi nhỏ nên về bình an.", "Anh tham may túi to, rơi xuống biển."),
    ("Chú Cuội", "Cuội tìm được cây thuốc quý.", "Một hôm cây bật gốc bay lên trời.",
     "Cuội níu rễ, bay theo tới cung trăng.", "Rằm nhìn lên, con thấy Cuội ngồi đó."),
)


def mua_cua(ngay):
    d = (ngay - 1) % NAM + 1
    if d <= 3:
        return "tet", "Tết"
    if 65 <= d <= 67:
        return "trungthu", "Trung thu"
    if d <= 30:
        return "nang", "Mùa nắng"
    if d <= 55:
        return "mua", "Mùa mưa"
    if d <= 70:
        return "dien", "Nước nổi"
    return "lua", "Mùa gặt"


def quan_moi():
    return [5] * 5 + [0] + [5] * 5 + [0], {5: 1, 11: 1}


def quan_di(dan, quan, i, huong):
    """Rải từ ô i; trả về số điểm ăn được."""
    tay, dan[i] = dan[i], 0
    while True:
        while tay:
            i = (i + huong) % 12
            dan[i] += 1
            tay -= 1
        j = (i + huong) % 12
        if j not in (5, 11) and dan[j]:
            tay, dan[j], i = dan[j], 0, j
            continue
        an = 0
        while True:
            j, k = (i + huong) % 12, (i + 2 * huong) % 12
            if dan[j] or quan.get(j) or not (dan[k] or quan.get(k)):
                return an
            an += dan[k] + 10 * quan.get(k, 0)
            dan[k], i = 0, k
            if k in quan:
                quan[k] = 0


def quan_rai_lai(dan, diem, ben):
    o = range(5) if ben == 0 else range(6, 11)
    if not any(dan[i] for i in o):
        for i in o:
            dan[i] = 1
        diem[ben] -= 5


def quan_may(dan, quan):
    def an(nuoc):
        return quan_di(dan[:], dict(quan), *nuoc), random.random()
    return max(((i, h) for i in range(6, 11) if dan[i] for h in (1, -1)), key=an)


def tao_am(thu_muc):
    """Tự tổng hợp âm thanh: gà gáy, rao kẹo, xe đạp, xe máy."""
    import struct
    import wave
    R = 22050

    def not_(f0, f1, dai, to=.35):
        pha, ra = 0, []
        for n in range(int(R * dai)):
            p = n / (R * dai)
            pha += 2 * math.pi * (f0 + (f1 - f0) * p) / R
            ra.append(to * math.sin(math.pi * p) * (math.sin(pha) + .3 * math.sin(2 * pha)))
        return ra

    def chuong():                     # chuông xe đạp “kính coong”
        n = int(R * .5)
        return [.4 * math.exp(-7 * i / R) * (math.sin(2 * math.pi * 2093 * i / R) + .6 * math.sin(2 * math.pi * 2637 * i / R))
                * (.6 + .4 * math.sin(2 * math.pi * 30 * i / R)) for i in range(n)]

    def may(dai, qua=False):          # máy nổ “bạch bạch”; qua=True: xe chạy ngang
        ra, loc = [], 0
        for i in range(int(R * dai)):
            t = i / R
            nhip = (t * 26) % 1
            loc += (random.uniform(-1, 1) - loc) * .15
            v = math.exp(-5 * nhip) * (.5 * math.sin(2 * math.pi * 85 * t) + .5 * loc)
            ra.append(v * (math.sin(math.pi * t / dai) if qua else .6))
        return ra
    im = [0] * 2000
    xich = []
    for i in range(8):                # xích xe lách cách
        xich += [random.uniform(-.25, .25) * math.exp(-i2 / 60) for i2 in range(int(R * .125))]
    am = {
        "ga": not_(500, 800, .18) + im + not_(700, 950, .18) + im + not_(1000, 620, .8),
        "keo": (not_(1568, 1568, .15) + im + not_(1318, 1318, .25) + im) * 3,
        "chuong": chuong() + chuong(), "xich": xich, "may": may(1.0), "may_qua": may(3.0, True),
    }
    ra = {}
    for ten, mau in am.items():
        duong = os.path.join(thu_muc, "am2_%s.wav" % ten)
        with wave.open(duong, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(R)
            w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, v)) * 32000)) for v in mau))
        ra[ten] = SoundLoader.load(duong)
    return ra


CONG = 200                  # biển “Ra đồng” ở đầu làng
DONG = 5600                 # bề rộng khu đồng quê (nới để các khu thoáng & tự nhiên hơn)
# vị trí: (khóa, bảng tên, người đứng đó, màu áo, chữ trên nút)
KHU = {
    320:  ("so",     "RƯƠNG KỶ NIỆM", None,  None,            "MỞ SỔ"),
    780:  ("bep",    "BẾP NHÀ",        "Má",  (.6, .25, .45),  "NHÓM BẾP"),
    1320: ("nuoc",   "GIẾNG NƯỚC",     "Ông", (.4, .4, .45),   "MÚC NƯỚC"),
    1900: ("vit",    "CHUỒNG VỊT",     "Ba",  (.2, .35, .6),   "LÙA VỊT"),
    2480: ("quan",   "SÂN Ô ĂN QUAN",  "Tí",  (.8, .4, .1),    "CHƠI"),
    3020: ("com",    "MÂM CƠM",        "Bà",  (.35, .45, .3),  "ĂN CƠM"),
    3640: ("dieu",   "GÒ THẢ DIỀU",    None,  None,            "THẢ DIỀU"),
    4220: ("lua",    "RUỘNG LÚA",      None,  None,            "MÓT LÚA"),
    4800: ("dien",   "ĐẦM SEN",        None,  None,            "HÁI BÔNG"),
    5340: ("hoi",    "GỐC ĐA",         None,  None,            "VUI CHƠI"),
}


class LangTuoiTho(Game):
    def __init__(self, save_path, **kw):
        self.kn_path = save_path + ".kn"
        self.so, self.lam, self.q, self.viec, self.ui2 = [], {}, None, None, []
        try:
            with open(self.kn_path, encoding="utf-8") as f:
                d = json.load(f)
            self.so, self.lam = d["so"], d["lam"]
        except (OSError, ValueError, KeyError):
            pass
        self.am = tao_am(os.path.dirname(save_path) or ".")
        for k in ("may", "xich"):
            if self.am[k]:
                self.am[k].loop = True
        self.am_t, self.ngay_cu, self.chay = 10, None, None
        self.dong_tex = None
        super().__init__(save_path, **kw)

    def bake_all(self):
        super().bake_all()
        self.dong_tex = self.bake(DONG, 540, self.paint_dong_nen)

    def keu(self, ten):
        if self.am.get(ten):
            self.am[ten].play()

    def tieng_xe(self, ten):
        if ten != self.chay:
            if self.chay and self.am[self.chay]:
                self.am[self.chay].stop()
            self.chay = ten
            if ten:
                self.keu(ten)

    def xong(self, khoa, thuong=0):
        chu = "Vui quá!"
        if self.lam.get(khoa) != self.ngay:
            self.lam[khoa] = self.ngay
            self.money += thuong
            chu += " Được " + tien(thuong) if thuong else ""
        self.q, self.viec, self.state = None, None, "di"
        if khoa not in self.so:
            self.so.append(khoa)
            self.mo_so(len(self.so) - 1)
        self.say(chu, 3)
        with open(self.kn_path, "w", encoding="utf-8") as f:
            json.dump({"so": self.so, "lam": self.lam}, f)
        self.save()

    def mo_so(self, i):
        self.state, self.q = "q", {"loai": "trang", "i": i}

    def dong(self):
        self.q, self.state = None, "di"

    # ----- đi lại và tương tác -----
    def bien(self):
        return (0, DONG) if self.trong == "dong" else super().bien()

    def khu_gan(self):
        return next((x for x in KHU if abs(self.x_nv - x) < 120), None)

    def interact(self):
        if self.state == "q":
            return self.dong()
        if self.state == "di" and not self.trong and abs(self.x_nv - CONG) < 90:
            self.x_ngoai, self.x_nv, self.trong, self.hold = self.x_nv, 130.0, "dong", None
            return self.say("Đồng quê: đi sang phải, gặp ai thì lại gần", 4)
        if self.state != "di" or self.trong != "dong":
            return super().interact()
        v, x = self.viec, self.khu_gan()
        if self.x_nv < 120:
            self.x_nv, self.trong, self.viec = self.x_ngoai, False, None
        elif v and v["loai"] in ("bep", "dieu"):
            v["v"] = min(1, v["v"] + .11)
        elif v and v["loai"] == "com":
            v["n"] += 1
            if v["n"] >= 4:
                self.xong("com")
        elif v and v["loai"] == "nuoc":
            if x == 780:
                self.xong("nuoc", 8000)
            else:
                self.say("Gánh về bếp cho Má (bên trái)")
        elif v and "vat" in v:
            gan = [a for a in v["vat"] if abs(a - self.x_nv) < 75]
            if gan:
                v["vat"].remove(gan[0])
                if not v["vat"]:
                    self.xong(v["loai"], {"tet": 100000, "lua": 15000, "dien": 15000}.get(v["loai"], 0))
        elif x is not None:
            self.bat_dau(KHU[x][0], x)

    def bat_dau(self, k, x):
        ma = mua_cua(self.ngay)[0]
        if k == "so":
            return self.mo_so(len(self.so) - 1)
        if k == "quan":
            dan, quan = quan_moi()
            self.state, self.q = "q", {"loai": "quan", "dan": dan, "quan": quan, "diem": [0, 0],
                                       "chon": None, "loi": "Chọn ô hàng dưới rồi chọn hướng rải"}
            return
        if k == "com" and not 17 <= self.gio_game() <= 23:
            return self.say("Bà: Chiều tối (17 giờ) về ăn cơm nghe con")
        if k == "hoi":
            if ma not in ("mua", "tet", "trungthu"):
                return self.say("Đợi mùa mưa, Trung thu hay Tết rồi ra đây chơi")
            k = ma
        if k in ("lua", "dien") and ma != k:
            return self.say("Chưa tới %s con ơi" % ("mùa gặt" if k == "lua" else "mùa nước nổi"))
        self.viec = {"loai": k, "v": .5, "t": 0, "n": 0, "x": x}
        if k in ("lua", "dien", "mua", "tet", "trungthu"):
            self.viec["vat"] = [x + d for d in (-185, -95, 10, 105, 185)]
            self.say("Đi tới từng món rồi bấm NHẶT")
        elif k == "vit":
            self.viec["vit"] = [random.uniform(x - 320, x - 140) for _ in range(5)]
            self.say("Đi phía sau, đàn vịt sẽ chạy vào chuồng bên phải", 4)
        elif k == "nuoc":
            self.say("Gánh nước về cho Má ở bếp", 4)

    def nhan_nut(self):
        if self.state == "q":
            return "ĐÓNG"
        if self.state == "di" and not self.trong and abs(self.x_nv - CONG) < 90:
            return "RA ĐỒNG"
        if self.trong != "dong":
            return super().nhan_nut()
        if self.x_nv < 120:
            return "VỀ LÀNG"
        v, x = self.viec, self.khu_gan()
        if v:
            return {"bep": "THỔI LỬA", "dieu": "GIẬT DÂY", "com": "BÀ KỂ TIẾP", "nuoc": "ĐỔ NƯỚC",
                    "vit": "ĐANG LÙA"}.get(v["loai"], "NHẶT")
        return KHU[x][4] if x else "TƯƠNG TÁC"

    def update(self, dt):
        if self.ngay != self.ngay_cu:
            self.ngay_cu = self.ngay
            self.keu("ga")
        di = self.state == "di" and any(n in ("trai", "phai") for n in self.held.values())
        xe = self.di_xe if di and not self.trong else None
        self.tieng_xe(("xich" if xe == "xedap" else "may") if xe else None)
        self.am_t -= dt
        if self.am_t <= 0:
            self.am_t = random.uniform(15, 30)
            if not self.trong:
                self.keu(random.choice(("chuong", "may_qua", "keo")))
        v = self.viec
        if v and self.state == "di":
            k, dt2 = v["loai"], min(dt, 1 / 30)
            vx = v["x"]
            if k != "nuoc" and abs(self.x_nv - vx) > 520:
                self.viec = None
                self.say("Con bỏ dở rồi, lại đó làm tiếp nha")
            elif k in ("bep", "dieu"):
                v["v"] = max(0, v["v"] - dt2 * .22)
                v["t"] = v["t"] + dt2 if .45 < v["v"] < .75 else max(0, v["t"] - dt2)
                if v["t"] > 6:
                    self.xong(k, 5000)
            elif k == "vit":
                v["vit"] = [min(vx + 130, max(vx - 460, a + 420 * dt2 * (1 if a > self.x_nv else -1)))
                            if abs(a - self.x_nv) < 115 and a < vx - 20 else a for a in v["vit"]]
                if all(a >= vx - 20 for a in v["vit"]):
                    self.xong("vit", 10000)
        super().update(dt)

    def on_touch_down(self, touch):
        if self.state == "q":
            s, ox, oy = self.view()
            x, y = (touch.x - ox) / s, (touch.y - oy) / s
            for bx, by, bw, bh, ham in reversed(self.ui2):
                if bx <= x <= bx + bw and by <= y <= by + bh:
                    ham()
                    break
            return True
        return super().on_touch_down(touch)

    def nut2(self, x, y, w, h, chu, ham, mau=(.62, .38, .18), size=22):
        self.box(mau, x, y, w, h, 12)
        self.text(chu, x + w / 2, y + h / 2, size)
        self.ui2.append((x, y, w, h, ham))

    def danh(self, huong):
        q = self.q
        dan, quan, diem = q["dan"], q["quan"], q["diem"]
        a = quan_di(dan, quan, q["chon"], huong)
        diem[0] += a
        q["chon"], loi = None, "Con ăn %d" % a
        if any(dan[5::6]) or any(quan.values()):
            quan_rai_lai(dan, diem, 1)
            b = quan_di(dan, quan, *quan_may(dan, quan))
            diem[1] += b
            loi += ", thằng Tí ăn %d" % b
        if not (dan[5] or dan[11] or any(quan.values())):
            diem[0] += sum(dan[:5])
            diem[1] += sum(dan[6:11])
            self.xong("quan", 10000 if diem[0] > diem[1] else 2000)
            return self.say("Con %d - Tí %d" % tuple(diem), 5)
        quan_rai_lai(dan, diem, 0)
        q["loi"] = loi

    # ----- tranh vẽ -----
    def nguoi_nha(self, x, y, ao, k=1.0, toc=(.12, .08, .06)):
        self.oval((0, 0, 0, .22), x - 26 * k, y - 4, 52 * k, 12 * k)
        for d in (-14, 4):
            self.box((.2, .16, .14), x + d * k, y, 10 * k, 24 * k)
        self.box(ao, x - 22 * k, y + 20 * k, 44 * k, 55 * k, 14)
        self.oval((.95, .76, .58), x - 20 * k, y + 70 * k, 40 * k, 40 * k)
        self.oval(toc, x - 21 * k, y + 94 * k, 42 * k, 20 * k)
        for d in (-7, 7):
            self.oval((.1, .05, .05), x + d * k - 3, y + 88 * k, 6, 6)

    def vat_ve(self, loai, x, y):
        if loai == "vit":
            self.oval((0, 0, 0, .18), x - 24, y - 22, 48, 10)
            self.oval((1, .96, .85), x - 30, y - 18, 56, 36)
            self.oval((1, .96, .85), x + 8, y + 2, 28, 28)
            self.tri((1, .6, .1), x + 32, y + 20, x + 50, y + 14, x + 32, y + 8)
            self.oval((0, 0, 0), x + 22, y + 18, 5, 5)
        elif loai in ("dien", "mua"):
            mau = (1, .84, .1) if loai == "dien" else (.6, .82, 1)
            for k in range(5):
                self.oval(mau, x - 10 + 14 * math.cos(k * 1.26), y - 10 + 14 * math.sin(k * 1.26), 20, 20)
        elif loai == "lua":
            for k in range(-2, 3):
                self.line((.8, .65, .2), [x, y - 30, x + k * 9, y + 10], 2)
                self.oval((1, .82, .3), x + k * 9 - 5, y + 6, 10, 20)
        elif loai == "trungthu":
            p = [(x + r * math.sin(k * math.pi / 5), y + r * math.cos(k * math.pi / 5))
                 for k in range(10) for r in [34 if k % 2 == 0 else 14]]
            self.poly((1, .25, .15), [(x, y)] + p + p[:1])
            self.line((1, .85, .3), [x, y - 14, x, y - 50], 3)
        else:
            self.box((.85, .08, .06), x - 22, y - 32, 44, 64, 6)
            self.oval((1, .82, .25), x - 11, y - 8, 22, 22)

    def tranh(self, khoa, x, y):
        self.box((.62, .85, .98), x - 190, y - 20, 380, 200, 16)
        self.box((.42, .68, .28), x - 190, y - 20, 380, 60, 16)
        self.oval((1, .85, .3), x + 120, y + 115, 46, 46)
        self.nguoi_nha(x - 70, y + 10, (.6, .35, .2))
        if khoa in ("com", "bep", "quan"):
            self.nguoi_nha(x + 70, y + 10, (.45, .2, .5))
            self.oval((.75, .5, .25), x - 55, y + 5, 110, 36)
        elif khoa == "dieu":
            self.line((1, 1, 1), [x - 50, y + 65, x + 50, y + 130], 1.5)
            self.poly((.95, .3, .2), [(x + 50, y + 165), (x + 85, y + 130), (x + 50, y + 95), (x + 15, y + 130)])
        elif khoa == "nuoc":
            self.line((.4, .25, .1), [x - 130, y + 75, x - 10, y + 75], 5)
            for d in (-135, -30):
                self.box((.55, .6, .65), x + d, y + 25, 34, 34, 6)
        else:
            for d in (30, 100):
                self.vat_ve(khoa, x + d, y + 45)

    # ----- khu đồng quê: nền nướng sẵn + lớp chuyển động -----
    def paint_dong_nen(self):
        # Đồi núi xa & lũy tre nối tiếp theo bề rộng DONG
        for i in range(-1, DONG // 360 + 2):
            x = i * 360
            h = 120 + (i * 53) % 70
            self.oval((.44, .62, .72), x - 260, 220 - h, 520, h * 2)
        for i in range(-1, DONG // 240 + 2):
            x = i * 240
            self.oval((.26, .48, .26), x - 150, 195, 310, 145)
        # Thảm cỏ đồng bằng + đường đất chính + viền đá/cỏ
        self.grad("dong_co", (.19, .43, .17), (.54, .76, .28), 0, 0, DONG, 250)
        for i in range(0, DONG, 260):
            self.oval((.36, .6, .21, .35), i - 90, 182, 230, 56)
        self.box((.58, .41, .24), 0, 154, DONG, 54)
        self.box((.84, .67, .43), 0, 162, DONG, 38)
        # Cọc rào tre & bụi cỏ/hoa rải đều giữa các khu
        rnd = random.Random(42)
        for x in range(80, DONG - 80, 190):
            if any(abs(x - kx) < 165 for kx in KHU):
                continue
            self.line((.62, .45, .22), [x, 198, x, 248], 6)
            self.line((.5, .34, .16), [x - 45, 224, x + 45, 224], 3)
        for _ in range(260):
            x, y = rnd.uniform(20, DONG - 20), rnd.uniform(8, 146)
            self.oval((.64, .49, .32, .7), x, 166 + y % 28, 9, 4)
            self.line((.19, .46, .14), [x - 7, y + 10, x, y, x + 2, y + 15, x, y, x + 8, y + 9], 1)
            if rnd.random() < .22:
                c = rnd.choice([(1, .95, .4), (1, .62, .78), (.97, .97, 1)])
                for dx, dy in ((-4, 0), (4, 0), (0, 4), (0, -4)):
                    self.oval(c, x + 10 + dx, y + 12 + dy, 7, 7)
                self.oval((.95, .65, .1), x + 11, y + 13, 5, 5)
        # Cây dừa, đống rơm, bờ ruộng xen kẽ giữa các khu
        for x, cao in ((120, 190), (1610, 215), (3320, 200), (5520, 220)):
            self.cay_dua(x, cao)
        self.dong_rom(2180)
        for x in (1060, 2750, 3920, 4510, 5060):
            self.cay_tre(x, x // 100)

    def canh_khu(self, k, x, ma):
        go, nau = (.45, .27, .12), (.6, .42, .22)
        if k == "so":
            self.oval((0, 0, 0, .22), x - 64, 164, 128, 18)
            self.box(go, x - 55, 170, 110, 70, 8)
            self.box(nau, x - 60, 235, 120, 24, 10)
            self.box((.95, .76, .3), x - 48, 202, 96, 6, 3)
            self.oval((1, .82, .25), x - 9, 210, 18, 22)
        elif k in ("bep", "com"):                     # nhà lá có hiên & bậc thềm
            self.box((.48, .45, .4), x - 148, 172, 296, 16, 4)
            self.box((.88, .72, .46), x - 130, 186, 260, 162)
            self.box((0, 0, 0, .14), x - 130, 326, 260, 22)
            self.tri((.58, .45, .2), x - 182, 344, x + 182, 344, x, 462)
            self.box(go, x - 42, 186, 84, 115, 6)
            for dx in (-112, 104):
                self.box(go, x + dx, 186, 9, 158)
        if k == "bep":
            self.box((.5, .25, .18), x + 80, 166, 112, 46, 8)
            self.oval((.12, .12, .12), x + 98, 202, 74, 42)
            self.box((.55, .3, .2), x - 188, 166, 62, 76, 24)
            for n in range(4):                         # khói bếp bay lên
                p = (self.clock * .24 + n / 4) % 1
                sx = x + 135 + math.sin(p * 7 + n) * 18 + p * 26
                self.oval((.92, .92, .95, .25 * (1 - p)), sx - 8 - p * 12, 248 + p * 135, 16 + p * 24, 14 + p * 18)
        elif k == "nuoc":
            self.oval((.55, .55, .55), x - 82, 160, 164, 76)
            self.oval((.2, .45, .7), x - 62, 190, 124, 36)
            for g in range(3):
                r = ((self.clock * .45 + g / 3) % 1)
                Color(1, 1, 1, .35 * (1 - r))
                Line(ellipse=(x - 24 * r, 208 - 8 * r, 48 * r, 16 * r), width=1.1)
            for d in (-72, 64):
                self.box(go, x + d, 200, 9, 140)
            self.tri((.6, .2, .12), x - 104, 336, x + 104, 336, x, 405)
        elif k == "vit":
            self.box((.52, .34, .18), x - 10, 164, 212, 10, 4)
            for i in range(9):
                self.box(nau, x + i * 22, 170, 8, 68)
            self.box(nau, x, 212, 186, 8)
            self.tri((.64, .32, .15), x - 12, 236, x + 206, 236, x + 97, 286)
            if not (self.viec and "vit" in self.viec):
                for i in range(4):
                    self.vat_ve("vit", x - 175 + i * 52 + 12 * math.sin(self.clock + i), 186)
        elif k == "quan":
            self.box((.76, .66, .46), x - 134, 124, 268, 72, 12)
            for i in range(6):
                self.line((1, .95, .8), [x - 125 + i * 50, 130, x - 125 + i * 50, 190], 2)
            for y in (130, 160, 190):
                self.line((1, .95, .8), [x - 125, y, x + 125, y], 2)
        elif k == "dieu":
            self.oval((.4, .64, .22), x - 230, 74, 460, 176)
            self.oval((.52, .75, .29), x - 170, 86, 340, 118)
            if not (self.viec and self.viec["loai"] == "dieu"):
                dx, dy = x + 75 + 34 * math.sin(self.clock), 485 + 16 * math.sin(self.clock * 2)
                self.line((1, 1, 1, .7), [x - 40, 226, dx, dy], 1.2)
                self.poly((.95, .3, .2), [(dx, dy + 45), (dx + 32, dy), (dx, dy - 45), (dx - 32, dy)])
                self.line((1, .82, .25), [dx, dy - 45, dx - 18, dy - 88], 2.5)
        elif k == "lua":
            mau = (.9, .72, .25) if ma == "lua" else (.3, .65, .2)
            self.box((.42, .28, .14), x - 210, 156, 420, 16, 6)
            for i in range(42):
                gx = x - 202 + i * 10
                self.line(mau, [gx, 166, gx + 7 * math.sin(self.clock * 1.4 + i), 204 + i * 7 % 26], 3)
        elif k == "dien":
            self.oval((.48, .38, .24), x - 224, 90, 448, 142)
            self.oval((.24, .56, .74), x - 210, 98, 420, 126)
            for i in range(8):
                px, py = x - 172 + i * 47, 126 + i * 29 % 58 + math.sin(self.clock * 1.5 + i) * 3
                self.oval((.2, .55, .3), px, py, 42, 18)
                self.oval((1, .65, .75), px + 13, py + 8, 16, 16)
        elif k == "hoi":
            self.oval((0, 0, 0, .22), x - 85, 162, 170, 20)
            self.box(go, x - 32, 170, 64, 205, 18)
            for dx, dy, r in ((-95, 372, 92), (0, 426, 118), (95, 368, 92), (0, 358, 84)):
                self.oval((.18, .45, .2), x + dx - r, dy - r, 2 * r, 2 * r)
            if ma in ("tet", "trungthu"):
                for dx in (-100, -40, 40, 100):
                    s = math.sin(self.clock * 1.6 + dx) * 4
                    self.oval((.9, .15, .1), x + dx - 13 + s, 270, 26, 32)

    def draw_world(self):
        if self.trong != "dong":
            super().draw_world()
            if not self.trong:                        # biển chỉ đường ra đồng
                x = CONG - self.cam() + W / 2
                self.box((.4, .25, .12), x - 6, 180, 12, 130)
                self.box((.62, .4, .18), x - 75, 290, 150, 48, 8)
                self.text("RA ĐỒNG >", x, 314, 21)
            return
        lech, (ma, _) = W / 2 - self.cam(), mua_cua(self.ngay)
        self.ve_troi()
        for i in range(4):
            self.stamp(self.cloud_tex, (i * 420 + self.clock * 9 - self.cam() * .05) % 1600 - 200,
                       500 + i % 3 * 45, 180, 110)
        if self.dong_tex:
            self.stamp(self.dong_tex, lech, 0, DONG, 540)
        else:
            self.box((.5, .72, .3), 0, 0, W, 300)
            self.box((.78, .62, .4), 0, 125, W, 60)
        for wx, (k, ten, ai, ao, _) in KHU.items():
            x = wx + lech
            if not -340 < x < W + 340:
                continue
            self.canh_khu(k, x, ma)
            self.box((.35, .2, .09, .88), x - 102, 74, 204, 34, 10)
            self.text(ten, x, 91, 17, (1, .94, .7))
            if ai and not (self.viec and self.viec["loai"] == "com"):
                gia = (.85, .85, .85) if ai in ("Ông", "Bà") else (.12, .08, .06)
                nx = x - 108
                self.nguoi_nha(nx, 166, ao, .8 if ai == "Tí" else 1.15, gia)
                self.box((0, 0, 0, .55), nx - 38, 296, 76, 26, 8)
                self.text(ai, nx, 309, 18, (1, .9, .5))
        phu = self.mau_troi()[2]
        self.box((*phu[:3], phu[3] * .6), 0, 0, W, H)

    # ----- lớp trên cùng: việc đang làm, mưa, ô ăn quan, sổ -----
    def draw_ui(self):
        ma = mua_cua(self.ngay)[0]
        if (ma == "mua" or ma == "dien" and self.ngay % 3 == 0) and self.trong in (False, None, "dong"):
            for i in range(90):
                x, y = i * 97 % W, (i * 131 - self.clock * 700) % H
                self.line((.8, .88, 1, .55), [x, y, x - 6, y - 22], 1.2)
        self.ui2 = []
        if self.trong == "dong" and self.viec:
            self.ve_viec(self.viec, W / 2 - self.cam())
        super().draw_ui()
        q = self.q
        if not q:
            return
        nau = (.3, .15, .05)
        self.box((0, 0, 0, .55), 0, 0, W, H)
        self.box((.98, .93, .8), 100, 40, 1080, 640, 28)
        self.nut2(1080, 610, 80, 55, "X", self.dong, (.7, .15, .1))
        if q["loai"] == "trang":
            if not self.so:
                self.text("Sổ còn trắng. Đi làm điều gì lần đầu đi con!", 640, 360, 28, nau)
                return
            i = q["i"] % len(self.so)
            khoa = self.so[i]
            self.text("%s  (trang %d/%d)" % (KY_NIEM[khoa][0], i + 1, len(self.so)), 640, 630, 32, nau)
            self.tranh(khoa, 640, 380)
            for n, dong in enumerate(KY_NIEM[khoa][1].split("\n")):
                self.text(dong, 640, 300 - n * 42, 27, nau)
            self.nut2(180, 80, 200, 65, "< Trang trước", lambda: self.mo_so(i - 1))
            self.nut2(900, 80, 200, 65, "Trang sau >", lambda: self.mo_so(i + 1))
            return
        self.text("Con: %d     Tí: %d" % tuple(q["diem"]), 640, 630, 30, nau)
        self.text(q["loi"], 640, 570, 24, nau)
        for i in range(12):
            if i in (5, 11):
                x, y, w, h = (940 if i == 5 else 190), 210, 150, 300
            else:
                x = 340 + (i if i < 5 else 10 - i) * 120
                y, w, h = (210 if i < 5 else 360), 120, 150
            mau = (.95, .7, .3) if i == q["chon"] else (.72, .52, .34)
            self.nut2(x + 3, y + 3, w - 6, h - 6, "", lambda i=i: i < 5 and q["dan"][i] and q.update(chon=i), mau)
            if q["quan"].get(i):
                self.oval((.35, .25, .5), x + 45, y + 150, 60, 75)
            for k in range(min(q["dan"][i], 20)):
                self.oval((.93, .92, .86), x + 20 + k % 4 * 23, y + 45 + k // 4 * 17, 17, 14)
            self.text(str(q["dan"][i]), x + w / 2, y + 22, 24)
        if q["chon"] is not None:
            self.nut2(330, 80, 260, 85, "< Rải trái", lambda: self.danh(-1))
            self.nut2(690, 80, 260, 85, "Rải phải >", lambda: self.danh(1))

    def ve_viec(self, v, lech):
        k, x, px = v["loai"], v["x"] + lech, self.x_nv + lech
        if k in ("bep", "dieu"):
            self.box((.6, .6, .55), px - 100, 380, 200, 22, 8)
            self.box((.3, .7, .3), px - 100 + 90, 380, 60, 22)
            self.box((.25, .1, .02), px - 104 + 200 * v["v"], 374, 8, 34)
            self.text("Giữ trong vùng xanh: %d/6 giây" % v["t"], px, 430, 20, (.1, .1, .1))
        if k == "bep":
            for d in (-1, 0, 1):
                cao = 20 + 80 * v["v"] + 8 * math.sin(self.clock * 9 + d)
                self.tri((1, .45 + .2 * d * d, .05), x + 115 + d * 25, 200, x + 155 + d * 25, 200, x + 135 + d * 30, 200 + cao)
        elif k == "dieu":
            dx, dy = px + 180 + 40 * math.sin(self.clock), 330 + 290 * v["v"]
            self.line((1, 1, 1), [px + 20, 230, dx, dy], 1.5)
            self.poly((.95, .3, .2), [(dx, dy + 55), (dx + 40, dy), (dx, dy - 55), (dx - 40, dy)])
        elif k == "nuoc":
            self.line((.4, .25, .1), [px - 75, 255, px + 75, 255], 6)
            for d in (-90, 60):
                self.box((.55, .6, .65), px + d, 190, 34, 34, 8)
                self.line((.3, .3, .3), [px + d + 17, 224, px + d + 17, 255], 1.5)
        elif k == "vit":
            for a in v["vit"]:
                self.vat_ve("vit", a + lech, 165)
        elif k == "com":
            for i, (ai, ao) in enumerate((("Ông", (.4, .4, .45)), ("Ba", (.2, .35, .6)),
                                          ("Má", (.6, .25, .45)), ("Bà", (.35, .45, .3)))):
                nx = x + (-210, -115, 115, 210)[i]
                self.nguoi_nha(nx, 165, ao, 1.1, (.85, .85, .85) if i in (0, 3) else (.12, .08, .06))
                self.text(ai, nx, 305, 20)
            self.oval((.75, .5, .25), x - 150, 135, 300, 60)
            for d in (-90, -20, 50):
                self.oval((.95, .95, 1), x + d, 155, 45, 24)
            ch = CHUYEN[self.ngay % len(CHUYEN)]
            self.box((1, .97, .88, .95), 290, 440, 700, 100, 20)
            self.text("Bà kể chuyện " + ch[0], 640, 515, 22, (.5, .2, .05))
            self.text(ch[v["n"] + 1], 640, 470, 26, (.2, .1, .05))
        else:
            for a in v["vat"]:
                self.vat_ve(k, a + lech, 175 + 5 * math.sin(self.clock * 3 + a))

class LangQueApp(App):
    title = "Làng Quê"

    def build(self):
        self.game = LangTuoiTho(os.path.join(self.user_data_dir, "save.json"))
        return self.game

    def on_pause(self):
        self.game.held.clear()
        self.game.tieng_xe(None)
        self.game.save()
        return True

    def on_stop(self):
        self.game.save()


if __name__ == "__main__":
    LangQueApp().run()
