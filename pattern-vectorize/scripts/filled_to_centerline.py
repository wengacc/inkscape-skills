#!/usr/bin/env python3
"""把填充粗线（内外双轮廓）转成单条中心线描边，用于 3D 凹印刀路。
骨架化 → 连续笔画追踪（端点/分叉图）→ RDP 抽稀 → Catmull-Rom 三次贝塞尔。
"""
import re
import numpy as np
from PIL import Image
from skimage.morphology import skeletonize, remove_small_objects
from scipy.ndimage import convolve

SRC = '/tmp/panel_full.png'
OUT = '/Users/wengacc/Desktop/Untitled_中心线.svg'
THRESH = 128          # 二值化阈值（纯黑线）
MIN_PX = 12           # 去掉小于此像素的碎屑
EPS = 2.0             # RDP 抽稀容差(px)：越大锚点越少
STROKE = 1.0          # 输出描边宽度(px)
VIEW_W, VIEW_H = 1782, 2240

# ---------- 1. 骨架化 ----------
a = np.array(Image.open(SRC).convert('L'))
bw = remove_small_objects(a < THRESH, min_size=MIN_PX)
skel = skeletonize(bw)
H, W = skel.shape
print(f'skeleton: {skel.sum()} px / image {W}x{H}')

# ---------- 2. 追踪：按端点优先，分叉处选最直行方向 ----------
pix = set(map(tuple, np.argwhere(skel)))
neigh = [(-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)]

def nbrs(p, avail):
    y,x=p
    return [(y+dy,x+dx) for dy,dx in neigh if (y+dy,x+dx) in avail]

def walk(start, avail):
    path=[start]; prev=None; cur=start
    for _ in range(len(avail)+5):
        cand=[q for q in nbrs(cur,avail) if q not in path]
        if not cand: break
        if prev is None or len(cand)==1:
            nxt=cand[0]
        else:
            dy,dx=cur[0]-prev[0],cur[1]-prev[1]
            def score(q):
                vy,vx=q[0]-cur[0],q[1]-cur[1]
                return -(dy*vy+dx*vx)/(np.hypot(dy,dx)*np.hypot(vy,vx)+1e-9)
            nxt=sorted(cand,key=score)[0]
        path.append(nxt); prev,cur=cur,nxt
    return path

deg={p:len(nbrs(p,pix)) for p in pix}
starts=sorted([p for p in pix if deg[p]==1], key=lambda p:(p[0],p[1]))
paths=[]
for s in starts:
    if s not in pix: continue
    p=walk(s,pix); pix-=set(p)
    if len(p)>=10: paths.append(p)
# 剩余闭合环
while pix:
    s=min(pix,key=lambda p:(p[0],p[1]))
    p=walk(s,pix); pix-=set(p)
    if len(p)>=10: paths.append(p)
print(f'traced strokes: {len(paths)}')

# ---------- 3. RDP 抽稀 ----------
def dist_seg(p,a,b):
    px,py=p; ax,ay=a; bx,by=b
    dx,dy=bx-ax,by-ay
    if dx==dy==0: return np.hypot(px-ax,py-ay)
    t=max(0,min(1,((px-ax)*dx+(py-ay)*dy)/(dx*dx+dy*dy)))
    return np.hypot(px-(ax+t*dx),py-(ay+t*dy))

def rdp(pts,eps):
    if len(pts)<=2: return pts
    a,b=pts[0],pts[-1]
    ds=[dist_seg(pts[i],a,b) for i in range(1,len(pts)-1)]
    imax=int(np.argmax(ds))+1
    if ds[imax-1]>eps:
        return rdp(pts[:imax+1],eps)[:-1]+rdp(pts[imax:],eps)
    return [a,b]

def simplify(path,eps=EPS):
    pts=[(float(x),float(y)) for y,x in path]
    closed=np.hypot(pts[0][0]-pts[-1][0],pts[0][1]-pts[-1][1])<3
    if closed:
        imax=int(np.argmax([np.hypot(p[0]-pts[0][0],p[1]-pts[0][1]) for p in pts]))
        pts=pts[imax:]+pts[:imax+1]
    out=rdp(pts,eps)
    if closed and len(out)>2 and out[0]==out[-1]: out=out[:-1]
    return out,closed

# ---------- 4. Catmull-Rom 贝塞尔 ----------
def fmt(p): return f'{p[0]:.2f},{p[1]:.2f}'

def is_polygon(pts):
    """4 点闭合且四边都较长 → 矩形/四边形，用直线段（避免 Catmull-Rom 把直角平滑成鼓形）。"""
    if len(pts)!=4: return False
    edges=[np.hypot(pts[(i+1)%4][0]-pts[i][0], pts[(i+1)%4][1]-pts[i][1]) for i in range(4)]
    return min(edges)>60

def to_bezier(pts,closed=False):
    n=len(pts)
    if n<3 or (closed and is_polygon(pts)):
        d=f'M {fmt(pts[0])}'
        for p in pts[1:]: d+=f' L {fmt(p)}'
        if closed: d+=' Z'
        return d
    seq=[pts[-1]]+pts+[pts[0],pts[1]] if closed else [pts[0]]+pts+[pts[-1]]
    d=f'M {fmt(pts[0])}'
    segs=n if closed else n-1
    for i in range(segs):
        p0,p1,p2,p3=seq[i],seq[i+1],seq[i+2],seq[i+3]
        c1=(p1[0]+(p2[0]-p0[0])/6,p1[1]+(p2[1]-p0[1])/6)
        c2=(p2[0]-(p3[0]-p1[0])/6,p2[1]-(p3[1]-p1[1])/6)
        d+=f' C {fmt(c1)} {fmt(c2)} {fmt(p2)}'
    if closed: d+=' Z'
    return d

ds=[]
for path in paths:
    pts,closed=simplify(path)
    if len(pts)<2: continue
    # 闭合环至少 4 点才能生成 Catmull-Rom 闭合曲线，否则按开放处理
    if closed and len(pts)<4: closed=False
    ds.append(to_bezier(pts,closed))
nodes=sum(len(re.findall(r' C ',d)) for d in ds)
print(f'output paths={len(ds)} anchors={nodes} (avg {nodes/max(len(ds),1):.1f}/path)')

out=f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{VIEW_W}" height="{VIEW_H}" viewBox="0 0 {VIEW_W} {VIEW_H}">
  <g fill="none" stroke="#000000" stroke-width="{STROKE}" stroke-linecap="round" stroke-linejoin="round">
'''
for d in ds: out+=f'    <path d="{d}"/>\n'
out+='  </g>\n</svg>\n'
open(OUT,'w',encoding='utf-8').write(out)
print('saved:',OUT,len(out),'bytes')
