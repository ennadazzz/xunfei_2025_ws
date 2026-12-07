#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the physical (real) 5x5 m arena: floor markings + barriers.

All dimensions measured from the official plan
(docs/official_real_venue.png, 131.6 px/m).

Outputs
-------
models/xf_arena_floor/materials/textures/floor.png
models/xf_arena_floor/materials/scripts/floor.material
models/xf_arena_floor/model.{sdf,config}
worlds/xunfei_2025_real.world
docs/real_arena_plan.png            (rendered check of the world)
"""
import math
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.normpath(os.path.join(HERE, "..", "src", "xunfei_2025_track"))

SIDE = 5.0
PPMM = 400                      # pixels per metre for the floor texture
W = int(SIDE * PPMM)
TEX = 0.015 * PPMM              # 1.5 cm line
BORDER = 0.02 * PPMM            # 2 cm border

INK = (28, 28, 30)
SOFT = (95, 100, 108)
PAPER = (248, 248, 246)
YELLOW = (232, 196, 45)

FONT = "C:/Windows/Fonts/msyh.ttc"

# ------------------------------------------------------------------ marks ---
# horizontal segments: (y, x0, x1)
H_LINES = [
    (3.94, 1.00, 1.50),
    (3.44, 1.00, 1.50),
    (3.44, 2.90, 4.57),
    (2.03, 0.57, 1.00),
    (2.03, 1.51, 2.50),
    (1.57, 0.00, 1.84),
    (1.11, 0.98, 2.50),
    (0.56, 0.08, 1.50),
    (0.50, 3.48, 3.98),
]
# vertical segments: (x, y0, y1)
V_LINES = [
    (0.53, 0.00, 0.56),
    (2.50, 0.00, 3.93),
    (2.50, 4.50, 5.00),
]
# boxes: (name, x0, y0, x1, y1)
BOXES = [
    ("领取任务", 0.98, 0.56, 1.50, 1.11),
    ("等待任务", 1.00, 3.44, 1.50, 3.94),
    ("终点", 3.48, 0.00, 3.98, 0.50),
]
RING_C = (3.72, 2.03)
R_OUT, R_IN = 0.59, 0.33
CORRIDOR = (3.53, 3.93)
# outer edges of the entrance funnels (from the field corners)
FUNNEL_OUT = [
    ((2.50, 3.44), (3.13, 2.03)),
    ((5.00, 3.44), (4.31, 2.03)),
]
# inner edges (from where the route-sign wall stops)
FUNNEL_IN = [
    ((2.90, 3.44), (3.31, 2.46)),
    ((4.57, 3.44), (4.13, 2.46)),
]

# physical barriers: (name, cx, cy, length, yaw_deg)
BOARDS = [
    ("bar_top", 1.25, 4.96, 0.52, 0.0),
    ("bar_left_upper", 0.03, 3.68, 0.52, 90.0),
    ("bar_mid", 1.25, 2.07, 0.52, 0.0),
    ("bar_left_lower", 0.03, 0.81, 0.52, 90.0),
]
SIGNS = [
    ("sign_1", 3.25, 4.96, 0.52, 0.0),
    ("sign_2", 4.25, 4.96, 0.52, 0.0),
]


def px(x):
    return x * PPMM


def py(y):
    return (SIDE - y) * PPMM


def line(d, x0, y0, x1, y1, width, color):
    d.line([px(x0), py(y0), px(x1), py(y1)], fill=color, width=int(width))


def clip_to_ring(start, end, c=RING_C, r=R_OUT):
    """End the segment exactly where it meets the outer circle."""
    dx, dy = end[0] - start[0], end[1] - start[1]
    fx, fy = start[0] - c[0], start[1] - c[1]
    a = dx * dx + dy * dy
    b = 2 * (fx * dx + fy * dy)
    cc = fx * fx + fy * fy - r * r
    disc = b * b - 4 * a * cc
    if a == 0 or disc < 0:
        return end
    sq = math.sqrt(disc)
    for t in ((-b - sq) / (2 * a), (-b + sq) / (2 * a)):
        if 0.0 <= t <= 1.0:
            return (start[0] + t * dx, start[1] + t * dy)
    return end


def draw_floor():
    img = Image.new("RGB", (W, W), PAPER)
    d = ImageDraw.Draw(img)

    # border
    d.rectangle([BORDER / 2, BORDER / 2, W - BORDER / 2, W - BORDER / 2],
                outline=INK, width=int(BORDER))

    for (y, x0, x1) in H_LINES:
        line(d, x0, y, x1, y, TEX, INK)
    for (x, y0, y1) in V_LINES:
        line(d, x, y0, x, y1, TEX, INK)

    # --- draw order matters: walls and lanes first, the ring last, so every
    # --- funnel / corridor end is covered by the ring stroke (no lines poking in)

    # corridor: from the finish line up to the bottom of the ring
    y_bot = 0.50
    y_top = RING_C[1] - R_OUT
    line(d, CORRIDOR[0], y_bot, CORRIDOR[0], y_top, TEX, INK)
    line(d, CORRIDOR[1], y_bot, CORRIDOR[1], y_top, TEX, INK)

    # funnels, endpoints snapped exactly onto the outer circle
    for start, end in FUNNEL_OUT + FUNNEL_IN:
        p = clip_to_ring(start, end)
        line(d, start[0], start[1], p[0], p[1], TEX, INK)

    # ring track (drawn last -> its stroke covers the lane ends)
    for r in (R_OUT, R_IN):
        cx, cy = px(RING_C[0]), py(RING_C[1])
        rr = r * PPMM
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=INK, width=int(TEX))

    # finish strip
    d.rectangle([px(3.54), py(0.545), px(3.92), py(0.495)], fill=YELLOW)

    # boxes
    for (name, x0, y0, x1, y1) in BOXES:
        d.rectangle([px(x0), py(y1), px(x1), py(y0)], outline=SOFT, width=max(2, int(TEX * 0.6)))

    # labels
    try:
        f_big = ImageFont.truetype(FONT, int(0.16 * PPMM))
        f_mid = ImageFont.truetype(FONT, int(0.11 * PPMM))
        f_sm = ImageFont.truetype(FONT, int(0.085 * PPMM))
    except Exception:
        f_big = f_mid = f_sm = ImageFont.load_default()

    def text(s, x, y, f, fill=(120, 126, 134)):
        w = d.textlength(s, font=f)
        d.text((px(x) - w / 2, py(y)), s, font=f, fill=fill)

    text("拣货区", 1.25, 4.35, f_big)
    text("路标识别区", 3.75, 4.35, f_mid)
    text("智能巡线区", 3.73, 3.05, f_mid)
    text("启动区", 0.25, 0.30, f_sm)
    text("领取任务", 1.24, 0.83, f_sm)
    text("等待任务", 1.25, 3.69, f_sm)
    text("终点", 3.725, 0.18, f_sm)
    text("1 号入口", 2.75, 3.62, f_sm)
    text("2 号入口", 4.75, 3.62, f_sm)
    text("1 号标牌", 3.25, 4.55, f_sm)
    text("2 号标牌", 4.25, 4.55, f_sm)

    out_dir = os.path.join(PKG, "models", "xf_arena_floor", "materials", "textures")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "floor.png")
    img.save(path)
    print("floor texture:", path, img.size)
    return path


def write_material():
    d = os.path.join(PKG, "models", "xf_arena_floor", "materials", "scripts")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "floor.material"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("""material XfArenaFloor
{
    technique
    {
        pass
        {
            texture_unit
            {
                texture floor.png
                scale 1 1
            }
        }
    }
}
""")

    with open(os.path.join(PKG, "models", "xf_arena_floor", "model.config"),
              "w", encoding="utf-8", newline="\n") as fh:
        fh.write("""<?xml version="1.0"?>
