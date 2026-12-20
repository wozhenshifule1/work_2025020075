#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Week4 公共模块：读 bag、图像转换、时间戳、ORB、匹配工具。"""
import cv2
import numpy as np

IMG_TOPIC = '/ascamera_hp60c_ln_1/rgb/image0'
INFO_TOPIC = '/ascamera_hp60c_ln_1/rgb/camera_info'
FRAME_IDS = {'A': 162, 'B': 174, 'C': 199}
ORB_NFEATURES = 1000
ORB_WTA_K = 2


def stamp_ns(header):
    """把 ROS2 header.stamp 转成纳秒整数。"""
    st = header.stamp
    return int(st.sec) * 1_000_000_000 + int(st.nanosec)


def image_to_cv2(msg, want_bgr=True):
    """把 sensor_msgs/Image 转成 OpenCV 图像数组。"""
    dtype = np.uint8
    img = np.frombuffer(msg.data, dtype=dtype).reshape(msg.height, msg.width, -1)
    enc = msg.encoding
    if enc == 'rgb8':
        arr = cv2.cvtColor(img, cv2.COLOR_RGB2BGR) if want_bgr else img
    elif enc in ('bgr8', 'bgra8'):
        arr = img[:, :, :3] if want_bgr else cv2.cvtColor(img[:, :, :3], cv2.COLOR_BGR2RGB)
    elif enc == 'mono8':
        arr = img
    else:
        raise ValueError('unsupported encoding: ' + enc)
    return arr


def make_orb():
    """按任务书统一参数创建 ORB：nfeatures=1000, WTA_K=2。"""
    return cv2.ORB_create(nfeatures=ORB_NFEATURES, WTA_K=ORB_WTA_K)


def hamming(a, b):
    """按位异或后统计不同位数（描述子是 uint8，每位 8 bit）。"""
    return int(np.count_nonzero(np.bitwise_xor(a, b)))
