---
name: pattern-vectorize
description: "把位图/内嵌图里的深色纹路描成低锚点 SVG 曲线，或把位图文字描成矢量轮廓线，方便在 Inkscape 里手动微调。触发词：纹路矢量化、图案描线、图像转 SVG 曲线、对称纹样、urn 纹路、低锚点曲线、描出纹路、曲线描绘纹路、文字描边、文字轮廓、文字转矢量、字形描边。"
---

# 图案纹路矢量化（低锚点 · 对称曲线）+ 文字描边

把一张图里的深色纹路线条，转成**锚点很少、左右镜像对称、线条连贯**的 SVG；或把位图文字描成**中空轮廓线**。便于在 Inkscape 里手动调整。各分支流程分别经用户确认满意，**不要随意改参数**：

- **分支 A｜横向纹路带**（2026-11-30，「硅砂宠物 urn 生命的缠绕」带文字横幅）→ `scripts/trace_simple.py`
- **分支 B｜整幅面板纹饰**（2026-12-10，Gemini 生成的方形面板，中央留白椭圆 + 四周对称花窗纹 + 外框）→ `scripts/trace_panel.py`
- **分支 C｜位图文字描边**（2026-12-10，`drawing.png` 三行粗体英文）→ `scripts/text_outline.py`
- 附：`scripts/filled_to_centerline.py` — 填充双轮廓粗线转单条中心线（3D 凹印刀路，见分支 D 备注）

先按源图内容选分支，再按对应流程走。

## ⚠️ 维护规则（重要）

**每次用户在这个 skill 产出的 SVG 上继续调整、并且结果更好/成为新的最终效果时，必须先提醒用户："这次调整是否要更新 pattern-vectorize skill？"** 得到确认后，把新的参数（EPS、阈值、线宽、横线位置等）和脚本同步回本 skill 的 `scripts/` 与下方「当前确认参数」章节。不要默默改 skill，也不要改完不提醒。新增能力（如分支 C 文字描边）也按此流程：先问、确认后再写入。

## 当前确认参数

### 分支 A｜横向纹路带（2026-11-30 用户满意版）

| 参数 | 值 | 说明 |
|---|---|---|
| 二值化阈值 | `band < 205` | 灰色纹路（灰度 140-180）也能提干净 |
| 抽稀容差 EPS | `1.8` px | 441 锚点 / 78 路径；再大会失真、再小锚点太多 |
| 曲线生成 | Catmull-Rom → 三次贝塞尔 | 每路径平均 5.7 个锚点 |
| 中轴 | `x = 702`（画布 1404 宽的一半） | 右半用 `translate(1404,0) scale(-1,1)` 镜像 |
| 描边 | `stroke-width=1.6`, round linecap/join | |
| 三条横线 | y=205、y=215（顶部双平行线）、y=546（底线） | 各自独立完整直线，x=42→702 后镜像；清掉钳制到中轴的零长度残片 |
| 最终文件 | `urn_纹路曲线_简.svg` | 左半 59 path，右半镜像 |

### 分支 B｜整幅面板纹饰（2026-12-10 用户满意版 v15）

| 参数 | 值 | 说明 |
|---|---|---|
| 二值化阈值 | `< 205` | **必须高阈值**保证每条线连通；150 会把骨架断成 75 段、线全断开 |
| 裁边 | y<60、y>1060、x<55 置白 | 排除外框(y≈40/1079)及外围阴影；高阈值下若不裁边会有外围伪弧线 |
| 端点桥接 | **关闭**（GAP=0） | 桥接会引入伪拓扑、把走线拐角连出弧线；高阈值下分量已连通，不需要 |
| 追踪 | **按连通分量连续追踪** | 每个分量从其端点出发，分叉处选与来向最直的分支走到底；这是连贯性的关键 |
| 抽稀容差 EPS | `1.8` px | 77 path / 623 锚点（路径数最少、最连贯） |
| 曲线生成 | Catmull-Rom → 贝塞尔，**控制点限幅** | 限幅在相邻段外扩 pad 内，防长边过冲跑出画外 |
| 中轴/镜像 | `MID=445`，`translate(2*MID,0) scale(-1,1)` | 先裁左半 x≤MID 再追踪，不用"钳制右半"（会产生中轴竖线） |
| 描边 | `stroke-width=1.6`, round linecap/join | 单线中心线，用户后续自行加描边 |
| 最终文件 | `urn_面板纹饰_中心线.svg` | 左半 77 path，右半镜像 |

### 分支 C｜位图文字描边（2026-12-10 用户确认版）

| 参数 | 值 | 说明 |
|---|---|---|
| 二值化阈值 | `< 128` | 黑字米白底，二值很干净 |
| 轮廓提取 | `skimage.measure.find_contours(bw, 0.5)` | 每条字母外轮廓 + 内孔各一条闭合轮廓（drawing.png 共 61 条） |
| 抽稀容差 EPS | `1.6` px | 61 path / 845 锚点 |
| 曲线生成 | 闭合 RDP → 闭合 Catmull-Rom 三次贝塞尔 | 从距质心最远点断开做 RDP，再闭合 |
| 描边 | `fill=none`, `stroke=#000`, `stroke-width=1.5`, round | **中空描边**，不是实心填充；要实心改 fill |
| 最终文件 | `~/Downloads/drawing_文字轮廓.svg` | 2400×1600，61 条闭合路径 |