<model>
  <name>xf_arena_floor</name>
  <version>1.0</version>
  <sdf version="1.6">model.sdf</sdf>
  <author>
    <name>xunfei_2025_track</name>
    <email>todo@example.com</email>
  </author>
  <description>2025 physical arena floor: 5x5 m markings, line-following ring</description>
</model>
""")

    with open(os.path.join(PKG, "models", "xf_arena_floor", "model.sdf"),
              "w", encoding="utf-8", newline="\n") as fh:
        fh.write("""<?xml version="1.0" ?>
<sdf version="1.6">
  <model name="xf_arena_floor">
    <static>true</static>
    <link name="link">
      <visual name="visual">
        <cast_shadows>false</cast_shadows>
        <geometry>
          <plane><normal>0 0 1</normal><size>5 5</size></plane>
        </geometry>
        <material>
          <script>
            <uri>model://xf_arena_floor/materials/scripts</uri>
            <uri>model://xf_arena_floor/materials/textures</uri>
            <name>XfArenaFloor</name>
          </script>
        </material>
      </visual>
    </link>
  </model>
</sdf>
""")


def board_xml(name, cx, cy, length, yaw, height=0.30, thick=0.006,
              rgba="0.92 0.92 0.90 1"):
    return f"""
    <model name="{name}">
      <static>true</static>
      <pose>{cx:.3f} {cy:.3f} {height / 2:.3f} 0 0 {math.radians(yaw):.4f}</pose>
      <link name="link">
        <collision name="collision">
          <geometry><box><size>{length:.3f} {thick:.3f} {height:.3f}</size></box></geometry>
        </collision>
        <visual name="visual">
          <geometry><box><size>{length:.3f} {thick:.3f} {height:.3f}</size></box></geometry>
          <material>
            <ambient>{rgba}</ambient>
            <diffuse>{rgba}</diffuse>
            <specular>0.05 0.05 0.05 1</specular>
          </material>
        </visual>
      </link>
    </model>
