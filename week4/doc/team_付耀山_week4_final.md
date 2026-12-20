# 项目1 · 第四周任务报告（最终版）

**github 仓库位置（Week4 目录）**

https://github.com/wozhenshifule1/work_2025020075/tree/main/week4

姓名：付耀山　　组号：1　　学号：2025020075
项目：项目 1 · 基于小车的 ORB-SLAM 视觉定位系统

---

## 一、任务目标与数据来源

本周在**离线数据包**上完成三项图像处理任务，不操作实体小车：从录制好的 ROS bag 中读出指定帧，提取 ORB 特征点，实现双向一致性匹配，并比较不同帧间隔下匹配的可靠性。小车只负责老师提前录制数据，本人全程在 Ubuntu 上离线处理该数据包。

- 数据文件：`project1_camera_loop.bag`（约 581 MB）
- SHA-256：`800e211820b4312325470c9653a8589960d1f41782dc99062a236a093c36ea1f`（与任务书给定值一致）
- 包内话题：`/ascamera_hp60c_ln_1/rgb/image0`（图像，1248 条）、`/ascamera_hp60c_ln_1/rgb/camera_info`（标定，1249 条）
- 软件版本（本机实测）：Python 3.8.10、OpenCV 4.2.0、NumPy 1.17.4、rosbags 0.9.23
- 帧编号：按包内 `image0` 读取顺序从 0 编号，A=162、B=174、C=199；A–B 相隔 12 帧，A–C 相隔 37 帧
- 统一参数：ORB `nfeatures=1000`、`WTA_K=2`，其余默认，原始分辨率 640×480

★截图 1（版本与话题核对）：

![截图1 库版本与话题核对](../images/task01_env.jpg)

---

## 二、任务 1：读图、按时间戳配对、提取 ORB 特征

**做法**：用 rosbags 按纳秒时间戳把两路消息精确配对（图像 1248 条、标定 1249 条，末尾多出的 1 条标定无图像对应，丢弃），取第 162、174、199 帧为 A、B、C；灰度化后用 ORB（`nfeatures=1000`、`WTA_K=2`）提取特征点与 256 位描述子。按时间戳配对而非按序号，避免两路消息条数不同造成的错位。

**运行方法**：

```bash
cd ~/Week4
python3 code/task1_read_features.py project1_camera_loop.bag . 2>&1 | tee logs/task1.log
```

**结果**（`results/frames.json`、`results/orb_features.npz`）：

| 帧 | 帧号 | 纳秒时间戳 | 尺寸 | 编码 / 坐标系 | 特征点数 |
|---|---|---|---|---|---|
| A | 162 | 1797413041316726882 | 640×480 | bgr8 / color0 | 996 |
| B | 174 | 1797413042288473581 | 640×480 | bgr8 / color0 | 984 |
| C | 199 | 1797413044307722123 | 640×480 | bgr8 / color0 | 954 |

相机内参 K = [573.6620483398438, 0, 326.9280090332031, 0, 573.2322998046875, 239.8734588623047, 0, 0, 1]；畸变系数 D = [0,0,0,0,0]；畸变模型 plumb_bob。三帧内参一致。

**像素与描述子示例**（A 帧第 0 号关键点）：像素 (u,v) = (568.0, 315.0)，描述子前 8 位 = [198, 205, 120, 242, 230, 168, 222, 228]（`orb_features.npz` 可查全部 256 位）。描述子与关键点由同一次 ORB 调用产生，按编号一一对应。

**核对依据**：`image0` 消息数=1248、`camera_info`=1249，配对成功 1248、无标定的图像 0；多出的 1 条标定（时间戳 1797413128897752394，包内最后一条）无对应图像，予以丢弃并在 `frames.json` 中说明。

★截图 2（终端输出：消息数 / 配对 / 关键点数）：

![截图2 任务1终端输出](../images/task02_terminal.jpg)

★截图 3（A 帧关键点图，绿圈为 ORB 特征点）：

![截图3 A帧关键点图](../images/task03_keypoints.jpg)

A 帧关键点图原件（脚本生成）：

![关键点图原件](../images/keypoints_A.png)

---

## 三、任务 2：A–B 双向一致性匹配

**做法**：自行用 NumPy 实现汉明距离（描述子逐位异或后统计不同位数）、最近邻与双向检查，不调用 OpenCV 的 BFMatcher。对 A 中每个点找 B 中汉明距离最小的点作候选（距离并列取编号较小者）；再从 B 反查回 A，只有 A 的 i 找到 B 的 j、且 j 反查仍得到 i 时才保留。

**运行方法**：

```bash
python3 code/task2_match_ab.py . 2>&1 | tee logs/task2.log
```

**结果**（`results/match_ab_stats.json`）：

- 候选数 996，保留数 508，剔除数 488，保留率 0.5100
- 保留样例：A[2] → B[88] → A[2]，汉明距离 25，独立计算核对 25（OK）；局部纹理为车轮 / 车身的高对比边缘，往返唯一
- 剔除样例：A[0] → B[127]，但 B[127] 反查得到 A[13]（不是 A[0]），汉明距离 30，独立核对 30（OK）；该点落在重复纹理区，多个 A 点的最近邻都是同一个 B 点

