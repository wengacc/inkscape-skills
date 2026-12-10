# Inkscape Skills for WorkBuddy

本机在用的两个 Inkscape 相关 WorkBuddy Skill，供备份与跨设备迁移。直接把对应目录复制到 `~/.workbuddy/skills/` 即可安装。

## Skill 一览

| Skill | 用途 | 安装目录 |
|---|---|---|
| **gimp-inkscape** | 通用图片处理：SVG 创建/导出、SVG→PNG、缩放裁剪、格式转换、加水印文字、合成、批量压缩、GIF、PDF 转图等 | `~/.workbuddy/skills/gimp-inkscape/` |
| **pattern-vectorize** | 把位图的深色纹路/文字矢量化成低锚点 SVG，支持左右镜像对称、文字轮廓描边 | `~/.workbuddy/skills/pattern-vectorize/` |

## 关键字触发（调用方式）

Skills 靠 `SKILL.md` 头部 frontmatter 的 `description` 触发。对 WorkBuddy 说出下列关键字即可自动调用对应 skill。

### gimp-inkscape — 通用图片处理

- **中文**：图片处理、改图、裁剪缩放、格式转换、加文字、加水印、合成图、SVG 转 PNG、导出图片、批量压缩、去元数据、GIF 动画、PDF 转图、用 inkscape 导出/编辑
- **English**：`gimp`、`inkscape`、`imagemagick`、`resize/crop/convert image`、`svg to png`、`add text/watermark`、`composite`、`banner`、`social card`、`compress image`、`strip metadata`、`gif`、`pdf to image`、`webp`

示例：`用 gimp-inkscape 把这张 SVG 导出成 PNG`

### pattern-vectorize — 纹路/文字矢量化

- **中文**：纹路矢量化、图案描线、图像转 SVG 曲线、对称纹样、urn 纹路、低锚点曲线、描出纹路、曲线描绘纹路、文字描边、文字轮廓、文字转矢量、字形描边
- **触发场景**：位图里深色装饰纹路 → 低锚点对称 SVG；位图文字 → 中空描边矢量轮廓；填充粗线 → 单线中心线（3D 凹印刀路）

示例：`用 pattern-vectorize 把这张图的纹路描出来` / `用 pattern-vectorize 给这张图的文字描边`

## 依赖环境

- Inkscape CLI：软链 `~/.local/bin/inkscape` → `/Applications/Inkscape.app/Contents/MacOS/inkscape`（macOS）；已验证 SVG→PNG 正常
- pattern-vectorize 依赖 Python：`numpy`、`Pillow`、`scipy`、`scikit-image`
- gimp-inkscape 还会按需调用 GIMP / ImageMagick / FFmpeg / ExifTool / OptiPNG / jpegoptim / pdftoppm，用到时若缺失再逐个安装

## 目录结构

```
.
├── gimp-inkscape/
│   └── SKILL.md
├── pattern-vectorize/
│   ├── SKILL.md
│   └── scripts/
│       ├── trace_simple.py          # 分支 A：横向纹路带 → 低锚点对称曲线
│       ├── trace_panel.py           # 分支 B：整幅面板纹饰
│       ├── text_outline.py          # 分支 C：位图文字 → 中空轮廓描边
│       ├── filled_to_centerline.py  # 分支 D：填充粗线 → 单线中心线（凹印）
│       └── crop_left.py             # 沿中轴裁切备用脚本
└── README.md
```