## 完整工作流

### 第 -1 步：判断构图分支

- 图是**横向长条纹路带**（宽>>高，带边界横线、可能有文字）→ 走分支 A（下方第 0/1/2/3 步）
- 图是**整幅方形/竖向面板**（中央留白椭圆、四周对称纹、有外框）→ 走「分支 B 工作流」
- 图是**位图文字**（纯色底的粗体字，要中空描边/字形轮廓）→ 走「分支 C 工作流」。注意：位图里的文字不是文本对象，无法直接加 stroke 效果，只能先矢量化
- 图是**填充双轮廓粗线**（3D 凹印刀路，粗细均匀的实心带）→ 走「分支 D：填充转中心线」，用 `scripts/filled_to_centerline.py`

### 第 0 步：拿到源图像（分支 A）

源图可能是"假图片"——扩展名是 `.jpeg` 但内容其实是内嵌 base64 JPEG 的 SVG。先检查：

```bash
file 源图路径
head -c 50 源图路径
```

如果是 SVG 包装，提取里面的图像（注意 base64 里有 HTML 实体 `&#10;` 换行符，要先 `html.unescape`）：

```python
import re, base64, html
s=open(path,encoding='utf-8').read()
m=re.search(r'xlink:href="data:image/jpeg;base64,([^"]+)"',s)
data=base64.b64decode(re.sub(r'\s','',html.unescape(m.group(1))))
open('/tmp/embedded_image.jpg','wb').write(data)
```

### 第 1 步：生成低锚点对称 SVG

用 `scripts/trace_simple.py`，改开头的路径常量：

- `SRC` → 提取出的图像路径
- `Y0, Y1` → 纹路带的上下边界（用逐行统计暗像素定位，见脚本注释）
- `EPS` → 保持 1.8，除非用户明确要增减锚点

```bash
python3 scripts/trace_simple.py
```

脚本做：骨架化 → 连续笔画追踪 → Douglas-Peucker 抽稀 → Catmull-Rom 贝塞尔 → 中轴钳制 → 左右镜像分组。

### 第 2 步：整理三条横线（关键，别漏，仅分支 A）

骨架追踪会把横向边界线切碎，必须替换成三条独立完整直线：

| 线 | band 内 y | 原图 y（Y0=205 时） |
|---|---|---|
| 上边界线 1 | 0 | 205 |
| 上边界线 2 | 10 | 215 |
| 底线 | 341 | 546 |

用逐行"最长连续暗像素"定位实际 y（见记忆中的方法）。替换后**清掉被钳制到中轴 x=702 的零长度残片**（`M 702,y L 702,y` 这类，以及 y≈10 的短碎段）。

### 第 3 步：导出验证 + 打开

```bash
inkscape 输出.svg --export-type=png --export-filename=预览.png --export-width=1404
open -a Inkscape 输出.svg
```

肉眼核对：① 左右对称；② 三条横线完整贯穿无缺口；③ 中轴处无加粗重叠；④ 纹路无失真断裂。

## 分支 B 工作流（整幅面板纹饰）

用 `scripts/trace_panel.py`，改开头常量：`SRC`（源图）、`OUT`（输出）、`MID`（中轴=图宽一半）、`W/H`、`CROP_TOP/CROP_BOTTOM` 及 x<55 裁边区。

```bash
python3 scripts/trace_panel.py
~/.local/bin/inkscape 输出.svg --export-type=png --export-filename=预览.png --export-width=图宽
```

脚本流程（顺序不能乱）：

1. **阈值 205 + 裁外框**：`y<60 / y>1060 / x<55` 置白。必须先裁外框，否则高阈值会把外框外淡灰阴影提成大弧线。
2. **骨架化**：`skeletonize(remove_small_objects(gray<205, min_size=8))`。裁边后约 39 个连通分量，其中多数是简单双端笔画。
3. **按连通分量连续追踪**（连贯性的关键）：对每个分量，从其端点(deg=1)出发，在分叉处选与来向**最直**的分支继续走到底，用 seen 集合防重复；剩余像素再逐段走。一条笔画一次走完，不会在分叉处断成多截。
4. **不桥接**：高阈值下分量已连通，任何跨端点桥接都会引入伪拓扑。
5. **RDP 抽稀 EPS=1.8 + Catmull-Rom 贝塞尔**：控制点限幅在相邻段外扩 `pad=max(3, 0.5*(dx+dy))` 内，防长边过冲。
6. **左半 + 镜像**：先只取 x≤MID 追踪（不用钳制右半，否则中轴出竖线），右半用 `translate(2*MID,0) scale(-1,1)` 镜像。

