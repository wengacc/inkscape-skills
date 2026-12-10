#!/usr/bin/env python3
"""以中轴 x=702 裁掉 SVG 右半边：删除纯右路径，跨越路径用 De Casteljau 精确分割，保留贝塞尔曲线。"""
import re

SRC = '/Users/wengacc/WorkBuddy/spaces/2026_11_30_08-51-09/urn_纹路曲线.svg'
OUT = '/Users/wengacc/WorkBuddy/spaces/2026_11_30_08-51-09/urn_纹路曲线_左半.svg'
MID = 702.0

def bez(p0,p1,p2,p3,t):
    u=1-t
    return (u**3*p0[0]+3*u*u*t*p1[0]+3*u*t*t*p2[0]+t**3*p3[0],
            u**3*p0[1]+3*u*u*t*p1[1]+3*u*t*t*p2[1]+t**3*p3[1])

def split(p0,p1,p2,p3,t):
    def lerp(a,b): return (a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t)
    q0,q1,q2=lerp(p0,p1),lerp(p1,p2),lerp(p2,p3)
    r0,r1=lerp(q0,q1),lerp(q1,q2)
    s=lerp(r0,r1)
    return (p0,q0,r0,s)          # 左半段

def find_t(p0,p1,p2,p3):
    xs=[bez(p0,p1,p2,p3,i/200)[0] for i in range(201)]
    for i in range(200):
        x0,x1=xs[i],xs[i+1]
        if (x0-MID)*(x1-MID)<=0 and x0!=x1:
            lo,hi=i/200,(i+1)/200
            for _ in range(40):
                m=(lo+hi)/2
                xm=bez(p0,p1,p2,p3,m)[0]
                if (x0-MID)*(xm-MID)<=0: hi=m
                else: lo=m; x0=xm
            return (lo+hi)/2
    return None

def fmt(p): return f'{p[0]:.2f},{p[1]:.2f}'

def clip_path(d):
    toks=d.replace(',',' ').split()
    segs=[]   # 保留的贝塞尔段
    cur=None
    i=0
    while i<len(toks):
        cmd=toks[i]
        if cmd=='M':
            cur=(float(toks[i+1]),float(toks[i+2])); i+=3
        elif cmd=='C':
            p1=(float(toks[i+1]),float(toks[i+2]))
            p2=(float(toks[i+3]),float(toks[i+4]))
            p3=(float(toks[i+5]),float(toks[i+6]))
            p0=cur
            mx=max(p0[0],p1[0],p2[0],p3[0]); mn=min(p0[0],p1[0],p2[0],p3[0])
            if mx<=MID+0.01:
                segs.append((p0,p1,p2,p3))       # 整段在左
            elif mn>=MID:
                pass                              # 整段在右，丢弃
            else:
                t=find_t(p0,p1,p2,p3)
                if t is not None:
                    segs.append(split(p0,p1,p2,p3,t))
            cur=p3; i+=7
        else:
            i+=1
    if not segs: return None
    out=f'M {fmt(segs[0][0])}'
    for seg in segs:
        out+=f' C {fmt(seg[1])} {fmt(seg[2])} {fmt(seg[3])}'
    return out

s=open(SRC,encoding='utf-8').read()
ds=re.findall(r'<path d="([^"]+)"',s)
kept=[d for d in (clip_path(x) for x in ds) if d]
print(f'kept {len(kept)} / {len(ds)} paths')

svg=f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{int(MID)}" height="768" viewBox="0 0 {int(MID)} 768">
  <g transform="translate(0,205)" fill="none" stroke="#000000" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
'''
for d in kept: svg+=f'    <path d="{d}"/>\n'
svg+='  </g>\n</svg>\n'
open(OUT,'w',encoding='utf-8').write(svg)
print('saved:',OUT,len(svg),'bytes')
