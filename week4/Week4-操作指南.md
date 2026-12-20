# Week4 操作指南（项目1 · 从车载图像建立 ORB 特征对应）

> 姓名：付耀山　｜　组号：1　｜　学号：2025020075
> 本文件是「一步步做什么 + 在哪里截图」的操作指南。报告正文见 `doc/team_付耀山_week4_final.md`。

---

## 0. 先说清楚：不用装新系统

- 你 Week1 装好的 **Ubuntu 20.04 双系统 + ROS Noetic** 就够用。
- 本周只用到 **Python 3 + OpenCV + NumPy + rosbags**，不需要 ROS 节点、不需要 Gazebo。
- 只在 Ubuntu 里装几个 Python 库即可（见第 2 步）。
- 教师发的原始包 `project1_camera_loop.bag`（约 580.4 MiB）**不要上传 GitHub**，只放本地，报告里记录文件名、SHA-256 和本地放置位置。

**任务已知事实（我已替你从包里核对过，可直接写进报告）：**

| 项目 | 值 |
|------|-----|
| 话题1（图像） | `/ascamera_hp60c_ln_1/rgb/image0`，1248 条 |
| 话题2（标定） | `/ascamera_hp60c_ln_1/rgb/camera_info`，1249 条 |
| 图像规格 | 640×480、编码 `bgr8`、frame_id=`color0` |
| 消息数差 | 标定比图像多 1 条，多的是**包内最后一条**（时间戳 1797413128897752394），无对应图像 |
| A / B / C 帧号 | 按 image0 读取顺序 0 起编号：A=162、B=174、C=199 |
| A–B 间隔 | 12 帧；A–C 间隔 37 帧 |
| ORB 参数 | nfeatures=1000、WTA_K=2，其余默认 |
| 原包 SHA-256 | `800e211820b4312325470c9653a8589960d1f41782dc99062a236a093c36ea1f` |

---

## 1. 放文件

把教师发的 `project1_camera_loop.bag` 放到 Ubuntu 家目录，例如：

```
~/Week4/project1_camera_loop.bag
```

把本作业文件夹的 `code/` 四个 `.py` 文件也放到同一目录：

```
~/Week4/
├── project1_camera_loop.bag
├── code/
│   ├── week4_common.py
│   ├── task1_read_features.py
│   ├── task2_match_ab.py
│   └── task3_compare.py
├── images/     （脚本会自动写入）
├── results/    （脚本会自动写入）
└── logs/       （脚本会自动写入）
```

---

## 2. 装 Python 库（Ubuntu 终端）

```bash
sudo apt update
sudo apt install python3-opencv python3-numpy -y
pip3 install rosbags
```

验证：

```bash
python3 -c "import cv2, numpy, rosbags; print(cv2.__version__, numpy.__version__)"
```

> 说明：OpenCV 版本以你本机实际输出为准，写进报告即可（老师要求保留 OpenCV 版本）。推荐用系统自带的 `python3-opencv`，版本一般是 4.2.0。

**截图点 ①**：终端显示库版本号成功的画面。

---

## 3. 任务 1：读取车载观测并提取特征

目标：按 stamp 精确配对、检查坐标系/尺寸/编码/内参、原帧存无损 PNG、BGR 转灰度、ORB 提取并保存坐标与描述子、三帧标关键点。

### 3.1 运行

```bash
cd ~/Week4
python3 code/task1_read_features.py project1_camera_loop.bag .
```

脚本会打印：两路消息数、配对成功数、无标定图像数、多余标定时间戳、三帧关键点数、一个像素及其同编号描述子示例。

### 3.2 应得到（对照检查）

```
image0 消息数=1248  camera_info 消息数=1249
精确配对成功=1248  无标定的图像=0  多余标定=1
帧A(#162) 640x480 frame_id=color0 关键点≈996
帧B(#174) 640x480 frame_id=color0 关键点≈984
帧C(#199) 640x480 frame_id=color0 关键点≈954
```

输出文件：
- `results/frames.json`（帧号、原图相对路径、纳秒时间戳、尺寸、坐标系、K、D、畸变模型、软件版本、参数）
- `results/orb_features.npz`（三帧像素坐标 + 同次提取的描述子）
- `images/frame_A.png`、`frame_B.png`、`frame_C.png`（原帧无损）
- `images/keypoints_A.png` 等（三帧关键点）

**截图点 ②**：终端运行输出（消息数/配对/关键点数）。
**截图点 ③**：`keypoints_A.png` 打开的样子（三帧关键点图任选其一或拼在一起）。

> 关键问答（报告里要写）：**两路消息数相差 1 条怎么处理？** 答：按 `header.stamp`（纳秒）精确配对，不用序号。1248 张图像全部能配上标定；多出的 1 条标定是包内最后一条，没有对应图像，予以丢弃并在 frames.json 中说明。

