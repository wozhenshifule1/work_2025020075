# 第三周任务报告（最终版）

**github 仓库位置（Week3 目录）**

https://github.com/wozhenshifule1/work_2025020075/tree/main/week3


姓名：付耀山　　日期：2026-12-14

## 一、实训环境

- 系统：Ubuntu 20.04，ROS 1 Noetic，Python 3
- catkin 工作空间：`~/catkin_ws`（以本机实际路径为准，任务书中的 `~/Week2/catkin_ws` 为本机工作空间的等价路径）
- 本周复用第二周的 `beginner_tutorials` 功能包，未重装系统
- 补全的工具包：`ros-noetic-tf2-tools`、`ros-noetic-teleop-twist-keyboard`

每个新终端均先加载环境：

```bash
source /opt/ros/noetic/setup.bash
source ~/catkin_ws/devel/setup.bash
```

`rosversion -d` 输出 `noetic`，`rospack find beginner_tutorials` 返回 `/home/fu/catkin_ws/src/beginner_tutorials`。

---

## 二、任务 1：Python 服务端与客户端

### 2.1 服务接口

在 `srv/AddTwoInts.srv` 定义请求 `int64 a`、`int64 b`，响应 `int64 sum`。修改 `package.xml` 增加 `message_generation` / `message_runtime` 依赖，修改 `CMakeLists.txt`：

```cmake
find_package(catkin REQUIRED COMPONENTS rospy roscpp std_msgs message_generation)
add_service_files(FILES AddTwoInts.srv)
generate_messages(DEPENDENCIES std_msgs)
catkin_package(CATKIN_DEPENDS rospy roscpp std_msgs message_runtime)
catkin_install_python(PROGRAMS scripts/add_two_ints_server.py scripts/add_two_ints_client.py
  DESTINATION ${CATKIN_PACKAGE_BIN_DESTINATION})
```

`catkin_make` 后生成 Python 服务类型。

### 2.2 运行与核对

三个终端：`roscore` → `rosrun beginner_tutorials add_two_ints_server.py` → `rosrun beginner_tutorials add_two_ints_client.py 2 3`。

服务端打印 `Request: a=2, b=3`，客户端打印 `Requesting 2 + 3` 与 `Result: 5`。另以 `rosservice call /add_two_ints "a: 7, b: 8"` 复核，返回 `sum: 15`。

![截图1 服务端](images/task01_service_server.jpg)
![截图2 客户端](images/task02_service_client.png)

**分工说明**：请求由**客户端**通过 `ServiceProxy` 发出（`rosrun ... add_two_ints_client.py 2 3`）；加法计算与响应由**服务端**在回调函数 `handle_add` 中完成，返回 `AddTwoIntsResponse(a+b)`。服务名 `/add_two_ints`，类型 `beginner_tutorials/AddTwoInts`。

---

## 三、任务 2：构建车体与传感器的三维 TF 树（重点）

### 3.1 动态变换 odom → base_link

`scripts/pose_to_tf.py` 订阅 `/turtle1/pose`，以第一帧的 (x, y) 为平移原点，用 `tf.transformations.quaternion_from_euler(0, 0, theta)` 把偏航角转成四元数，以当前 ROS 时间戳通过 `tf2_ros.TransformBroadcaster` 发布 `odom → base_link`。

### 3.2 静态安装变换

`launch/week3_static_tf.launch` 用四个 `static_transform_publisher` 发布：

| 父坐标系 | 子坐标系 | 平移 (x, y, z) | 旋转 (yaw, pitch, roll) |
|---|---|---|---|
| base_link | laser | (0.10, 0, 0.15) | (0, 0, 0) |
| base_link | imu_link | (0, 0, 0.05) | (0, 0, 0) |
| base_link | camera_link | (0.20, 0, 0.30) | (0, 0, 0) |
| camera_link | camera_optical_frame | (0, 0, 0) | (−90°, 0, −90°) |

