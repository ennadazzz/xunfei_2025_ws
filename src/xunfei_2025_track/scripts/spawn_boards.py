#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Spawn the three cargo boards into rooms A / B / C of the 2025 track.

Mirrors the official rule: one fruit, one vegetable and one dessert board are
placed in the three rooms, categories never repeat, positions are random
inside the room.  The chosen layout is published on /xunfei/board_layout so a
mission controller can read it back.

Parameters
----------
~seed        int   0 = random every run, otherwise reproducible layout
~layout      str   JSON replay, e.g.
                   '{"A": {"category": "fruit", "model": "xf_fruit1_board",
                           "x": 0.4, "y": 2.1}, ...}'
~clear       bool  delete previously spawned boards first (default true)
~random_yaw  bool  give every board a random heading (default false)
"""
import json
import math
import os
import random

import rospy
from gazebo_msgs.srv import DeleteModel, SpawnModel
from geometry_msgs.msg import Pose, Point, Quaternion
from std_msgs.msg import String

CATEGORIES = {
    "fruit": ["xf_fruit1_board", "xf_fruit2_board", "xf_fruit3_board"],
    "vegetable": ["xf_vage1_board", "xf_vage2_board", "xf_vage3_board"],
    "dessert": ["xf_dessert1_board", "xf_dessert2_board", "xf_dessert3_board"],
}

# x range, y range  (metres, world frame) - same windows as the official script
ROOMS = {
    "A": ((0.00, 0.95), (1.40, 3.35)),
    "B": ((1.50, 2.50), (1.40, 3.35)),
    "C": ((3.50, 4.30), (1.40, 3.35)),
}

# physical 5x5 m arena: all three cargo boards live in the picking area
PICK_AREA = {
    "A": ((0.20, 2.30), (2.25, 4.80)),
    "B": ((0.20, 2.30), (2.25, 4.80)),
    "C": ((0.20, 2.30), (2.25, 4.80)),
}


def package_models_dir():
    try:
        import rospkg
        return os.path.join(rospkg.RosPack().get_path("xunfei_2025_track"), "models")
    except Exception:
        return os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "models"))


def load_sdf(models_dir, model):
    with open(os.path.join(models_dir, model, "model.sdf"), encoding="utf-8") as fh:
        return fh.read()


def call_with_retry(fn, *args, **kwargs):
    for _ in range(60):
        try:
            return fn(*args, **kwargs)
        except rospy.ServiceException as exc:
            rospy.logwarn("gazebo service failed (%s), retrying" % exc)
            rospy.sleep(0.5)
    raise RuntimeError("gazebo service unavailable")


def main():
    rospy.init_node("spawn_boards")

    seed = rospy.get_param("~seed", 0)
    clear = rospy.get_param("~clear", True)
    random_yaw = rospy.get_param("~random_yaw", False)
    layout_json = rospy.get_param("~layout", "")
    area = rospy.get_param("~area", "rooms")
    ranges = PICK_AREA if area == "pick" else ROOMS

    if seed:
        random.seed(int(seed))
    else:
        random.seed()

    models_dir = package_models_dir()
    rospy.loginfo("board models: %s", models_dir)

    rospy.wait_for_service("/gazebo/spawn_sdf_model")
    spawn = rospy.ServiceProxy("/gazebo/spawn_sdf_model", SpawnModel)

    if clear:
        try:
            dele = rospy.ServiceProxy("/gazebo/delete_model", DeleteModel)
            for room in ROOMS:
                for cat in CATEGORIES:
                    try:
                        dele("board_%s_%s" % (cat, room))
                    except rospy.ServiceException:
                        pass
        except Exception:
            pass

    # ------------------------------------------------------------ layout ---
    layout = {}
    if layout_json:
        layout = json.loads(layout_json)
    else:
        rooms = list(ranges.keys())
        random.shuffle(rooms)
        cats = list(CATEGORIES.keys())
        random.shuffle(cats)
        for cat, room in zip(cats, rooms):
            (x0, x1), (y0, y1) = ranges[room]
            layout[room] = {
                "category": cat,
                "model": random.choice(CATEGORIES[cat]),
                "x": round(random.uniform(x0, x1), 3),
                "y": round(random.uniform(y0, y1), 3),
            }

    # ------------------------------------------------------------- spawn ---
    pub = rospy.Publisher("/xunfei/board_layout", String, queue_size=1, latch=True)
    report = {}
    for room in ("A", "B", "C"):
        item = layout[room]
        name = "board_%s_%s" % (item["category"], room)

        pose = Pose()
        pose.position = Point(item["x"], item["y"], 0.0)
        yaw = random.uniform(-3.14159, 3.14159) if random_yaw else 0.0
        pose.orientation = Quaternion(0.0, 0.0, math.sin(yaw / 2), math.cos(yaw / 2))

        xml = load_sdf(models_dir, item["model"])
        call_with_retry(spawn, name, xml, "", pose, "world")
        rospy.loginfo("room %s: %-16s (%.2f, %.2f)", room, item["model"], item["x"], item["y"])
        report[room] = dict(item, name=name, yaw=round(yaw, 3))

    pub.publish(String(json.dumps(report, ensure_ascii=False)))
    rospy.loginfo("layout published on /xunfei/board_layout")


if __name__ == "__main__":
    try:
        main()
    except rospy.ROSInterruptException:
        pass