> 可追溯性：报告里要「从任一帧指出一个像素及同编号的描述子」。用 frames.json / 日志里的示例：帧 A 第 0 号关键点像素 (u,v)=(568.0,315.0)，其描述子前 8 字节 = [198,205,120,242,230,168,222,228]，描述子与关键点同次 ORB 提取、按编号一一对应。

---

## 4. 任务 2：实现匹配与往返检查（A–B）

目标：自行实现汉明距离、最近邻、双向一致性筛选；距离并列取较小编号；按 A 编号遍历，每个 A 点一个候选；保留条件 = A 的 i 找到 B 的 j 且 j 反查仍得 i。

### 4.1 运行

```bash
python3 code/task2_match_ab.py .
```

### 4.2 应得到（对照检查）

```
候选总数=996  保留数=508  剔除数=488  保留率=0.5100
保留样例: A#4 -> B#70 (d=19), B#70 反查 -> A#4, mutual=True
剔除样例: A#0 -> B#10 (d=40), B#10 反查 -> A#218, mutual=False
独立核对: 模块距离=19, 独立逐位异或计数=19, 一致=True
```

输出文件：
- `images/match_ab_before.png`（筛选前，红线）
- `images/match_ab_after.png`（筛选后，绿线）
- `images/texture_compare.png`（保留点/剔除点两图局部纹理对比）
- `results/match_ab_stats.json`

**截图点 ④**：终端输出（候选/保留/剔除数 + 往返编号 + 独立核对）。
**截图点 ⑤**：`match_ab_before.png` 与 `match_ab_after.png` 对比（筛选前杂乱、筛选后清爽）。

> 报告里要写：各选一条保留和剔除记录，列出往返编号并比较三处局部纹理（保留样例两图纹理相似、剔除样例纹理差异大）；用独立距离计算核对至少一条（这里已用 Python 位计数独立核对 d=19 一致）；说明为什么互选仍可能出错（重复纹理/低纹理区域导致多个点描述子接近，互选只是局部最近，不保证几何正确，Week5 用几何检验进一步剔除）。

---

## 5. 任务 3：比较间隔并交付两组点对（A–C）

目标：固定 A 和提取参数，B 换 C 复测；比较 12 帧与 37 帧的候选数、保留数、保留率、位移中位数与分布。

### 5.1 运行

```bash
python3 code/task3_compare.py .
```

### 5.2 应得到（对照检查）

```
A-B 相差12帧: 候选=996 保留=508 保留率=0.5100 位移中位数=7.755px
A-C 相差37帧: 候选=996 保留=428 保留率=0.4297 位移中位数=14.527px
读回核对 A–B: 表内hamming=19 重算=19 一致 像素一致
读回核对 A–C: 表内hamming=53 重算=53 一致 像素一致
```

输出文件：
- `images/match_ac_after.png`（A–C 连线图）
- `results/compare_table.csv`（对照表）
- `results/match_pairs_ab.csv`（A–B 点对）
- `results/match_pairs.csv`（A–C 点对，image_b 列指向 C）
- `results/compare_summary.json`

两张 CSV 列名统一为：
```
image_a,image_b,idx_a,idx_b,u_a,v_a,u_b,v_b,hamming
```
（u 为列、v 为行；位移在两张原图各自坐标中计算，不含拼图偏移。）

**截图点 ⑥**：终端输出（间隔对照 + 读回核对）。
**截图点 ⑦**：`compare_table.csv` 用表格/编辑器打开的样子。
**截图点 ⑧**：`match_ac_after.png`。

> 报告里要写：优先尝试哪一对及理由——**优先 A–B（12 帧）**，因为保留率更高（51.0% vs 43.0%）、位移中位数更小（7.755px vs 14.527px），对应点更可靠；Week5 再用几何检验判断，暂不把匹配点当地图点。

---

## 6. 写报告

按 `doc/team_付耀山_week4_final.md` 模板填写（草稿版另存为 `team_付耀山_week4_draft.md`）。报告用**相对路径**引用图片，例如 `![关键点](images/keypoints_A.png)`。

必含：运行方法、核对依据、一处调整的理由和复测前后结果、OpenCV 版本。

---

## 7. 提交

1. 个人 GitHub 仓库 `wozhenshifule1/work_2025020075` 的 `Week4/` 目录上传：代码、日志、报告、结果文件（CSV/JSON/NPZ/图片）。
   - **不要上传** `project1_camera_loop.bag`（报告里只记录文件名、SHA-256、本地放置方法）。
2. 把完整作业（含原包）打包发给组长，组长统一发老师邮箱。

---

## 截图清单汇总

| 编号 | 内容 |
|------|------|
| ① | 库安装/版本验证成功 |
| ② | 任务1 运行输出（消息数/配对/关键点） |
| ③ | 关键点图 keypoints_A.png |
| ④ | 任务2 输出（候选/保留/剔除/往返编号/独立核对） |
| ⑤ | 筛选前后连线图对比 |
| ⑥ | 任务3 输出（间隔对照/读回核对） |
| ⑦ | compare_table.csv 对照表 |
| ⑧ | match_ac_after.png |
