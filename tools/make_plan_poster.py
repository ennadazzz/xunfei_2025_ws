#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Render the annotated track poster used in the docs / README."""
import math
import os
import xml.etree.ElementTree as ET

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.normpath(os.path.join(HERE, "..", "src", "xunfei_2025_track"))
WORLD = os.path.join(PKG, "worlds", "xunfei_2025.world")
OUT = os.path.join(PKG, "docs", "track_plan.png")

FONT = "C:/Windows/Fonts/msyh.ttc"
FONT_B = "C:/Windows/Fonts/msyhbd.ttc"

SCALE = 200.0
X0, X1 = -0.40, 4.60
Y0, Y1 = -0.45, 3.47
PAD_L, PAD_T = 130, 210

INK = (36, 42, 50)
WALL = (44, 52, 60)
MUTED = (118, 124, 132)
ZONE = {"zone_room_a": (222, 234, 247), "zone_room_b": (225, 241, 227),
        "zone_room_c": (250, 234, 214), "zone_start": (237, 237, 239)}


def compose(a, b):
    ax, ay, az, ar, ap, ayaw = a
    bx, by, bz, br, bp, byaw = b

    def rpy(r, p, y):
        cr, sr = math.cos(r), math.sin(r)
        cp, sp = math.cos(p), math.sin(p)
        cy, sy = math.cos(y), math.sin(y)
        return [[cy * cp, cy * sp * sr - sy * cr, cy * sp * cr + sy * sr],
                [sy * cp, sy * sp * sr + cy * cr, sy * sp * cr - cy * sr],
                [-sp, cp * sr, cp * cr]]

    Ra, Rb = rpy(ar, ap, ayaw), rpy(br, bp, byaw)
    R = [[sum(Ra[i][k] * Rb[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    t = [sum(Ra[i][k] * [bx, by, bz][k] for k in range(3)) for i in range(3)]
    pitch = math.asin(max(-1.0, min(1.0, -R[2][0])))
    if abs(math.cos(pitch)) > 1e-6:
        roll = math.atan2(R[2][1], R[2][2])
        yaw = math.atan2(R[1][0], R[0][0])
    else:
        roll, yaw = 0.0, math.atan2(-R[0][1], R[1][1])
    return (ax + t[0], ay + t[1], az + t[2], roll, pitch, yaw)


def parse_pose(el):
    if el is None:
        return (0.0,) * 6
    v = [float(x) for x in el.text.split()]
    while len(v) < 6:
        v.append(0.0)
    return tuple(v[:6])


def collect(world):
    out = []

    def walk(model, parent):
        mp = parent
        if model.find("pose") is not None:
            mp = compose(parent, parse_pose(model.find("pose")))
        for link in model.findall("link"):
            lp = mp
            if link.find("pose") is not None:
                lp = compose(mp, parse_pose(link.find("pose")))
            cols = link.findall("collision")
            if cols:
                for item in cols:
                    ip = lp
                    if item.find("pose") is not None:
                        ip = compose(lp, parse_pose(item.find("pose")))
                    box = item.find("geometry/box")
                    if box is None:
                        continue
                    sx, sy, sz = [float(v) for v in box.find("size").text.split()]
                    if max(sx, sy) > 10:
                        continue
                    out.append((model.get("name"), "wall", ip, (sx, sy, sz)))
            else:
                for item in link.findall("visual"):
                    ip = lp
                    if item.find("pose") is not None:
                        ip = compose(lp, parse_pose(item.find("pose")))
                    box = item.find("geometry/box")
                    if box is None:
                        continue
                    sx, sy, sz = [float(v) for v in box.find("size").text.split()]
                    out.append((model.get("name"), "zone", ip, (sx, sy, sz)))

    for m in world.findall("model"):
        walk(m, (0, 0, 0, 0, 0, 0))
    return out


def main():
    items = collect(ET.parse(WORLD).getroot().find("world"))
    W = int(PAD_L * 2 + (X1 - X0) * SCALE)
    H = int(PAD_T + (Y1 - Y0) * SCALE + 150)
    img = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)

    f_title = ImageFont.truetype(FONT_B, 34)
    f_sub = ImageFont.truetype(FONT, 19)
    f_room = ImageFont.truetype(FONT_B, 34)
    f_small = ImageFont.truetype(FONT, 16)
    f_dim = ImageFont.truetype(FONT, 17)

    def px(x, y):
        return (PAD_L + (x - X0) * SCALE, PAD_T + (Y1 - y) * SCALE)

    d.text((PAD_L, 40), "2025 讯飞创意组「智慧生活挑战赛」赛道", fill=INK, font=f_title)
    d.text((PAD_L, 92), "Gazebo / ROS 1 Noetic 仿真场地  ·  5.00 m × 3.92 m  ·  挡板 0.05 × 0.30 m",
           fill=MUTED, font=f_sub)

    for name, kind, pose, size in items:
        if kind == "zone" and name in ZONE:
            x, y, z, r, p, yaw = pose
            sx, sy = size[0] / 2, size[1] / 2
            d.polygon([px(x + dx, y + dy) for dx, dy in
                       ((-sx, -sy), (sx, -sy), (sx, sy), (-sx, sy))], fill=ZONE[name])

    for name, kind, pose, size in items:
        if kind != "wall":
            continue
        x, y, z, r, p, yaw = pose
        sx, sy = size[0] / 2, size[1] / 2
        if abs(abs(p) - math.pi / 2) < 0.2 or abs(abs(r) - math.pi / 2) < 0.2:
            sx, sy = size[0] / 2, size[2] / 2
        pts = [px(x + dx * math.cos(yaw) - dy * math.sin(yaw),
                  y + dx * math.sin(yaw) + dy * math.cos(yaw))
               for dx, dy in ((-sx, -sy), (sx, -sy), (sx, sy), (-sx, sy))]
        if name.startswith("board_"):
            d.polygon(pts, fill=(128, 134, 142), outline=(80, 86, 94))
        else:
            d.polygon(pts, fill=WALL)

    for label, wx, wy, color in (("A", 0.41, 2.50, (60, 95, 140)),
                                 ("B", 2.13, 2.50, (55, 115, 65)),
                                 ("C", 3.82, 2.50, (155, 95, 35))):
        cx, cy = px(wx, wy)
        d.text((cx - 12, cy - 20), label, fill=color, font=f_room)

    d.text((px(0.85, -0.02)[0], px(0.85, -0.02)[1]), "启动区 50×50 cm", fill=(120, 126, 134), font=f_small)
    d.text((px(1.70, 0.78)[0], px(1.70, 0.78)[1]), "中 路", fill=(155, 160, 168), font=f_small)
    d.text((px(3.72, 0.55)[0], px(3.72, 0.55)[1]), "入口缺口  0.73 m", fill=(185, 85, 60), font=f_small)

    # ---- dimensions -----------------------------------------------------
    y_dim = PAD_T - 42
    d.line([px(X0, 0)[0], y_dim, px(X1, 0)[0], y_dim], fill=(150, 155, 162), width=1)
    for xx in (X0, X1):
        xp = px(xx, 0)[0]
        d.line([xp, y_dim - 6, xp, y_dim + 6], fill=(150, 155, 162), width=1)
    d.text(((px(X0, 0)[0] + px(X1, 0)[0]) / 2 - 30, y_dim - 26), "5.00 m", fill=(90, 96, 104), font=f_dim)

    x_dim = PAD_L - 52
    d.line([x_dim, px(0, Y0)[1], x_dim, px(0, Y1)[1]], fill=(150, 155, 162), width=1)
    for yy in (Y0, Y1):
        yp = px(0, yy)[1]
        d.line([x_dim - 6, yp, x_dim + 6, yp], fill=(150, 155, 162), width=1)
    tmp = Image.new("RGBA", (64, 26), (255, 255, 255, 0))
    td = ImageDraw.Draw(tmp)
    td.text((0, 0), "3.92 m", fill=(90, 96, 104), font=f_dim)
    tmp = tmp.rotate(90, expand=True)
    img.paste(tmp, (int(x_dim) - 26, int((px(0, Y0)[1] + px(0, Y1)[1]) / 2) - 6), tmp)

    # ---- legend / footer ------------------------------------------------
    ly = PAD_T + (Y1 - Y0) * SCALE + 34
    lx = PAD_L
    d.rectangle([lx, ly, lx + 26, ly + 10], fill=WALL)
    d.text((lx + 34, ly - 4), "场地挡板（高 0.30 m）", fill=(90, 96, 104), font=f_small)
    lx += 220
    d.rectangle([lx, ly + 1, lx + 26, ly + 7], fill=(128, 134, 142))
    d.text((lx + 34, ly - 4), "路线挡板 0.5×0.3 m", fill=(90, 96, 104), font=f_small)
    lx += 210
    d.rectangle([lx, ly - 2, lx + 16, ly + 14], outline=(60, 95, 140), width=2)
    d.text((lx + 26, ly - 4), "拣货房间 A/B/C", fill=(90, 96, 104), font=f_small)
    lx += 190
    d.ellipse([lx + 2, ly + 1, lx + 12, ly + 11], outline=(200, 60, 40), width=2)
    d.text((lx + 22, ly - 4), "起点 (0.15, -0.05)", fill=(90, 96, 104), font=f_small)

    d.text((PAD_L, H - 62),
           "规则：A/B/C 三间房内随机放置水果、蔬菜、甜品识别牌各一块（种类不重复），仿真任务限时 3 分钟。",
           fill=(135, 140, 148), font=f_small)
    d.text((PAD_L, H - 38),
           "坐标与官方第 20 届 race_with_board.world 完全一致；可直接使用本包 maps/xunfei_2025.yaml 或官方 0114 地图。",
           fill=(135, 140, 148), font=f_small)

    img.save(OUT)
    print("saved", OUT, img.size)


if __name__ == "__main__":
    main()
