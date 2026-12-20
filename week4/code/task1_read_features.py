#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""任务1：读 bag -> 时间戳配对 -> 保存 A/B/C 原图 -> ORB 特征 -> frames.json / NPZ / 关键点图。

用法： python3 code/task1_read_features.py <bag路径> <工作目录>
"""
import os
import sys
import json
import cv2
import numpy as np
from pathlib import Path
from rosbags.highlevel import AnyReader
from rosbags.typesys import Stores, get_typestore

from week4_common import (IMG_TOPIC, INFO_TOPIC, FRAME_IDS,
                          stamp_ns, image_to_cv2, make_orb)


def main():
    bag = Path(sys.argv[1] if len(sys.argv) > 1 else 'project1_camera_loop.bag')
    work = Path(sys.argv[2] if len(sys.argv) > 2 else '.')
    imgdir = work / 'images'
    resdir = work / 'results'
    imgdir.mkdir(parents=True, exist_ok=True)
    resdir.mkdir(parents=True, exist_ok=True)

    typestore = get_typestore(Stores.ROS2_FOXY)
    images, infos = [], []
    n_img = n_info = 0
    with AnyReader([bag], default_typestore=typestore) as r:
        conns = [c for c in r.connections if c.topic in (IMG_TOPIC, INFO_TOPIC)]
        for conn, ts, raw in r.messages(conns):
            msg = r.deserialize(raw, conn.msgtype)
            if conn.topic == IMG_TOPIC:
                n_img += 1
                images.append((stamp_ns(msg.header), msg))
            else:
                n_info += 1
                infos.append((stamp_ns(msg.header), msg))
    print('image0 消息数=%d  camera_info=%d' % (n_img, n_info))

    # 按纳秒时间戳精确配对：用字典查找，只保留两边都有的
    info_map = dict(infos)
    pairs = [(stamp, im) for stamp, im in images if stamp in info_map]
    print('配对成功=%d  （丢弃无对应的图像 %d）' % (len(pairs), n_img - len(pairs)))

    orb = make_orb()
    manifest = {}
    npz = {}
    need = set(FRAME_IDS.values())
    for k, (stamp, im) in enumerate(pairs):
        if k not in need:
            continue
        tag = [name for name, idx in FRAME_IDS.items() if idx == k][0]
        info = info_map[stamp]
        bgr = image_to_cv2(im, want_bgr=True)
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)

        rel_png = 'images/frame_%s.png' % tag
        cv2.imwrite(str(work / rel_png), bgr)

        kps, des = orb.detectAndCompute(gray, None)
        pts = np.array([kp.pt for kp in kps], dtype=np.float32)
        drawn = cv2.drawKeypoints(bgr, kps, None, color=(0, 255, 0),
                                  flags=cv2.DRAW_MATCHES_FLAGS_DRAW_RICH_KEYPOINTS)
        cv2.imwrite(str(imgdir / ('keypoints_%s.png' % tag)), drawn)

        npz['pts_' + tag] = pts
        npz['des_' + tag] = des if des is not None else np.zeros((0, 32), np.uint8)

        manifest[tag] = {
            'frame_index': k,
            'image': rel_png,
            'stamp_ns': stamp,
            'width': im.width,
            'height': im.height,
            'encoding': im.encoding,
            'frame_id': im.header.frame_id,
            'info_frame_id': info.header.frame_id,
            'K': list(info.K),
            'D': list(info.D),
            'distortion_model': info.distortion_model,
            'keypoints': len(kps),
            'software': {'opencv': cv2.__version__, 'numpy': np.__version__},
            'params': {'nfeatures': 1000, 'WTA_K': 2},
        }
        print('%s: frame=%d stamp=%d size=%dx%d keypoints=%d'
              % (tag, k, stamp, im.width, im.height, len(kps)))

    missing = need - {v['frame_index'] for v in manifest.values()}
    if missing:
        raise SystemExit('ERROR: 缺少帧 %s 或对应标定' % sorted(missing))

    (resdir / 'frames.json').write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    np.savez_compressed(resdir / 'orb_features.npz', **npz)
    print('已保存 results/frames.json 与 results/orb_features.npz')

    # 从任一帧指出一个像素及同编号描述子
    tag = 'A'
    print('核对示例 A[0]: 像素=', manifest[tag] and npz['pts_A'][0].tolist(),
          '描述子前8位=', npz['des_A'][0][:8].tolist())


if __name__ == '__main__':
    main()
