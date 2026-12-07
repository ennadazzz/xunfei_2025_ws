# 2025 讯飞创意组「智慧生活挑战赛」赛道 · Gazebo (ROS 1 Noetic)

把 **2025 年（第 20 届）全国大学生智能汽车竞赛 · 讯飞创意组「智慧生活挑战赛」** 的
Gazebo 仿真场地，重建成可以直接在 **ROS 1 Noetic + Gazebo 11** 里 `roslaunch` 起来的
标准 catkin 包。

- 场地几何来自官方比赛场景 `race_with_board.world`（第 20 届参赛队公开工程，
  模型作者 `zktian3@iflytek.com`），坐标与官方完全一致；
- 已去掉 Gazebo 保存的 `<state>` 快照、把嵌套的 `test2` 墙体拍平成绝对坐标、
  补齐 Noetic 的 `gazebo_ros` 插件；
- 附带 9 块识别牌模型、按规则随机摆放的脚本、静态栅格地图、RViz 配置和一个示例底盘。

![赛道平面图](docs/track_plan.png)

---

## 1. 目录结构

```
xunfei_2025_track/
├── launch/
│   ├── xunfei_2025.launch        # 仿真场地 + 示例车 + 随机识别牌（一键全启）
│   ├── xunfei_2025_real.launch   # 实体 5×5 场地（线跟随）+ 示例车
│   ├── xunfei_2025_world.launch  # 只开 Gazebo，接自己的车/任务栈
│   ├── view_map.launch           # map_server + RViz，不开仿真
│   └── slam.launch               # 可选：gmapping 建图
├── worlds/
│   ├── xunfei_2025.world         # 仿真场地（4×5 m，房间 A/B/C）
│   └── xunfei_2025_real.world    # 实体场地（5×5 m，拣货区 + 环形巡线）
├── models/
│   ├── xf_fruit{1,2,3}_board/    # 水果：香蕉 / 西瓜 / 综合
│   ├── xf_vage{1,2,3}_board/     # 蔬菜：番茄 / 土豆 / 综合
│   ├── xf_dessert{1,2,3}_board/  # 甜品：蛋糕 / 牛奶 / 可乐
│   ├── xf_stop_board/            # 空白路线挡板
│   └── xf_arena_floor/           # 实体场地地面贴图（5×5 m 场地线）
├── urdf/
│   └── xunfei_ucar_demo.urdf.xacro
├── scripts/
│   └── spawn_boards.py           # 按规则随机摆放识别牌
├── maps/
│   ├── xunfei_2025.pgm/.yaml         # 仿真场地
│   └── xunfei_2025_real.pgm/.yaml    # 实体场地
├── rviz/xunfei_2025.rviz
├── docs/                          # 平面图与官方参考图
└── tools/                         # 生成器（world / 地图 / 平面图 / 校验）
```

## 2. 依赖

Ubuntu 20.04 + ROS Noetic（`desktop-full` 即可），确认以下包存在：

```bash
sudo apt install ros-noetic-gazebo-ros ros-noetic-gazebo-plugins \
                 ros-noetic-gazebo-msgs ros-noetic-xacro \
                 ros-noetic-robot-state-publisher ros-noetic-joint-state-publisher \
                 ros-noetic-map-server ros-noetic-rviz
# 可选：建图演示
sudo apt install ros-noetic-gmapping
```

## 3. 编译 & 运行

```bash
cd <你的路径>/xunfei_2025_ws
catkin_make
source devel/setup.bash

# 从 Windows 解压时可能丢失可执行位，先补一下
chmod +x src/xunfei_2025_track/scripts/spawn_boards.py

roslaunch xunfei_2025_track xunfei_2025.launch
```

也可以把这个包软链进你自己的 `catkin_ws/src` 再编译。

## 4. 启动参数

| 参数 | 默认 | 说明 |
|---|---|---|
| `world` | `worlds/xunfei_2025.world` | 换世界文件 |
| `gui` | `true` | `false` 则无 Gazebo 客户端（服务器仍运行） |
| `rviz` | `true` | 是否同时开 RViz |
| `paused` | `false` | 启动即暂停 |
| `robot` | `true` | 是否生成示例底盘 |
| `boards` | `true` | 是否随机摆放识别牌 |
| `seed` | `0` | `0` = 每次随机；非 0 = 可复现布局 |
| `x` `y` `z` `yaw` | `0.15 -0.05 0.04 0.0` | 小车初始位姿（启动区） |

例：

```bash
# 无界面跑 100 次批量评测
roslaunch xunfei_2025_track xunfei_2025.launch gui:=false rviz:=false seed:=7

# 只要场地，自己 spawn 车
roslaunch xunfei_2025_track xunfei_2025_world.launch
```

## 5. 话题与坐标系

