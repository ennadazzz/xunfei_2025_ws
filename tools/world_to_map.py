#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rasterise a Gazebo world into a ROS occupancy map (.pgm + .yaml).

Only <collision> boxes are taken into account, so decorative floor zones do
not end up as obstacles.
"""
import math
import os
import argparse
import xml.etree.ElementTree as ET

RES = 0.05
FREE, OCC, UNKNOWN = 254, 0, 205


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


def footprints(world_root):
    out = []

    def walk(model, parent):
        mp = parent
        if model.find("pose") is not None:
            mp = compose(parent, parse_pose(model.find("pose")))
        for link in model.findall("link"):
            lp = mp
            if link.find("pose") is not None:
                lp = compose(mp, parse_pose(link.find("pose")))
            for col in link.findall("collision"):
                cp = lp
                if col.find("pose") is not None:
                    cp = compose(lp, parse_pose(col.find("pose")))
                box = col.find("geometry/box")
                if box is None:
                    continue
                sx, sy, sz = [float(v) for v in box.find("size").text.split()]
                if max(sx, sy) > 10:      # ground plane
                    continue
                x, y, z, r, p, yaw = cp
                if abs(abs(p) - math.pi / 2) < 0.2 or abs(abs(r) - math.pi / 2) < 0.2:
                    sx, sy = max(sx, 0.004), sz
                out.append((x, y, yaw, sx, sy))
        for child in model.findall("model"):
            walk(child, mp)

    for m in world_root.findall("model"):
        walk(m, (0, 0, 0, 0, 0, 0))
    return out


def inside(px, py, x, y, yaw, sx, sy):
    dx, dy = px - x, py - y
    c, s = math.cos(-yaw), math.sin(-yaw)
    lx, ly = dx * c - dy * s, dx * s + dy * c
    # a cell must be hit even when the plate is thinner than one cell
    padx = max(0.008, 0.5 * RES - 0.5 * sx)
    pady = max(0.008, 0.5 * RES - 0.5 * sy)
    return abs(lx) <= sx / 2 + padx and abs(ly) <= sy / 2 + pady


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("world")
    ap.add_argument("outdir")
    ap.add_argument("--name", default="xunfei_2025")
    ap.add_argument("--margin", type=float, default=0.15)
    args = ap.parse_args()

    root = ET.parse(args.world).getroot()
    world = root.find("world") if root.tag != "world" else root
    fps = footprints(world)
    if not fps:
        raise SystemExit("no collision boxes found")

    def aabb(f):
        x, y, yaw, sx, sy = f
        c, s = abs(math.cos(yaw)), abs(math.sin(yaw))
        hx = 0.5 * (sx * c + sy * s)
        hy = 0.5 * (sx * s + sy * c)
        return x - hx, x + hx, y - hy, y + hy

    boxes = [aabb(f) for f in fps]
    xs0 = min(b[0] for b in boxes)
    xs1 = max(b[1] for b in boxes)
    ys0 = min(b[2] for b in boxes)
    ys1 = max(b[3] for b in boxes)

    x0, y0 = xs0 - args.margin, ys0 - args.margin
    x1, y1 = xs1 + args.margin, ys1 + args.margin
    w = int(math.ceil((x1 - x0) / RES))
    h = int(math.ceil((y1 - y0) / RES))

    grid = bytearray([FREE]) * (w * h)
    for r in range(h):
        py = y0 + (r + 0.5) * RES
        for c in range(w):
            px = x0 + (c + 0.5) * RES
            for (x, y, yaw, sx, sy) in fps:
                if inside(px, py, x, y, yaw, sx, sy):
                    # image row 0 = top = max y
                    grid[(h - 1 - r) * w + c] = OCC
                    break

    # everything reachable from the image border is outside the arena -> unknown
    from collections import deque

    seen = bytearray(w * h)
    q = deque()
    for c in range(w):
        for r in (0, h - 1):
            if grid[r * w + c] == FREE and not seen[r * w + c]:
                seen[r * w + c] = 1
                q.append((c, r))
    for r in range(h):
        for c in (0, w - 1):
            if grid[r * w + c] == FREE and not seen[r * w + c]:
                seen[r * w + c] = 1
                q.append((c, r))
    while q:
        c, r = q.popleft()
        grid[r * w + c] = UNKNOWN
        for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nc, nr = c + dc, r + dr
            if 0 <= nc < w and 0 <= nr < h and not seen[nr * w + nc] and grid[nr * w + nc] == FREE:
                seen[nr * w + nc] = 1
                q.append((nc, nr))

    os.makedirs(args.outdir, exist_ok=True)
    pgm = os.path.join(args.outdir, args.name + ".pgm")
    with open(pgm, "wb") as fh:
        fh.write(b"P5\n%d %d\n255\n" % (w, h))
        fh.write(bytes(grid))

    yml = os.path.join(args.outdir, args.name + ".yaml")
    with open(yml, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("image: %s.pgm\n" % args.name)
        fh.write("resolution: %.4f\n" % RES)
        fh.write("origin: [%.4f, %.4f, 0.000000]\n" % (x0, y0))
        fh.write("negate: 0\n")
        fh.write("occupied_thresh: 0.65\n")
        fh.write("free_thresh: 0.196\n")
    print("wrote", pgm, w, "x", h, "origin", round(x0, 3), round(y0, 3))


if __name__ == "__main__":
    main()