肉眼核对：① 线条连贯无断口；② 无外围伪弧线；③ 中央椭圆完整；④ 左右对称；⑤ 中轴无竖线/横线伪影。

**踩过的坑**（别重犯，按代价从大到小）：
- **阈值 150 是线条断裂的头号元凶**：骨架断成 75 段（205 只有 39 段）。低阈值 + 任何桥接/配对算法都救不回连贯性，**必须用 205**。
- **图论分割 + 分叉配对 / 迭代拼接都不行**：135→241 条，分叉处仍断。正解是"按连通分量连续追踪"，一步到位得到 77 条。
- **端点桥接（GAP 6~40）会把走线拐角和外框连出大圆弧、产生中轴横线**，纯属帮倒忙。
- 用"钳制右半 x≤MID"代替"先裁左半"会产生中轴竖线。
- 阈值 205 但**不裁外框**会有外围淡灰阴影伪弧线——裁边和高阈值必须配套。

## 分支 C 工作流（位图文字描边）

用 `scripts/text_outline.py`，改开头常量（或直接在命令行传参）：

```bash
python3 scripts/text_outline.py 输入.png 输出.svg
```

不传参时默认：`SRC=/Users/wengacc/Downloads/drawing.png`、`OUT=~/Downloads/drawing_文字轮廓.svg`、`THRESH=128`、`EPS=1.6`、`SW=1.5`。

脚本流程（与纹路分支不同，**不走骨架化**）：

1. **灰度二值**：`a < 128`（深色文字为正）。
2. **闭合轮廓提取**：`measure.find_contours(bw, 0.5)` —— 每个字母的外轮廓和内孔各返回一条闭合轮廓。**内孔会自动被描出**（P/d/e/o 的洞），这是与纹路骨架化最大的区别。
3. **闭合 RDP 抽稀**：从距质心最远点把闭合环断开成开放折线 → RDP(EPS=1.6) → 闭合。
4. **闭合 Catmull-Rom 贝塞尔**：n 个点生成 n 段三次贝塞尔，控制点按相邻点 1/6 外扩，首尾闭合。
5. **输出中空描边 SVG**：`fill=none`、`stroke-width=1.5`、round linecap/join，保留原图 viewBox 尺寸。

### 验证

```bash
inkscape 输出.svg --export-type=png --export-filename=预览.png --export-width=1200
open -a Inkscape 输出.svg
```

肉眼核对：① 每行文字完整；② 字母是中空的（只有轮廓线）；③ 内孔（如 P/d/e/o）和衬线细节都描出；④ 无断裂、变形、多余线。

### 变体

- 要**实心填充**文字：把 `fill="none"` 改为 `fill="#000000"`（内孔靠路径闭合方向自动挖空，或加 `fill-rule="evenodd"`）。
- 改线宽：调 `SW`；改锚点密度：调 `EPS`（越大越少）。

## 分支 D：填充双轮廓粗线转中心线（3D 凹印刀路）

`scripts/filled_to_centerline.py`：源是**填充的双轮廓粗带**（外框+内框围成的带，无 stroke 属性），要提成**单条中心线**用于凹印刀路。流程：Inkscape 渲染 PNG → 二值 → 骨架化 → 连续笔画追踪 → RDP(EPS=2) → Catmull-Rom 贝塞尔。关键点：闭合 4 点矩形必须用 `is_polygon()` 判定走 `L` 直线段，否则 Catmull-Rom 会把直角外扩成圆角框。

## 本机环境

- Inkscape CLI 在 `~/.local/bin/inkscape`（软链到 `/Applications/Inkscape.app/Contents/MacOS/inkscape`），已验证 SVG→PNG 正常
- 依赖：`numpy`, `Pillow`, `scipy`, `scikit-image`（本机 Python 环境已装）
- **不需要** GIMP / ImageMagick / potrace
- GitHub 主站和 raw 不通；API / codeload / SSH 通（详见用户长期记忆）

## 不做什么

- 分支 A/B 不做纯轮廓描边（potrace 式双线）——这两个分支用户要的是单线中心线 + 低锚点，描边用户自己后加
- 分支 A/B 不把横幅文字（如 "ORTU LUCIS"）描进去，只处理纹路；**要描文字走分支 C**
- 分支 A：不强行连接原图中断开的短线端点（如实保留）
- 分支 B：不做任何端点桥接；连贯性靠高阈值(205)保证骨架连通 + 按分量连续追踪，不靠"补线"

## Inkscape 窗口习惯（2026-12-10 用户明确要求）

- **不要另开新窗口**：更新 SVG 后直接覆盖写同一路径，让用户自己在当前 Inkscape 窗口按 `⌘O` / `⌘R` 载入；不要反复 `open -a Inkscape 输出.svg` 弹新窗口。
- 本环境下 AppleScript / System Events 被权限挡住（错误 -10004），无法远程触发快捷键；别在这上面耗时间。
- 导出 PNG 预览用 CLI：`~/.local/bin/inkscape 输入.svg --export-type=png --export-filename=预览.png --export-width=图宽`，把预览图给用户看即可。
