#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Top-down renderer for a Gazebo .world / .sdf file.

Draws <collision> footprints (falls back to <visual> when a link has no
collision, so decorative floor zones still show up).  Used to verify that the
generated arena matches the official competition plan.

Usage:  python render_world.py <world> <out.png> [--scale 150]
"""
import math
import argparse
import xml.etree.ElementTree as ET

from PIL import Image, ImageDraw, ImageFont


def compose(a, b):
    ax, ay, az, ar, ap, ayaw = a
    bx, by, bz, br, bp, byaw = b

    def rpy(r, p, y):
        cr, sr = math.cos(r), math.sin(r)
        cp, sp = math.cos(p), math.sin(p)
        cy, sy = math.cos(y), math.sin(y)
        return [
            [cy * cp, cy * sp * sr - sy * cr, cy * sp * cr + sy * sr],
            [sy * cp, sy * sp * sr + cy * cr, sy * sp * cr - cy * sr],
            [-sp, cp * sr, cp * cr],
        ]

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
    vals = [float(v) for v in el.text.split()]
    while len(vals) < 6:
        vals.append(0.0)
    return tuple(vals[:6])


def shapes_of(link, base_pose, tag, visual_only):
    out = []
    for item in link.findall(tag):
        ip = base_pose
        if item.find("pose") is not None:
            ip = compose(base_pose, parse_pose(item.find("pose")))
        geom = item.find("geometry")
        if geom is None:
            continue
        box, cyl = geom.find("box"), geom.find("cylinder")
        if box is not None:
            sx, sy, sz = [float(v) for v in box.find("size").text.split()]
            out.append(dict(pose=ip, size=(sx, sy, sz), kind="box", visual_only=visual_only))
        elif cyl is not None:
            r = float(cyl.find("radius").text)
            l = float(cyl.find("length").text)
            out.append(dict(pose=ip, size=(2 * r, 2 * r, l), kind="cyl", visual_only=visual_only))
    return out


def collect(root):
    shapes = []

    def walk(model, parent):
        mpose = parent
        if model.find("pose") is not None:
            mpose = compose(parent, parse_pose(model.find("pose")))
        for link in model.findall("link"):
            lpose = mpose
            if link.find("pose") is not None:
                lpose = compose(mpose, parse_pose(link.find("pose")))
            cols = link.findall("collision")
            if cols:
                shapes.extend(shapes_of(link, lpose, "collision", False))
            else:
                shapes.extend(shapes_of(link, lpose, "visual", True))

    world = root.find("world")
    for model in world.findall("model"):
        walk(model, (0, 0, 0, 0, 0, 0))
    return shapes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("world")
    ap.add_argument("out")
    ap.add_argument("--margin", type=float, default=0.55)
    ap.add_argument("--scale", type=float, default=150.0)
    ap.add_argument("--tint-zones", action="store_true")
    args = ap.parse_args()

    shapes = collect(ET.parse(args.world).getroot())
    solid = [s for s in shapes if max(s["size"][0], s["size"][1]) < 10]

    xs, ys = [], []
    for s in solid:
        x, y = s["pose"][0], s["pose"][1]
        xs += [x - s["size"][0], x + s["size"][0]]
        ys += [y - s["size"][1], y + s["size"][1]]
    x0, x1 = min(xs) - args.margin, max(xs) + args.margin
    y0, y1 = min(ys) - args.margin, max(ys) + args.margin
    sc = args.scale
    W, H = int((x1 - x0) * sc), int((y1 - y0) * sc)
    img = Image.new("RGB", (W, H), (250, 250, 250))
    d = ImageDraw.Draw(img)

    def px(x, y):
        return ((x - x0) * sc, H - (y - y0) * sc)

    for gx in range(int(math.floor(x0)), int(math.ceil(x1)) + 1):
        p, _ = px(gx, 0)
        d.line([(p, 0), (p, H)], fill=(232, 232, 232))
    for gy in range(int(math.floor(y0)), int(math.ceil(y1)) + 1):
        _, p = px(0, gy)
        d.line([(0, p), (W, p)], fill=(232, 232, 232))

    for s in solid:
        x, y, z, roll, pitch, yaw = s["pose"]
        sx, sy, sz = s["size"]
        if abs(abs(pitch) - math.pi / 2) < 0.2 or abs(abs(roll) - math.pi / 2) < 0.2:
            sx, sy = max(sx, 0.002), sz
        hx, hy = sx / 2.0, sy / 2.0
        pts = []
        for cx, cy in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)):
            pts.append(px(x + cx * math.cos(yaw) - cy * math.sin(yaw),
                          y + cx * math.sin(yaw) + cy * math.cos(yaw)))
        if s["visual_only"]:
            d.polygon(pts, fill=(215, 230, 245))
        else:
            d.polygon(pts, outline=(25, 25, 25), fill=(70, 70, 70))

    d.rectangle([1, 1, W - 2, H - 2], outline=(180, 0, 0))
    try:
        font = ImageFont.truetype("arial.ttf", 15)
    except Exception:
        font = ImageFont.load_default()
    d.text((8, 6), f"{len(solid)} shapes, grid = 1 m", fill=(120, 0, 0), font=font)
    img.save(args.out)
    print("saved", args.out, img.size)

    print(f"\n{'name':30s} {'x':>7s} {'y':>7s} {'yaw':>7s}   size")
    for s in solid:
        x, y, z, r, p, yw = s["pose"]
        print(f"{str(s.get('name',''))[:30]:30s} {x:7.3f} {y:7.3f} {math.degrees(yw):7.1f}   "
              f"{s['size'][0]:.3f} x {s['size'][1]:.3f} x {s['size'][2]:.3f}")


if __name__ == "__main__":
    main()