相机安装坐标系相对车体前移 0.20 m、上移 0.30 m，朝向与车体一致。`camera_optical_frame` 按 REP 103 设置：x 轴指向图像右侧，y 轴指向图像下方，z 轴指向相机光轴前方。

### 3.3 核对结果

四个终端启动：Turtlesim、键盘控制、静态 TF launch、动态 TF。设 `/use_sim_time false`，待 TF 开始发布后再移动乌龟。

- 运动前 `tf_echo odom base_link`：`Translation: [0.000, 0.000, 0.000]`，四元数单位旋转；
- 运动后：`Translation: [1.097, 2.439, 0.000]`、`RPY (degree) ... -53.170`，随乌龟位姿正确变化。

![截图3 运动前](images/task03_tf_before.jpg)
![截图4 运动后](images/task04_tf_after.jpg)

用 `rosrun tf2_tools view_frames.py` 生成 `frames.pdf`，核对得到的 TF 树结构如下：

```
odom → base_link → laser
                 → imu_link
                 → camera_link → camera_optical_frame
```

> 注：原始 `frames.png` 树图由 `view_frames.py` 在 Ubuntu 本机生成（189 KB），未随本次分享数据导出；其结构已用上方文字完整给出，原件可从 `Week3.zip` 补充。

从 `odom` 到 `camera_optical_frame` 依次经过 `odom → base_link → camera_link → camera_optical_frame`。车体运动只改变 `odom → base_link`；`base_link → camera_link → camera_optical_frame` 是由静态 TF 发布的固定安装关系，不随车体运动改变。树中每个子节点都只有一个父节点。

---

## 四、任务 3：在 RViz 中对比参考系（重点）

保持任务 2 的 TF 树运行，`rosrun rviz rviz`，添加 `TF` 显示与 `Axes` 显示（Axes 的 `Reference Frame` 设为 `camera_link`）。

- Fixed Frame = `odom`：以世界系为观察基准，能看到 `base_link`、`camera_link` 随乌龟运动而移动；
- Fixed Frame = `base_link`：以车体为观察基准，车体静止在原点，相机分支相对它的位置固定。

![截图6 Fixed Frame=odom](images/task06_rviz_odom.jpg)
![截图7 Fixed Frame=base_link](images/task07_rviz_baselink.jpg)

两种方式下相机相对车体的安装关系保持一致，因为该关系由静态 TF 固定发布；改变的只是观察基准（Fixed Frame），不是坐标系之间的实际变换。

---

## 五、任务 4：构建四轮仿真车并录制、回放运动

### 5.1 场景与车模

`worlds/week3.world` 是空世界 + `ground_plane` + `sun` + 重力。`urdf/week3_car.xacro` 定义底盘（0.30×0.20×0.10 m，质量 2 kg）与四个车轮（半径 0.05 m、宽 0.03 m，质量各 0.2 kg），四个 `continuous` 轮关节，均设置了 visual / collision / inertial。驱动用 `libgazebo_ros_skid_steer_drive.so`，配置四个轮关节、`/cmd_vel` 输入、`/odom` 输出、`odom → base_link` TF 广播。

启动命令：

```bash
rosparam set /robot_description "$(xacro ~/Week3/urdf/week3_car.xacro)"
rosrun gazebo_ros spawn_model -param /robot_description -urdf -model week3_car -z 0.10
```

![过程图 车模生成](images/task08_gazebo_spawn.jpg)

话题检查确认 `/cmd_vel`、`/odom`、`/tf`、`/clock` 全部存在，插件正常加载。

### 5.2 键盘控制

```bash
rosrun teleop_twist_keyboard teleop_twist_keyboard.py cmd_vel:=/cmd_vel
```

按 `i` 前进、`j`/`l` 转向、`,` 后退、`k` 停车。`rostopic echo /odom` 读到 `position: x=1.887, y=0.260`，证明小车确实移动并转向。

![截图8 Gazebo与键盘控制](images/task08_teleop.jpg)

### 5.3 录制 bag

```bash
cd ~/Week3/bags
rosbag record -O week3_run.bag /cmd_vel /odom /tf /tf_static /clock
```

