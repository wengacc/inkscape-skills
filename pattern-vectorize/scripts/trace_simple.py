#!/usr/bin/env python3
"""纹路矢量化（低锚点版）：骨架追踪 → RDP 抽稀（端点+弯折处）→ Catmull-Rom 平滑贝塞尔 → 镜像对称。"""
import numpy as np, re
from PIL import Image
from skimage.morphology import skeletonize, remove_small_objects
from scipy.ndimage import convolve

SRC='/tmp/embedded_image.jpg'
Y0,Y1=205,555
MID=702.0
OUT='/Users/wengacc/WorkBuddy/spaces/2026_11_30_08-51-09/urn_纹路曲线_简.svg'
EPS=1.8                      # RDP 抽稀容差(px)：越大锚点越少

# ---------- 1. 骨架化 + 连续笔画追踪 ----------
a=np.array(Image.open(SRC).convert('L'))
band=a[Y0:Y1,:]
bw=remove_small_objects(band<205,min_size=8)
skel=skeletonize(bw)
all_pix=set(map(tuple,np.argwhere(skel)))
pix=set(all_pix)
neigh=[(-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)]

def nbrs(p):
    y,x=p; return [(y+dy,x+dx) for dy,dx in neigh if (y+dy,x+dx) in pix]

def walk(start):
    path=[start]; prev=None; cur=start
    for _ in range(len(all_pix)+5):
        cand=[q for q in nbrs(cur) if q not in path]
        if not cand: break
        if prev is None or len(cand)==1: nxt=cand[0]
        else:
            dy,dx=cur[0]-prev[0],cur[1]-prev[1]
            def score(q):
                vy,vx=q[0]-cur[0],q[1]-cur[1]
                return -(dy*vy+dx*vx)/(np.hypot(dy,dx)*np.hypot(vy,vx)+1e-9)
            nxt=sorted(cand,key=score)[0]
        path.append(nxt); prev,cur=cur,nxt
    return path

deg={p:len(nbrs(p)) for p in pix}
starts=sorted([p for p in pix if deg[p]==1],key=lambda p:p[0])
paths=[]
for s in starts:
    if s not in pix: continue
    p=walk(s); pix-=set(p)
    if len(p)>=8: paths.append(p)
while pix:
    s=min(pix,key=lambda p:p[0]); p=walk(s); pix-=set(p)
    if len(p)>=8: paths.append(p)

# ---------- 2. RDP 抽稀 ----------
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
    # 闭合笔画：从离起点最远的点断开，避免 RDP 把环压成直线
    closed=np.hypot(pts[0][0]-pts[-1][0],pts[0][1]-pts[-1][1])<3
    if closed:
        imax=int(np.argmax([np.hypot(p[0]-pts[0][0],p[1]-pts[0][1]) for p in pts]))
        pts=pts[imax:]+pts[:imax+1]
    out=rdp(pts,eps)
    # 闭合时首尾重复，去掉末尾
    if closed and len(out)>2 and out[0]==out[-1]: out=out[:-1]
    return out

# ---------- 3. Catmull-Rom → 三次贝塞尔 ----------
def fmt(p): return f'{p[0]:.2f},{p[1]:.2f}'

def to_bezier(pts,closed=False):
    n=len(pts)
    if n<3:
        d=f'M {fmt(pts[0])}'
        for p in pts[1:]: d+=f' L {fmt(p)}'
        return d
    seq=pts+[pts[0],pts[1]] if closed else [pts[0]]+pts+[pts[-1]]
    d=f'M {fmt(pts[0])}'
    segs=n if closed else n-1
    for i in range(segs):
        p0,p1,p2,p3=seq[i],seq[i+1],seq[i+2],seq[i+3]
        c1=(p1[0]+(p2[0]-p0[0])/6,p1[1]+(p2[1]-p0[1])/6)
        c2=(p2[0]-(p3[0]-p1[0])/6,p2[1]-(p3[1]-p1[1])/6)
        d+=f' C {fmt(c1)} {fmt(c2)} {fmt(p2)}'
    if closed: d+=' Z'
    return d

simple=[]
for path in paths:
    pts=simplify(path)
    if len(pts)<2: continue
    closed=(len(pts)>3 and np.hypot(pts[0][0]-pts[-1][0],pts[0][1]-pts[-1][1])<3)
    simple.append(to_bezier(pts,closed))

# 钳制 x<=MID（去中轴重叠）
def clamp(d):
    return re.sub(r'(-?\d+\.?\d*),(-?\d+\.?\d*)',
        lambda m:f'{min(float(m.group(1)),MID):.2f},{float(m.group(2)):.2f}',d)
simple=[clamp(d) for d in simple]
nodes=sum(len(re.findall(r' C ',d)) for d in simple)
print(f'strokes={len(paths)} paths={len(simple)} anchors={nodes} (avg {nodes/len(simple):.1f}/path)')

out=f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="1404" height="768" viewBox="0 0 1404 768">
  <g transform="translate(0,{Y0})" fill="none" stroke="#000000" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
    <g id="left">
'''
for d in simple: out+=f'      <path d="{d}"/>\n'
out+='''    </g>
    <g id="right" transform="translate(1404,0) scale(-1,1)">
'''
for d in simple: out+=f'      <path d="{d}"/>\n'
out+='''    </g>
  </g>
</svg>
'''
open(OUT,'w',encoding='utf-8').write(out)
print('saved:',OUT,len(out),'bytes')