| 话题 | 类型 | 说明 |
|---|---|---|
| `/cmd_vel` | `geometry_msgs/Twist` | 全向速度指令（mecanum 底盘，`linear.y` 有效） |
| `/odom` | `nav_msgs/Odometry` | 里程计 |
| `/scan` | `sensor_msgs/LaserScan` | 激光雷达，360°/720 线，0.05–20 m |
| `/camera/image_raw` | `sensor_msgs/Image` | 前视相机 640×480 |
| `/camera/camera_info` | `sensor_msgs/CameraInfo` | |
| `/imu` | `sensor_msgs/Imu` | 100 Hz |
| `/xunfei/board_layout` | `std_msgs/String` (JSON) | 本次三块牌的类别/型号/坐标，latched |

TF 链：`odom → base_footprint → base_link → {wheel_*, camera_link, laser_frame, imu_link}`。

## 6. 场地几何（world 坐标系，单位 m）

外框内空 **5.00 (x) × 3.92 (y)**，挡板厚 0.05、高 0.30。

| 名称 | 中心 (x, y) | 长度 | 朝向 |
|---|---|---|---|
| `wall_north` | 2.100, 3.470 | 5.050 | 0° |
| `wall_south` | 2.100, −0.450 | 5.050 | 0° |
| `wall_west` | −0.400, 1.510 | 3.970 | 90° |
| `wall_east` | 4.600, 1.510 | 3.970 | 90° |
| `wall_ab`（A/B 隔断） | 1.228, 2.345 | 2.300 | 90° |
| `wall_bc`（B/C 隔断） | 3.043, 2.340 | 2.300 | 90° |
| `wall_entry`（启动区隔墙） | 1.720, 0.400 | 4.250 | 0° |

- 房间 A：x −0.40…1.228，y 1.19…3.47
- 房间 B：x 1.228…3.043，y 1.19…3.47
- 房间 C：x 3.043…4.60，y 1.19…3.47
- 启动区走廊：y −0.45…0.40；**入口缺口**在 x 3.845…4.60（宽 0.73 m）
- 三块静态路线挡板：`(−0.059, 1.058) −37.7°`、`(2.119, 0.903) 55.1°`、`(4.419, 2.084) 0°`

这些数值与官方 `race_with_board.world` 一致（官方文件里 `test2` 模型位移 + 各 link 局部位姿
换算后的绝对值）。

## 7. 识别牌随机摆放

`scripts/spawn_boards.py` 复刻官方规则：水果 / 蔬菜 / 甜品各取一块，随机分配到 A、B、C
三个房间（种类不重复），位置在房间内的窗口随机：

```python
ROOMS = {
  "A": ((0.00, 0.95), (1.40, 3.35)),
  "B": ((1.50, 2.50), (1.40, 3.35)),
  "C": ((3.50, 4.30), (1.40, 3.35)),
}
```

- 固定布局：`roslaunch ... seed:=42`
- 完全回放：`roslaunch ... boards:=false` 后手动传 `~layout`：

```bash
rosrun xunfei_2025_track spawn_boards.py \
  _layout:='{"A":{"category":"fruit","model":"xf_fruit2_board","x":0.4,"y":2.1},
             "B":{"category":"vegetable","model":"xf_vage1_board","x":2.0,"y":2.0},
             "C":{"category":"dessert","model":"xf_dessert3_board","x":4.0,"y":1.8}}'
```

摆放结果同时发布在 `/xunfei/board_layout`。

## 8. 静态地图

`maps/xunfei_2025.yaml`：分辨率 0.05 m/px，尺寸 108×86，原点 `(−0.575, −0.625)`，
由 `worlds/xunfei_2025.world` 的碰撞体直接栅格化得到（不含地面色块）：墙 = 0，
场地内 = 254，场地外一圈 = 205（unknown）。

```bash
rosrun map_server map_server $(rospack find xunfei_2025_track)/maps/xunfei_2025.yaml
# 或者
roslaunch xunfei_2025_track view_map.launch

# 建图演示（另开一个终端）
roslaunch xunfei_2025_track slam.launch
```

要做 SLAM，直接用 `/scan` + gmapping/cartographer 建图即可，几何与官方 `0114.pgm` 同源。

## 9. 与官方场景的差异

| 项目 | 官方 `race_with_board.world` | 本包 |
|---|---|---|
| 文件形态 | Gazebo 保存的快照，含 `<state>`、嵌套 `test2` 模型 | 拍平为独立墙体，去掉 `<state>` |
| ROS 接口 | 无插件（靠 launch 里的 `gazebo_ros`） | world 内直接带 `libgazebo_ros_init/factory` |
| 地面 | 纯灰 | 增加了纯视觉的 A/B/C/启动区色块（无碰撞） |
| 车模 | 无 | 附带示例底盘，可关掉 |
| 板卡 | 三块静态挡板 + 运行脚本 | 同样三块，脚本升级为可复现/可回放 |

## 10. 换成自己的车