"""


def write_world():
    parts = ["""<?xml version="1.0" ?>
<!--
  2025 (20th) iFLYTEK Creative Group - "Smart Life" challenge
  PHYSICAL arena, 5.00 x 5.00 m  (the 5m*5m field of the rule book)

  Floor markings (border, picking zone partitions, 1.5 cm line-following
  ring) are a texture; the short white barriers and the two route signs are
  3D boxes.  ROS 1 Noetic compatible.
-->
<sdf version="1.6">
  <world name="xunfei_2025_real">

    <plugin filename="libgazebo_ros_init.so" name="gazebo_ros_init"/>
    <plugin filename="libgazebo_ros_factory.so" name="gazebo_ros_factory"/>

    <light name="sun" type="directional">
      <cast_shadows>true</cast_shadows>
      <pose>0 0 10 0 0 0</pose>
      <diffuse>0.9 0.9 0.9 1</diffuse>
      <specular>0.2 0.2 0.2 1</specular>
      <attenuation>
        <range>1000</range>
        <constant>0.9</constant>
        <linear>0.01</linear>
        <quadratic>0.001</quadratic>
      </attenuation>
      <direction>-0.5 0.2 -0.9</direction>
    </light>

    <model name="ground_plane">
      <static>true</static>
      <pose>0 0 -0.002 0 0 0</pose>
      <link name="link">
        <collision name="collision">
          <geometry><plane><normal>0 0 1</normal><size>40 40</size></plane></geometry>
          <surface><friction><ode><mu>1.0</mu><mu2>1.0</mu2></ode></friction></surface>
        </collision>
        <visual name="visual">
          <cast_shadows>false</cast_shadows>
          <geometry><plane><normal>0 0 1</normal><size>40 40</size></plane></geometry>
          <material>
            <ambient>0.55 0.55 0.55 1</ambient>
            <diffuse>0.55 0.55 0.55 1</diffuse>
            <specular>0 0 0 1</specular>
          </material>
        </visual>
      </link>
    </model>

    <physics type="ode">
      <max_step_size>0.001</max_step_size>
      <real_time_factor>1</real_time_factor>
      <real_time_update_rate>1000</real_time_update_rate>
      <ode><solver><type>quick</type><iters>50</iters><sor>1.3</sor></solver></ode>
    </physics>

    <scene>
      <ambient>0.6 0.6 0.6 1</ambient>
      <background>0.72 0.74 0.78 1</background>
      <shadows>true</shadows>
    </scene>

    <!-- 5 x 5 m printed floor -->
    <include>
      <uri>model://xf_arena_floor</uri>
      <pose>2.5 2.5 0.001 0 0 0</pose>
    </include>
"""]

    # perimeter: thin 0.30 m walls sitting on the border line
    # walls sit just OUTSIDE the 5x5 field so they never hide the edge boards
    edges = [
        ("edge_south", 2.5, -0.01, 5.04, 0.0),
        ("edge_north", 2.5, 5.01, 5.04, 0.0),
        ("edge_west", -0.01, 2.5, 5.04, 90.0),
        ("edge_east", 5.01, 2.5, 5.04, 90.0),
    ]
    for (name, cx, cy, length, yaw) in edges:
        parts.append(board_xml(name, cx, cy, length, yaw, thick=0.02,
                               rgba="0.78 0.80 0.84 1"))

    for (name, cx, cy, length, yaw) in BOARDS + SIGNS:
        parts.append(board_xml(name, cx, cy, length, yaw))

    parts.append("""
    <gui fullscreen="0">
      <camera name="user_camera">
        <pose>2.50 -3.60 7.20 0 0.95 1.57</pose>
        <view_controller>orbit</view_controller>
        <projection_type>perspective</projection_type>
      </camera>
    </gui>
  </world>
</sdf>
""")

    out = os.path.join(PKG, "worlds", "xunfei_2025_real.world")
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("".join(parts))
    print("world:", out)


if __name__ == "__main__":
    draw_floor()
    write_material()
    write_world()
