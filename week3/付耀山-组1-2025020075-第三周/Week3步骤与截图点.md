# Week3 步骤与截图点（按 Week2 的方式）

> 重要：任务书里写的 `~/Week2/catkin_ws` 与你机器上的实际路径不同。你的工作空间是 `~/catkin_ws`，下面所有命令都用实际路径。

---

## 阶段 0：开工准备（先做）

打开一个终端，先加载环境并检查：

```bash
source /opt/ros/noetic/setup.bash
source ~/catkin_ws/devel/setup.bash
rosversion -d
rospack find beginner_tutorials
```

`rosversion -d` 应输出 `noetic`，`rospack find` 应显示 `/home/fu/catkin_ws/src/beginner_tutorials`。

按任务书检查工具，缺哪个装哪个：

```bash
rospack find tf2_tools          || sudo apt install -y ros-noetic-tf2-tools
command -v dot                  || sudo apt install -y graphviz
rospack find rviz               || sudo apt install -y ros-noetic-rviz
rospack find gazebo_ros         || sudo apt install -y ros-noetic-gazebo-ros-pkgs
rospack find gazebo_plugins     || sudo apt install -y ros-noetic-gazebo-plugins
rospack find teleop_twist_keyboard || sudo apt install -y ros-noetic-teleop-twist-keyboard
rospack find xacro              || sudo apt install -y ros-noetic-xacro
```

建好本周提交目录（我已经帮你建好）：

```bash
mkdir -p ~/Week3/{srv,scripts,images,urdf,worlds,bags,launch}
```

以后每个新终端都要先 `source ~/catkin_ws/devel/setup.bash`。

---

## 任务 1：Python 服务端与客户端（服务请求/响应）

### 1.1 定义服务接口

在 `~/catkin_ws/src/beginner_tutorials/srv/AddTwoInts.srv` 写入：

```
int64 a
int64 b
---
int64 sum
```

### 1.2 修改 package.xml

在 `~/catkin_ws/src/beginner_tutorials/package.xml` 的 `<buildtool_depend>catkin</buildtool_depend>` 下面加：

```xml
<build_depend>message_generation</build_depend>
<exec_depend>message_runtime</exec_depend>
```

### 1.3 修改 CMakeLists.txt

1) 在 `find_package(catkin REQUIRED COMPONENTS ...)` 里加上 `message_generation`，变成：

```cmake
find_package(catkin REQUIRED COMPONENTS
  rospy roscpp
  std_msgs
  message_generation
)
```

2) 在 `find_package` 之后、`catkin_package` 之前加：

```cmake
add_service_files(FILES AddTwoInts.srv)
generate_messages(DEPENDENCIES std_msgs)
```

3) 在 `catkin_package(...)` 的 `CATKIN_DEPENDS` 里加上 `message_runtime`：

```cmake
CATKIN_DEPENDS rospy roscpp std_msgs message_runtime
```

4) 在文件末尾追加安装规则（保留 Week2 那行，另起一行）：

```cmake
catkin_install_python(PROGRAMS scripts/add_two_ints_server.py scripts/add_two_ints_client.py DESTINATION ${CATKIN_PACKAGE_BIN_DESTINATION})
```

5) 回到工作空间编译：

```bash
cd ~/catkin_ws && catkin_make
```

### 1.4 写服务端

`~/catkin_ws/src/beginner_tutorials/scripts/add_two_ints_server.py`：

```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from beginner_tutorials.srv import AddTwoInts, AddTwoIntsResponse
import rospy

def handle_add(req):
    rospy.loginfo("Request: a=%d, b=%d" % (req.a, req.b))
    return AddTwoIntsResponse(req.a + req.b)

def server():
    rospy.init_node('add_two_ints_server')
    rospy.Service('/add_two_ints', AddTwoInts, handle_add)
    rospy.loginfo("Ready to add two ints.")
    rospy.spin()

if __name__ == '__main__':
    server()
```