录制一段"直行 → 转向 → 停车"的运动后 `Ctrl+C` 停止。`rosbag info` 结果：时长 32.0 s，大小 3.5 MB，共 35496 条消息；话题 `/clock`（32037）、`/cmd_vel`（256）、`/odom`（1601）、`/tf`（1602）。`/tf_static` 未录到，因为车模采用动态 TF 广播而非 `static_transform_publisher`。

![截图9 rosbag info](images/task09_rosbag_info.jpg)

### 5.4 关闭 Gazebo 后 RViz 回放

停止 Gazebo、键盘控制及仿真位姿发布，保留 roscore。设 `/use_sim_time true`，RViz 中 Fixed Frame = `odom`，添加 `TF` 与 `Odometry`（Topic = `/odom`，Keep = 1000，并关闭 Covariance 显示以免椭球遮挡视野）。回放命令：

```bash
rosbag play --clock -l -r 0.5 ~/Week3/bags/week3_run.bag
```

`-r 0.5` 半速播放、`-l` 循环播放，便于观察与截图。画面中可见小车坐标系沿轨迹移动，`Odometry` 以红色箭头保留多帧历史位姿，形成完整运动轨迹。

![截图10 RViz回放](images/task10_rviz_replay.jpg)

**数据说明**：`/cmd_vel` 保存键盘发出的速度指令（geometry_msgs/Twist），`/odom` 保存小车位姿与速度估计（nav_msgs/Odometry），`/tf` 保存坐标系之间的变换关系；回放时仿真时钟来自 `rosbag play --clock` 发布的 `/clock` 话题，RViz 设 `/use_sim_time true` 后以该时钟为准。

---

## 六、问题记录

1. `rosservice call` 一开始报 `Unable to load type [beginner_tutorials/AddTwoInts]`，原因是该终端只加载了 `/opt/ros/noetic/setup.bash`，未加载工作空间。补上 `source ~/catkin_ws/devel/setup.bash` 后调用成功，返回 `sum: 15`。
2. RViz 中添加 `Axes` 后找不到 `Reference Frame` 字段：一是 RViz 窗口被其他窗口遮挡，二是 `Axes` 项未展开。将 RViz 切到最前后点击条目前的小三角展开即可看到该字段。
3. 首次回放时 Fixed Frame 误设为 `map`，且 `Odometry → Covariance` 勾选导致画面被半透明椭球糊满，显示 `No Tf data`。真正原因是 `rosbag play` 已播完、无新数据。改为 `odom`、关闭 Covariance、点 `Reset` 重置视角，并用 `--clock -l -r 0.5` 慢速循环回放后解决。
4. 把 TF 树示意图（`odom → base_link → laser` 等文字）误粘贴进终端，报 `找不到命令"odom"`。该图仅为说明文字，不影响 `frames.pdf` 正常生成。
5. 本机缺少 `tf2_tools` 与 `teleop_twist_keyboard`，用 `sudo apt install` 安装对应 ROS 包解决。

---

## 七、提交文件清单

```
Week3/
├── team_付耀山_week3_draft.md
├── team_付耀山_week3_final.md
├── frames.pdf
├── images/
│   ├── task01_service_server.jpg
│   ├── task02_service_client.png
│   ├── task03_tf_before.jpg
│   ├── task04_tf_after.jpg
│   ├── frames.png（从 Week3.zip 补充）
│   ├── task06_rviz_odom.jpg
│   ├── task07_rviz_baselink.jpg
│   ├── task08_gazebo_spawn.jpg
│   ├── task08_teleop.jpg
│   ├── task09_rosbag_info.jpg
│   └── task10_rviz_replay.jpg
├── srv/AddTwoInts.srv
├── scripts/add_two_ints_server.py / add_two_ints_client.py / pose_to_tf.py
├── urdf/week3_car.xacro
├── worlds/week3.world
├── bags/week3_run.bag
└── launch/week3_static_tf.launch
```