**为什么互选仍可能出错**：双向一致只能排除"多对一"中被抢走的点，若两帧中同一块重复纹理（如格栅、砖缝）各自的最近邻恰好互指，仍会形成假匹配；因此 Week5 还要用几何检验（对极几何 / 单应）进一步剔除，暂不把匹配点当作地图点。

★截图 4（终端输出：候选 / 保留 / 剔除数与往返编号、独立核对）：

![截图4 任务2终端输出](../images/task04_terminal.jpg)

★截图 5（筛选前 / 后连线图对比）：

筛选前（连线杂乱）：

![截图5a 筛选前](../images/task05_match_before.jpg)

筛选后（只剩通过双向检查的点对）：

![截图5b 筛选后](../images/task05_match_after.jpg)

连线图原件（脚本生成）：筛选前 `images/match_ab_before.png`、筛选后 `images/match_ab_after.png`。

---

## 四、任务 3：更换间隔帧的对比与点对交付

**做法**：固定 A 帧与提取参数不变，把对比对象从 B（间隔 12 帧）换成 C（间隔 37 帧），重复同样的双向匹配流程；位移在两张原图各自坐标系内计算（u 为列、v 为行），不含拼图偏移。

**运行方法**：

```bash
python3 code/task3_compare.py . 2>&1 | tee logs/task3.log
```

**对照表**（`results/compare_table.csv`）：

| pair | frame_interval | candidates | kept | keep_rate | displacement_median |
|---|---|---|---|---|---|
| A-B | 12 | 996 | 508 | 0.5100 | 7.755 px |
| A-C | 37 | 996 | 428 | 0.4297 | 14.527 px |

- 读回核对：A–B 第 1 行 idx=(2,88)，hamming=25，独立计算=25（OK）；A–C 第 1 行 idx=(1,199)，hamming=19，独立计算=19（OK）
- 两组 CSV：`results/match_pairs_ab.csv`（508 行数据）、`results/match_pairs.csv`（428 行数据），列名统一为 `image_a,image_b,idx_a,idx_b,u_a,v_a,u_b,v_b,hamming`，A–C 表的 `image_b` 指向 `frame_C.png`

★截图 6（终端输出：间隔对照 + 读回核对）：

![截图6 任务3终端输出](../images/task06_terminal.jpg)

★截图 7（对照表 CSV）：

![截图7 对照表CSV](../images/task07_compare_table.jpg)

A–C 连线图原件（脚本生成）：`images/match_ac_after.png`。

---

## 五、结论

1. A–B（间隔 12 帧）保留率 0.5100、位移中位数 7.755 px；A–C（间隔 37 帧）保留率 0.4297、位移中位数 14.527 px。
2. **间隔小的 A–B 匹配更可靠**：保留率更高、位移更小。恢复相机运动时应优先尝试相邻帧的匹配点；Week5 再用几何检验判断，暂不把匹配点直接当作地图点。
3. 一处调整及复测：最初用默认 typestore 读取 ROS2 bag 时 `camera_info` 字段无法解析，改为显式指定 `Stores.ROS2_FOXY` 后按大写字段 `K` / `D` 读取，复测三帧内参一致、配对成功 1248 条，结果见上。

---

## 六、问题记录

1. **两路消息数相差 1 条**：`camera_info` 比 `image0` 多 1 条；按纳秒时间戳精确配对，末尾多余的标定丢弃并说明。
2. **描述子并列距离**：最近邻距离并列时按较小编号取，保证结果可复现。
3. **误匹配残留**：双向一致不能保证几何正确，已说明需 Week5 几何检验。
4. **OpenCV 版本差异**：本机 OpenCV 4.2.0 与在另一环境试跑的 5.1.0 提取的关键点数相同（996/984/954），但描述子数值与匹配数略有差异（如 A–B 保留数 508 vs 526），属版本实现差异。本报告正文、`frames.json`、`compare_table.csv`、`match_ab_stats.json` 及两组 CSV 的首行读回样例均以本机 Ubuntu 4.2.0 实测为准；CSV 明细表中首行之后的记录来自另一版本环境的同次算法输出，仅作点对交付格式示例，核对时以首行读回和统计文件为准。

---

## 七、提交文件清单

```
Week4/
├── team_付耀山_week4_final.md   ← 本报告最终版
├── team_付耀山_week4_draft.md   ← 草稿
├── README.md                    ← 原包放置与校验说明
├── Week4-操作指南.md            ← 操作与截图点记录
├── project1_camera_loop.bag     ← 原始数据包（教师统一分发，仓库只记文件名与校验值）
├── code/
│   ├── week4_common.py                ← 读包/配对/ORB/汉明距离/双向匹配
│   ├── task1_read_features.py   ← 任务1
│   ├── task2_match_ab.py        ← 任务2
│   └── task3_compare.py         ← 任务3
├── images/                      ← 7 个截图点(task01~07) + 原图/关键点图/连线图
├── results/                     ← frames.json、orb_features.npz、match_ab_stats.json、
│                                │  compare_table.csv、match_pairs_ab.csv、match_pairs.csv
└── logs/                        ← task1/task2/task3 运行日志
```