### 1.5 写客户端

`~/catkin_ws/src/beginner_tutorials/scripts/add_two_ints_client.py`：

```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
import rospy
from beginner_tutorials.srv import AddTwoInts

def call(x, y):
    rospy.wait_for_service('/add_two_ints')
    try:
        proxy = rospy.ServiceProxy('/add_two_ints', AddTwoInts)
        return proxy(x, y).sum
    except rospy.ServiceException as e:
        rospy.logerr("Service call failed: %s" % e)

if __name__ == '__main__':
    if len(sys.argv) != 3:
        print("Usage: add_two_ints_client.py X Y")
        sys.exit(1)
    x, y = int(sys.argv[1]), int(sys.argv[2])
    print("Requesting %d + %d" % (x, y))
    print("Result: %d" % call(x, y))
```

### 1.6 赋权并运行

```bash
chmod +x ~/catkin_ws/src/beginner_tutorials/scripts/add_two_ints_*.py
source ~/catkin_ws/devel/setup.bash
roscore
```

新终端 A（服务端，保持运行）：

```bash
source ~/catkin_ws/devel/setup.bash
rosrun beginner_tutorials add_two_ints_server.py
```

新终端 B（客户端）：

```bash
source ~/catkin_ws/devel/setup.bash
rosrun beginner_tutorials add_two_ints_client.py 2 3
```

★**截图 1**：终端 A——服务端打印 `Request: a=2, b=3`。
★**截图 2**：终端 B——客户端打印 `Requesting 2 + 3` 和 `Result: 5`（再跑一次 `7 8` 得 `15` 写进报告）。

报告里写清楚：请求由**客户端**发出，计算与响应由**服务端**完成；服务名 `/add_two_ints`，类型 `beginner_tutorials/AddTwoInts`。

---

## 任务 2：构建 TF 树（重点）

先结束任务 1 的服务端（`Ctrl+C`），**保留 ROS Master**。若 roscore 停了就重开。然后：

```bash
rosparam set /use_sim_time false
```

目标树：

```
odom → base_link → laser
                → imu_link
                → camera_link → camera_optical_frame
```

### 2.1 动态 TF：pose_to_tf.py

`~/catkin_ws/src/beginner_tutorials/scripts/pose_to_tf.py`：

```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import rospy
import tf.transformations as tft
from tf2_ros import TransformBroadcaster
from geometry_msgs.msg import TransformStamped
from turtlesim.msg import Pose

first = None
br = None

def cb(msg):
    global first
    if first is None:
        first = (msg.x, msg.y)
    t = TransformStamped()
    t.header.stamp = rospy.Time.now()
    t.header.frame_id = 'odom'
    t.child_frame_id = 'base_link'
    t.transform.translation.x = msg.x - first[0]
    t.transform.translation.y = msg.y - first[1]
    t.transform.translation.z = 0.0
    q = tft.quaternion_from_euler(0, 0, msg.theta)
    t.transform.rotation.x = q[0]
    t.transform.rotation.y = q[1]
    t.transform.rotation.z = q[2]
    t.transform.rotation.w = q[3]
    br.sendTransform(t)

if __name__ == '__main__':
    rospy.init_node('pose_to_tf')
    br = TransformBroadcaster()
    rospy.Subscriber('/turtle1/pose', Pose, cb)
    rospy.spin()
```

在 CMakeLists.txt 末尾追加：

```cmake
catkin_install_python(PROGRAMS scripts/pose_to_tf.py DESTINATION ${CATKIN_PACKAGE_BIN_DESTINATION})
```

然后 `cd ~/catkin_ws && catkin_make`。

### 2.2 静态 TF launch

`~/catkin_ws/src/beginner_tutorials/launch/week3_static_tf.launch`：

