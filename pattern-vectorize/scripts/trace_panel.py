#!/usr/bin/env python3
"""面板 urn 纹饰 → 连贯单线中心线 SVG（2026-12-10 用户确认满意版）

源图是整幅面板(891x1120)，与 trace_simple.py 处理的横向纹路带构图不同。
关键参数与坑（详见 SKILL.md「分支B：整幅面板构图」）：
1. 阈值 150 + 裁掉外框区(y<60/y>1060/x<55)：205 会把外框淡灰阴影提成大弧线；
2. 图论分割 + 分叉配对：节点处把方向最相反的两链接成一条，解决线条断裂；
3. 微桥接 GAP=6：只补 <=6px 的细颈断口，排除外框/中轴端点防乱连；
4. 先裁左半再追踪 + 镜像 translate(2*MID)，杜绝中轴竖线与外围伪弧线；
5. Catmull-Rom 控制点限幅，防长边过冲。

用前改开头常量：SRC(源图)、OUT(输出)、MID(中轴)、W/H、CROP_* / x<55 裁边区。
"""
import re
import itertools
import numpy as np
from PIL import Image
from skimage.morphology import skeletonize, remove_small_objects
from scipy.ndimage import label

SRC = '/Users/wengacc/Downloads/Gemini_Generated_Image_r5ktrqr5ktrqr5kt.jpeg'
OUT = '/Users/wengacc/WorkBuddy/spaces/2026_11_30_08-51-09/urn_面板纹饰_中心线.svg'
W, H = 891, 1120
MID = 445
EPS = 1.8
THRESH = 205     # 高阈值保证每条线连通（已裁外框，不会有阴影伪弧线）
MIN_SIZE = 8
GAP = 0          # 不桥接：高阈值下分量已连通，桥接反而引入伪拓扑
MIN_CHAIN = 8    # 最短保留链

gray = np.array(Image.open(SRC).convert('L'))
left_gray = gray[:, :MID+1]
# 只处理内部纹饰区，排除外框(y≈40/1079)及其外围淡灰阴影(y<60/y>1060)
CROP_TOP, CROP_BOTTOM = 60, 1060
left_gray[:CROP_TOP, :] = 255
left_gray[CROP_BOTTOM:, :] = 255
left_gray[:, :55] = 255          # 排除左外框(x≈40)
dark = remove_small_objects(left_gray < THRESH, min_size=MIN_SIZE)
skel = skeletonize(dark)
pts = set(map(tuple, np.argwhere(skel)))

def nbrs8(p):
    y, x = p
    return [(y+dy, x+dx) for dy in (-1,0,1) for dx in (-1,0,1)
            if (dy or dx) and (y+dy, x+dx) in pts]

lab, nc = label(skel, structure=np.ones((3,3)))
ends = [p for p in pts if len(nbrs8(p)) == 1]
print(f'before bridge: comps={nc} endpoints={len(ends)} px={len(pts)}')

def bresenham(p0, p1):
    y0,x0 = p0; y1,x1 = p1
    dx = abs(x1-x0); dy = -abs(y1-y0)
    sx = 1 if x0<x1 else -1; sy = 1 if y0<y1 else -1
    err = dx+dy; out = []
    while True:
        out.append((y0,x0))
        if x0==x1 and y0==y1: break
        e2 = 2*err
        if e2>=dy: err+=dy; x0+=sx
        if e2<=dx: err+=dx; y0+=sy
    return out

def on_frame(p):
    """外框上的点（上下边 y≈40/1079，左边 x≈40，中轴切边 x≈445）"""
    y, x = p
    return (y <= 52 or y >= 1066 or x <= 52 or x >= MID-2)

bridged = 0
for a, b in itertools.combinations(list(ends), 2):
    if a not in pts or b not in pts: continue
    if on_frame(a) or on_frame(b): continue     # 外框/中轴的端点不桥接
    if np.hypot(a[0]-b[0], a[1]-b[1]) > GAP: continue
    if lab[a] == lab[b]: continue               # 同一笔画两端不接
    for p in bresenham(a, b)[1:-1]:
        pts.add(p)
    bridged += 1
print(f'bridged {bridged} gaps -> px={len(pts)}')

def nbrs(p):
    y, x = p
    return [(y+dy, x+dx) for dy in (-1,0,1) for dx in (-1,0,1)
            if (dy or dx) and (y+dy, x+dx) in pts]

# ---------- 按连通分量连续追踪：主干一次走完，保证连贯 ----------
# 高阈值205下骨架约39个分量，其中多数是简单双端笔画。
comp_img = np.zeros_like(skel, dtype=int)
for (y,x) in pts: comp_img[y,x]=1
comp_lab, nc = label(comp_img, np.ones((3,3)))

