#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""任务2：A-B 汉明距离 + 最近邻 + 双向一致性筛选 + 筛选前后连线图。

用法： python3 code/task2_match_ab.py <工作目录>
"""
import sys
import json
import cv2
import numpy as np
from pathlib import Path

from week4_common import hamming


def nearest_indices(des_query, des_train):
    """对 query 中每个描述子，找 train 中汉明距离最小者；并列取较小编号。"""
    best, bestd = [], []
    for q in des_query:
        d = np.bitwise_xor(q, des_train)
        dist = np.count_nonzero(d, axis=1)
        j = int(np.argmin(dist))          # argmin 并列取较小编号
        best.append(j)
        bestd.append(int(dist[j]))
    return np.array(best), np.array(bestd)


def draw_matches(a, b, pts_a, pts_b, pairs, path, title=''):
    """把 A、B 两图左右拼接，按给定点对画连线。"""
    h = max(a.shape[0], b.shape[0])
    w = a.shape[1] + b.shape[1]
    canvas = np.zeros((h, w, 3), dtype=np.uint8)
    canvas[:a.shape[0], :a.shape[1]] = a
    canvas[:b.shape[0], a.shape[1]:] = b
    for ia, ib in pairs:
        pa = (int(pts_a[ia][0]), int(pts_a[ia][1]))
        pb = (int(pts_b[ib][0]) + a.shape[1], int(pts_b[ib][1]))
        cv2.line(canvas, pa, pb, (0, 0, 255), 1, cv2.LINE_AA)
        cv2.circle(canvas, pa, 2, (0, 255, 0), -1)
    if title:
        cv2.putText(canvas, title, (10, 24), cv2.FONT_HERSHEY_SIMPLEX,
                    0.7, (255, 255, 255), 2, cv2.LINE_AA)
    cv2.imwrite(str(path), canvas)


def main():
    work = Path(sys.argv[1] if len(sys.argv) > 1 else '.')
    imgdir, resdir = work / 'images', work / 'results'
    z = np.load(resdir / 'orb_features.npz')
    pts_a, des_a = z['pts_A'], z['des_A']
    pts_b, des_b = z['pts_B'], z['des_B']
    img_a = cv2.imread(str(imgdir / 'frame_A.png'))
    img_b = cv2.imread(str(imgdir / 'frame_B.png'))

    # 正向：A 每个点 -> B 最近邻
    fwd, fd = nearest_indices(des_a, des_b)
    # 反向：B 每个点 -> A 最近邻
    rev, rd = nearest_indices(des_b, des_a)

    cands = []
    for i, j in enumerate(fwd):
        mutual = int(rev[j]) == i
        cands.append({'i': i, 'j': int(j), 'd': int(fd[i]), 'mutual': mutual})
    kept = [c for c in cands if c['mutual']]
    rejected = [c for c in cands if not c['mutual']]
    print('候选数=%d  保留数=%d  剔除数=%d  保留率=%.4f'
          % (len(cands), len(kept), len(rejected), len(kept) / len(cands)))

    # 各选一条保留与剔除，列出往返编号并独立核对距离
    def show(name, c):
        i, j = c['i'], c['j']
        d_indep = hamming(des_a[i], des_b[j])
        print('%s: A[%d] -> B[%d] -> A[%d]  距离=%d 独立核对=%d %s'
              % (name, i, j, rev[j], c['d'], d_indep,
                 'OK' if d_indep == c['d'] else 'MISMATCH'))
        return {'idx_a': i, 'idx_b': j, 'idx_back': int(rev[j]),
                'hamming': c['d'], 'hamming_independent': d_indep,
                'u_a': float(pts_a[i][0]), 'v_a': float(pts_a[i][1]),
                'u_b': float(pts_b[j][0]), 'v_b': float(pts_b[j][1])}

    sample_kept = show('保留样例', kept[0])
    sample_rej = show('剔除样例', rejected[0])

    # 筛选前后连线图（同一批候选）
    draw_matches(img_a, img_b, pts_a, pts_b,
                 [(c['i'], c['j']) for c in cands],
                 imgdir / 'match_ab_before.png', 'A-B before mutual filter')
    draw_matches(img_a, img_b, pts_a, pts_b,
                 [(c['i'], c['j']) for c in kept],
                 imgdir / 'match_ab_after.png', 'A-B after mutual filter')

    stats = {
        'pair': 'A-B', 'frame_interval': 12,
        'candidates': len(cands), 'kept': len(kept), 'rejected': len(rejected),
        'keep_rate': len(kept) / len(cands),
        'sample_kept': sample_kept, 'sample_rejected': sample_rej,
    }
    (resdir / 'match_ab_stats.json').write_text(
        json.dumps(stats, ensure_ascii=False, indent=2), encoding='utf-8')
    print('已保存 images/match_ab_before.png、after.png、results/match_ab_stats.json')


if __name__ == '__main__':
    main()
