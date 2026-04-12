# 🧩 Perler Bead Pixel Generator

一个简洁优雅的 Web 服务，将任意图片转换为拼豆（Bead）像素图案，支持多品牌色号、颜色筛选和实时预览。

## ✨ 功能特性

- **📷 图片上传** — 拖拽或点击上传，支持 JPG/PNG/GIF/WebP
- **🎨 多品牌色号** — 支持 1500+ 颜色，覆盖 Perler、Hama、Artkal、Nabbi、Yant 等主流品牌
- **🗑️ 删除颜色** — 点击颜色卡片的 × 按钮，排除不想要的颜色，图案实时重新计算
- **📐 自定义尺寸** — 网格尺寸 10×10 到 100×100
- **🌈 颜色数量限制** — 限制使用的颜色数量，简化图案难度
- **👀 实时预览** — 纯色块预览，下载时显示色号编号
- **📥 多种下载** — PNG 带编号图案 + TXT 色号清单

## 🚀 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 运行服务

```bash
python app.py
```

打开浏览器访问 `http://localhost:5001`

### 构建 Docker（可选）

```bash
docker build -t perler-generator .
docker run -p 5001:5001 perler-generator
```

## 🎮 使用方法

1. 上传任意图片（JPG/PNG/GIF/WebP）
2. 选择品牌（Perler / Hama / Artkal / Nabbi / ...）
3. 调整网格尺寸（10-100）和最大颜色数（2-48）
4. 点击"生成拼豆图案"，查看预览
5. 删除不喜欢的颜色，图案自动重新计算
6. 下载 PNG 图案或 TXT 色号清单

## 🌈 支持的品牌色号

| 品牌 | 类型 | 颜色数 |
|------|------|--------|
| Perler | 标准豆 | 103 |
| Perler Mini | 迷你豆 | 41 |
| Perler Caps | 圆形盖豆 | 26 |
| Hama | Midi 中号 | 92 |
| Hama Mini | 迷你豆 | 78 |
| Hama Maxi | 大号 | 25 |
| Artkal A/C/M/R/S | 2.6mm / 5mm | 800+ |
| Mard | — | 291 |
| Nabbi | 法国 | 30 |
| Yant | — | 119 |
| DiamondDotz | 钻石画 | 461+ |

**总计：1500+ 颜色**

## 🛠️ 技术栈

- **后端**: Python + Flask + Pillow + NumPy
- **前端**: HTML5 + CSS3 + Vanilla JS
- **图像处理**: PIL / Pillow, NumPy 颜色匹配
- **Docker**: Alpine Linux 多阶段构建

## 📝 许可证

MIT License