```xml
<launch>
  <node pkg="tf2_ros" type="static_transform_publisher" name="laser_tf"
        args="0.10 0.0 0.15 0 0 0 base_link laser" />
  <node pkg="tf2_ros" type="static_transform_publisher" name="imu_tf"
        args="0.0 0.0 0.05 0 0 0 base_link imu_link" />
  <node pkg="tf2_ros" type="static_transform_publisher" name="camera_tf"
        args="0.20 0.0 0.30 0 0 0 base_link camera_link" />
  <node pkg="tf2_ros" type="static_transform_publisher" name="camera_optical_tf"
        args="0 0 0 -1.5707963 0 -1.5707963 camera_link camera_optical_frame" />
</launch>
```

参数顺序是 `x y z yaw pitch roll 父坐标系 子坐标系`。相机安装：`camera_link` 相对 `base_link` 前移 0.20 m、上移 0.30 m；`camera_optical_frame` 按 REP 103：x 向右、y 向下、z 向前，所以 yaw=-90°、roll=-90°。雷达和 IMU 的安装位姿上面给的是示例，你可以自己改，但报告要写清数值。

### 2.3 启动与核对

三个终端分别做：

```bash
# 终端 A：小乌龟
rosrun turtlesim turtlesim_node
# 终端 B：键盘控制（点这个终端才有焦点）
rosrun turtlesim turtle_teleop_key
# 终端 C：先静态 TF，再动态 TF
source ~/catkin_ws/devel/setup.bash
roslaunch beginner_tutorials week3_static_tf.launch
```

另开终端 D：

```bash
source ~/catkin_ws/devel/setup.bash
rosrun beginner_tutorials pose_to_tf.py
```

**等 TF 节点开始发布后再移动乌龟**。核对命令：

```bash
rosrun tf tf_echo odom base_link
rosrun tf tf_echo odom camera_optical_frame
rosrun tf tf_echo base_link camera_link
rosrun tf tf_echo camera_link camera_optical_frame
```

生成 TF 树 PDF：

```bash
cd ~/Week3
rosrun tf2_tools view_frames.py
```

在当前目录得到 `frames.pdf`，拷到 `~/Week3/frames.pdf`。

★**截图 3**：运动前 `tf_echo odom base_link` 和 `tf_echo odom camera_optical_frame` 的读数。
★**截图 4**：移动/转向乌龟后的同样两条 `tf_echo` 读数。
★**截图 5**：`view_frames.py` 生成 PDF 的终端 + `frames.pdf` 树图（能看清 5 个节点和箭头）。

报告里写：静态变换的父/子坐标系、三维平移和方向；从 `odom` 到 `camera_optical_frame` 依次经过 `odom → base_link → camera_link → camera_optical_frame`；车体运动改变 `odom → base_link`，但 `base_link → camera_link → camera_optical_frame` 的固定安装关系不变。

---

## 任务 3：RViz 对比参考系（重点）

保持任务 2 的 TF 树发布和小乌龟运行，另开终端：

```bash
source ~/catkin_ws/devel/setup.bash
rosrun rviz rviz
```

1) `Global Options → Fixed Frame` 设为 `odom`；
2) `Add` → `TF` 显示（勾住）；
3) `Add` → `Axes`，把该显示项的 `Reference Frame` 设为 `camera_link`；
4) 移动或转动乌龟，观察 `base_link` 和 `camera_link` 相对 `odom` 的变化；
5) 再把 `Fixed Frame` 改成 `base_link`，同一棵 TF 树对比显示。

★**截图 6**：Fixed Frame = `odom`，能看清 TF 树和相机 Axes。
★**截图 7**：Fixed Frame = `base_link`，同样显示。

报告写明：两张图各自的参考系；相机相对车体的安装关系不随 Fixed Frame 改变，因为它是静态 TF 发布的固定变换，变化的只是观察基准。

---

## 任务 4：Gazebo 四轮车 + rosbag 回放

先结束 Turtlesim、键盘控制和 TF 发布进程，**保留 roscore**。

### 4.1 世界文件

`~/Week3/worlds/week3.world`（简单空场景 + 地面 