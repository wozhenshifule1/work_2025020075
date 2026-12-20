#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""任务3：A-C 复测 + 与 A-B 对照 + 两组 CSV + 读回核对。

用法： python3 code/task3_compare.py <工作目录>
"""
import sys
import csv
import json
import cv2
import numpy as np
from pathlib import Path

from week4_common import hamming
from task2_match_ab import nearest_indices, draw_matches

COLS = ['image_a', 'image_b', 'idx_a', 'idx_b', 'u_a', 'v_a', 'u_b', 'v_b', 'hamming']


def run_pair(tag_b, pts_a, des_a, pts_b, des_b, img_a, img_b, work, out_png):
    fwd, fd = nearest_indices(des_a, des_b)
    rev, _ = nearest_indices(des_b, des_a)
    kept = []
    for i, j in enumerate(fwd):
        if int(rev[j]) == i:
            kept.append((i, int(j), int(fd[i])))
    draw_matches(img_a, img_b, pts_a, pts_b, [(i, j) for i, j, _ in kept],
                 work / 'images' / out_png, 'A-%s after mutual filter' % tag_b)

    disp = [float(np.hypot(pts_a[i][0] - pts_b[j][0],
                           pts_a[i][1] - pts_b[j][1])) for i, j, _ in kept]
    rows = []
    for i, j, d in kept:
        rows.append({'image_a': 'frame_A.png', 'image_b': 'frame_%s.png' % tag_b,
                     'idx_a': i, 'idx_b': j,
                     'u_a': round(float(pts_a[i][0]), 3),
                     'v_a': round(float(pts_a[i][1]), 3),
                     'u_b': round(float(pts_b[j][0]), 3),
                     'v_b': round(float(pts_b[j][1]), 3),
                     'hamming': d})
    return {'candidates': len(fwd), 'kept': len(kept),
            'keep_rate': len(kept) / len(fwd),
            'displacement_median': float(np.median(disp)) if disp else 0.0,
            'rows': rows}


def write_csv(path, rows):
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)


def main():
    work = Path(sys.argv[1] if len(sys.argv) > 1 else '.')
    imgdir, resdir = work / 'images', work / 'results'
    z = np.load(resdir / 'orb_features.npz')
    pts_a, des_a = z['pts_A'], z['des_A']
    pts_b, des_b = z['pts_B'], z['des_B']
    pts_c, des_c = z['pts_C'], z['des_C']
    img_a = cv2.imread(str(imgdir / 'frame_A.png'))
    img_b = cv2.imread(str(imgdir / 'frame_B.png'))
    img_c = cv2.imread(str(imgdir / 'frame_C.png'))

    ab = run_pair('B', pts_a, des_a, pts_b, des_b, img_a, img_b, work, 'match_ab_after.png')
    ac = run_pair('C', pts_a, des_a, pts_c, des_c, img_a, img_c, work, 'match_ac_after.png')

    write_csv(resdir / 'match_pairs_ab.csv', ab['rows'])
    write_csv(resdir / 'match_pairs.csv', ac['rows'])

    table = []
    for name, r, interval in [('A-B', ab, 12), ('A-C', ac, 37)]:
        table.append({'pair': name, 'frame_interval': interval,
                      'candidates': r['candidates'], 'kept': r['kept'],
                      'keep_rate': round(r['keep_rate'], 4),
                      'displacement_median': round(r['displacement_median'], 3)})
        print('%s: 候选=%d 保留=%d 保留率=%.4f 位移中位数=%.2fpx'
              % (name, r['candidates'], r['kept'], r['keep_rate'], r['displacement_median']))
    (resdir / 'compare_table.csv').write_text(
        'pair,frame_interval,candidates,kept,keep_rate,displacement_median\n'
        + ''.join(','.join(str(v) for v in row.values()) + '\n' for row in table),
        encoding='utf-8')

    # 两表各读回一行，按编号核对原像素与汉明距离
    for name, path, pts_b in [('A-B', 'match_pairs_ab.csv', pts_b),
                              ('A-C', 'match_pairs.csv', pts_c)]:
        with open(resdir / path, encoding='utf-8') as f:
            row = next(csv.DictReader(f))
        i, j = int(row['idx_a']), int(row['idx_b'])
        des_b_row = z['des_B' if name == 'A-B' else 'des_C']
        d = hamming(des_a[i], des_b_row[j])
        ok = (abs(float(row['u_a']) - pts_a[i][0]) < 0.01
              and int(row['hamming']) == d)
        print('%s 读回核对: idx=(%d,%d) hamming=%d 独立=%d %s'
              % (name, i, j, int(row['hamming']), d, 'OK' if ok else 'MISMATCH'))

    print('已保存 images/match_ac_after.png、results/compare_table.csv、'
          'match_pairs_ab.csv、match_pairs.csv')


if __name__ == '__main__':
    main()