1. 把自己的 URDF/Xacro 放进 `urdf/`；
2. 改 `launch/xunfei_2025.launch` 里 `robot_description` 的 xacro 路径；
3. 保持根 link 为 `base_footprint`（或在 launch 里改 `-z` 和 `robotBaseFrame`），
   `spawn_model` 的 `-model ucar -x ... -Y ...` 不用动。

## 11. 常见问题

**`CMake Error ... Unknown CMake command "catkin_workspace"`** —— `src/CMakeLists.txt`
不是 Noetic 的 toplevel 版本。用 ROS 自带的那份覆盖掉：

```bash
cd <工作空间根目录>
rm -f src/CMakeLists.txt
cp /opt/ros/noetic/share/catkin/cmake/toplevel.cmake src/CMakeLists.txt
rm -rf build devel
catkin_make
```

或者 `rm src/CMakeLists.txt && catkin_init_workspace src`（效果相同，生成的是软链）。

**识别牌是白板/没有贴图** —— `GAZEBO_MODEL_PATH` 没包含本包 `models/`。
launch 里已经用 `<env>` 设好；如果你是手动 `gazebo`，请：

```bash
export GAZEBO_MODEL_PATH=$GAZEBO_MODEL_PATH:$(rospack find xunfei_2025_track)/models
```

**`spawn_boards.py: Permission denied`** —— Windows 解压丢了可执行位，`chmod +x` 即可。

**Gazebo 打不开 / 黑屏** —— 无 GPU 的服务器用 `gui:=false`，或
`export LIBGL_ALWAYS_SOFTWARE=1`。

**想改场地尺寸** —— 改 `worlds/xunfei_2025.world` 里各 `<model>` 的 `<pose>` / `<size>`，
或改 `tools/gen_world.py` 的 `WALLS` 列表后重新生成（三个脚本都不依赖 ROS）：

```bash
python3 tools/gen_world.py                     # 重新生成 world
python3 tools/world_to_map.py \
    src/xunfei_2025_track/worlds/xunfei_2025.world \
    src/xunfei_2025_track/maps --name xunfei_2025   # 重新生成 map
python3 tools/make_plan_poster.py              # 重新生成 docs/track_plan.png
```

## 12. 实体赛道（5 × 5 m）

规则里的「实际赛事场地」是另一块 5 m × 5 m 的场地，和仿真那个 4×5 m 的三房间场地**不是同一块**。
这一版按官方平面图重建，用于**视觉巡线**调试：

```bash
roslaunch xunfei_2025_track xunfei_2025_real.launch
```

![实体赛道](docs/real_arena_plan.png)

坐标由官方平面图（131.6 px/m）逐像素量出：

| 元素 | 位置 |
|---|---|
| 场地 | 5.00 × 5.00 m，边界线 2 cm |
| 功能分区线 | x = 2.50，y 0 至 3.93；顶部另有一段 4.50 至 5.00（中间 3.93–4.50 是过道） |
| 拣货区货架线 | y = 2.03 / 1.57 / 1.11 / 0.56，加 x = 0.53（启动区右边线） |
| 任务框 | 领取任务 (0.98–1.50, 0.56–1.11)、等待任务 (1.00–1.50, 3.44–3.94) |
| 环形巡线 | 圆心 (3.72, 2.03)，外径 R 0.59、内径 R 0.33（车道净宽 0.26 m），线宽 1.5 cm |
| 直线通道 | x 3.53 与 3.93 两条线，净宽 0.40 m，从 y 0.50 到圆环底部 1.44 |
| 终点 | (3.48…3.98, 0…0.50)，入口处黄色计时条 |
| 启动区 | (0…0.53, 0…0.56)，小车默认生成在 (0.25, 0.25) |
| 挡板 | 4 块 0.52 × 0.30 m（顶部 1、左侧 2、中部 1）+ 2 块「1 号 / 2 号标牌」 |
| 入口 | 路标墙体止于 x 2.90 与 4.57，两端留 0.40 m 豁口；4 条斜线（内外各 2）汇入圆环 |

说明：

- 地面标线（边界、货架线、1.5 cm 巡线）是**贴图**，不是碰撞体，不挡车；四周有一圈 2 cm × 0.30 m 的边框墙，**贴在 5×5 边界外侧**（-0.01 / 5.01），所以不会挡住贴边的挡板。
- 三块识别牌会随机摆在拣货区（`boards_area:=pick`），也可 `boards:=false` 手动放。
- 激光雷达会扫到边框墙和挡板，可以直接用 `maps/xunfei_2025_real.yaml` 或跑一次 gmapping 对比。
- 巡线算法要的「黑线」在贴图里，相机（`/camera/image_raw`）俯视即可做视觉巡线。

## 13. 来源

- 官方规则与场地说明：[第二十届讯飞智慧生活挑战赛比赛通知](http://irobotis-atg.robot-china.com/news/itemid-14629.shtml)
- 官方场景文件（参赛队公开）：<https://gitee.com/liu-jinnidie/20>
- 识别牌模型与贴图版权归科大讯飞，本包仅用于学习与参赛调试。