def walk_in_comp(start, allowed):
    """在 allowed 集合内从 start 走一条连续链；分叉处选与来向最直的方向。"""
    path=[start]; prev=None; cur=start; seen={start}
    for _ in range(len(allowed)+5):
        cand=[q for q in nbrs(cur) if q in allowed and q not in seen]
        if not cand: break
        if prev is None:
            nxt=cand[0]
        elif len(cand)>1:
            dy,dx=cur[0]-prev[0],cur[1]-prev[1]
            def score(q):
                vy,vx=q[0]-cur[0],q[1]-cur[1]
                return -(dy*vy+dx*vx)/(np.hypot(dy,dx)*np.hypot(vy,vx)+1e-9)
            nxt=min(cand,key=score)
        else:
            nxt=cand[0]
        path.append(nxt); seen.add(nxt); prev,cur=cur,nxt
    return path

merged=[]
for cid in range(1,nc+1):
    cpts={(y,x) for (y,x) in pts if comp_lab[y,x]==cid}
    if len(cpts)<MIN_CHAIN: continue
    cdeg={p:len([q for q in nbrs(p) if q in cpts]) for p in cpts}
    ends=sorted([p for p in cpts if cdeg[p]==1], key=lambda p:(p[0],p[1]))
    if not ends: ends=[min(cpts)]
    # 从每个端点各走一条（主干），剩余像素再走
    remain=set(cpts)
    for s in ends:
        if s not in remain: continue
        ch=walk_in_comp(s, remain)
        remain-=set(ch)
        if len(ch)>=MIN_CHAIN: merged.append(ch)
    while remain:
        s=min(remain)
        ch=walk_in_comp(s, remain)
        remain-=set(ch)
        if len(ch)>=MIN_CHAIN: merged.append(ch)
print(f'component strokes={len(merged)}')

# ---------- RDP 抽稀 + Catmull-Rom 贝塞尔（控制点限幅） ----------
def dist_seg(p, a, b):
    px,py = p; ax,ay = a; bx,by = b
    dx,dy = bx-ax, by-ay
    if dx==dy==0: return np.hypot(px-ax, py-ay)
    t = max(0, min(1, ((px-ax)*dx+(py-ay)*dy)/(dx*dx+dy*dy)))
    return np.hypot(px-(ax+t*dx), py-(ay+t*dy))

def rdp(ps, eps):
    if len(ps) <= 2: return ps
    a, b = ps[0], ps[-1]
    ds = [dist_seg(ps[i], a, b) for i in range(1, len(ps)-1)]
    imax = int(np.argmax(ds)) + 1
    if ds[imax-1] > eps:
        return rdp(ps[:imax+1], eps)[:-1] + rdp(ps[imax:], eps)
    return [a, b]

def simplify(path):
    ps = [(float(x), float(y)) for y, x in path]
    closed = len(ps) > 4 and np.hypot(ps[0][0]-ps[-1][0], ps[0][1]-ps[-1][1]) < 3
    if closed:
        imax = int(np.argmax([np.hypot(p[0]-ps[0][0], p[1]-ps[0][1]) for p in ps]))
        ps = ps[imax:] + ps[:imax+1]
    out = rdp(ps, EPS)
    if closed and len(out) > 2 and out[0] == out[-1]: out = out[:-1]
    return out, closed

def fmt(p): return f'{p[0]:.2f},{p[1]:.2f}'

def to_bezier(ps, closed=False):
    n = len(ps)
    if n < 3:
        d = f'M {fmt(ps[0])}'
        for p in ps[1:]: d += f' L {fmt(p)}'
        return d
    seq = [ps[-1]] + ps + [ps[0], ps[1]] if closed else [ps[0]] + ps + [ps[-1]]
    d = f'M {fmt(ps[0])}'
    for i in range(n if closed else n-1):
        p0,p1,p2,p3 = seq[i], seq[i+1], seq[i+2], seq[i+3]
        c1x = p1[0]+(p2[0]-p0[0])/6; c1y = p1[1]+(p2[1]-p0[1])/6
        c2x = p2[0]-(p3[0]-p1[0])/6; c2y = p2[1]-(p3[1]-p1[1])/6
        x0,x1 = sorted([p1[0],p2[0]]); y0,y1 = sorted([p1[1],p2[1]])
        pad = max(3.0, 0.5*(x1-x0+y1-y0))
        c1 = (min(max(c1x,x0-pad),x1+pad), min(max(c1y,y0-pad),y1+pad))
        c2 = (min(max(c2x,x0-pad),x1+pad), min(max(c2y,y0-pad),y1+pad))
        d += f' C {fmt(c1)} {fmt(c2)} {fmt(p2)}'
    if closed: d += ' Z'
    return d

left = []
for p in merged:
    ps, cl = simplify(p)
    if len(ps) < 2: continue
    left.append(to_bezier(ps, cl))
anchors = sum(len(re.findall(r' C ', d)) for d in left)
print(f'left paths={len(left)} anchors={anchors}')

out = f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
  <g fill="none" stroke="#000000" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
    <g id="left">
'''
for d in left: out += f'      <path d="{d}"/>\n'
out += f'''    </g>
    <g id="right" transform="translate({2*MID},0) scale(-1,1)">
'''
for d in left: out += f'      <path d="{d}"/>\n'
out += '''    </g>
  </g>
</svg>
'''
open(OUT, 'w', encoding='utf-8').write(out)
print('saved:', OUT, len(out), 'bytes')
