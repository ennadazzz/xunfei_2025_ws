# 2025 讯飞「智慧生活挑战赛」赛道 · ROS 1 Noetic Gazebo 工作空间

把 2025 年（第 20 届）全国大学生智能汽车竞赛 · 讯飞创意组「智慧生活挑战赛」的
仿真场地做成可直接运行的 Gazebo 场景。

![赛道平面图](src/xunfei_2025_track/docs/track_plan.png)

## 快速开始

```bash
cd xunfei_2025_ws
catkin_make
source devel/setup.bash
chmod +x src/xunfei_2025_track/scripts/spawn_boards.py
roslaunch xunfei_2025_track xunfei_2025.launch
```

要求：Ubuntu 20.04 + ROS Noetic（desktop-full）。详见
[包内 README](src/xunfei_2025_track/README.md)。

## 内容

| 路径 | 说明 |
|---|---|
| `src/xunfei_2025_track/worlds/xunfei_2025.world` | 干净的比赛场地（5.00 × 3.92 m，A/B/C 三房） |
| `src/xunfei_2025_track/models/` | 9 块水果/蔬菜/甜品识别牌 + 路线挡板 |
| `src/xunfei_2025_track/scripts/spawn_boards.py` | 按规则随机摆放，可 seed 复现 |
| `src/xunfei_2025_track/maps/` | 0.05 m/px 静态栅格地图（仿真场地 / 实体场地各一套） |
| `src/xunfei_2025_track/urdf/` | 示例 U-CAR 底盘（激光/相机/IMU/全向底盘） |
| `src/xunfei_2025_track/docs/` | 平面图、官方示意图、官方地图俯视图 |

两套场地：

| 场地 | 启动命令 | 尺寸 |
|---|---|---|
| 仿真场地（房间 A/B/C） | `roslaunch xunfei_2025_track xunfei_2025.launch` | 4 × 5 m |
| 实体场地（环形巡线） | `roslaunch xunfei_2025_track xunfei_2025_real.launch` | 5 × 5 m |

## 常用命令

```bash
# 无界面
roslaunch xunfei_2025_track xunfei_2025.launch gui:=false rviz:=false

# 固定布局
roslaunch xunfei_2025_track xunfei_2025.launch seed:=42

# 实体 5×5 场地（巡线）
roslaunch xunfei_2025_track xunfei_2025_real.launch

# 只开场地
roslaunch xunfei_2025_track xunfei_2025_world.launch

# 只看地图
roslaunch xunfei_2025_track view_map.launch
```

## 说明

- 坐标与官方 `race_with_board.world` 一致，官方 `0114.pgm` 地图同样可用。
- 示例底盘只是让场景能直接跑，正式比赛请替换为你的 U-CAR 模型。
- 识别牌贴图版权归科大讯飞，仅用于学习与参赛调试。
