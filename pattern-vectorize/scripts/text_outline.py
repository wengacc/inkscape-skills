#!/usr/bin/env python3
"""把位图文字描成矢量轮廓线(stroke)：二值 -> find_contours -> RDP抽稀 -> 闭合Catmull-Rom贝塞尔。
用法：python3 text_outline.py [输入png] [输出svg]
"""
import sys, re
import numpy as np
from PIL import Image
from skimage import measure

SRC = sys.argv[1] if len(sys.argv) > 1 else '/Users/wengacc/Downloads/drawing.png'
OUT = sys.argv[2] if len(sys.argv) > 2 else '/Users/wengacc/Downloads/drawing_文字轮廓.svg'
THRESH = 128       # 二值阈值
EPS = 1.6          # RDP 抽稀容差(px)：越大节点越少
SW = 1.5           # 描边宽度

def rdp_open(pts, eps):
    """Douglas-Peucker 抽稀开放折线，pts: (N,2) float"""
    if len(pts) < 3:
        return pts
    a, b = pts[0], pts[-1]
    ab = b - a
    L = np.hypot(ab[0], ab[1])
    if L < 1e-9:
        d = np.hypot(*(pts - a).T)
    else:
        d = np.abs(ab[0]*(a[1]-pts[:,1]) - (a[0]-pts[:,0])*ab[1]) / L
    i = int(np.argmax(d))
    if d[i] > eps:
        left = rdp_open(pts[:i+1], eps)
        right = rdp_open(pts[i:], eps)
        return np.vstack([left[:-1], right])
    return np.vstack([a, b])

def rdp_closed(pts, eps):
    """闭合轮廓：从距质心最远点断开 -> RDP -> 闭合"""
    c = pts.mean(axis=0)
    i0 = int(np.argmax(np.hypot(*(pts-c).T)))
    seq = np.vstack([pts[i0:], pts[:i0]])
    seq = np.vstack([seq, seq[0]])
    out = rdp_open(seq, eps)
    if np.hypot(*(out[0]-out[-1]).T) < 1e-6:
        out = out[:-1]
    return out

def fmt(p):
    return f'{p[0]:.2f},{p[1]:.2f}'

def closed_bezier(pts):
    """闭合 Catmull-Rom -> 三次贝塞尔，返回 d 字符串"""
    n = len(pts)
    if n < 3:
        return 'M ' + ' L '.join(fmt(p) for p in pts) + ' Z'
    d = f'M {fmt(pts[0])}'
    for i in range(n):
        p0 = pts[(i-1) % n]
        p1 = pts[i]
        p2 = pts[(i+1) % n]
        p3 = pts[(i+2) % n]
        c1 = p1 + (p2 - p0) / 6.0
        c2 = p2 - (p3 - p1) / 6.0
        d += f' C {fmt(c1)} {fmt(c2)} {fmt(p2)}'
    return d + ' Z'

def main():
    im = Image.open(SRC).convert('L')
    a = np.array(im)
    H, W = a.shape
    bw = a < THRESH
    raw = measure.find_contours(bw, 0.5)   # 每条为 (row,col) 闭合轮廓
    ds, total_nodes = [], 0
    for c in raw:
        pts = np.column_stack([c[:, 1], c[:, 0]])   # -> (x, y)
        pts = rdp_closed(pts, EPS)
        if len(pts) < 3:
            continue
        total_nodes += len(pts)
        ds.append(closed_bezier(pts))
    out = (f'<?xml version="1.0" encoding="UTF-8"?>\n'
           f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">\n'
           f'  <g fill="none" stroke="#000000" stroke-width="{SW}" '
           f'stroke-linecap="round" stroke-linejoin="round">\n')
    for d in ds:
        out += f'    <path d="{d}"/>\n'
    out += '  </g>\n</svg>\n'
    open(OUT, 'w', encoding='utf-8').write(out)
    print(f'contours={len(raw)} paths={len(ds)} nodes={total_nodes} size={W}x{H}')
    print('saved:', OUT)

if __name__ == '__main__':
    main()
