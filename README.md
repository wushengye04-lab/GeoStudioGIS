# GeoStudio GIS 专业版

面向 **Apple Silicon（M1/M2/M3/M4 等）macOS** 的中文桌面 GIS 项目。界面默认中文，采用 PySide6 + GeoPandas + Matplotlib。

## 当前版本：0.1.1

### 当前功能
- 中文桌面主窗口与 ArcGIS Pro 风格的工具栏/图层面板布局
- 加载 Shapefile、GeoPackage、GeoJSON、GML、KML 等常见矢量数据
- 多图层显示、图层可见性开关、移除图层、缩放至全图
- 属性表查看
- 基础矢量缓冲区分析并保存结果

## Apple Silicon macOS 安装

建议使用原生 ARM64 Python 3.11 或 3.12。请在终端确认当前架构：

```bash
uname -m
```

Apple Silicon 原生终端通常应显示 `arm64`。建议不要混用 Intel（x86_64）Python 与 ARM64 原生 GIS 依赖。

创建环境并安装：

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e .
```

启动：

```bash
geostudio
```

也可以：

```bash
python -m geostudio.app
```

## 可选栅格依赖

```bash
pip install -e ".[raster]"
```

安装后续栅格模块时，将使用 Rasterio/GDAL 生态。原生依赖应在 ARM64 环境中安装和测试。

## 打包为 macOS 应用（开发阶段）

```bash
pip install pyinstaller
pyinstaller --windowed --name "GeoStudio GIS" --clean geostudio/app.py
```

此命令是开发阶段打包起点，不代表已完成签名、公证或跨机器兼容性验证。正式发布前需要在 Apple Silicon Mac 上验证 GDAL/PROJ 等原生依赖，并按需完成 Apple Developer ID 签名与公证。

## 项目结构

```text
GeoStudioGIS/
├── geostudio/
│   ├── __init__.py
│   └── app.py
├── pyproject.toml
└── README.md
```

## 后续路线
1. 图层样式、分类渲染、标注和坐标状态栏
2. 投影转换、裁剪、相交、融合、空间连接
3. 栅格图层、栅格计算器、重分类与裁剪
4. 地图布局、图例、比例尺、指北针和 PDF 导出
5. 处理历史、模型构建器和批处理
6. 自动化测试、ARM64 原生打包、签名与公证

## 重要说明
这是可运行的第一阶段工程底座，不应被视为已经达到 ArcGIS Pro 全部功能的成品。空间分析结果应结合数据 CRS、单位和有效性进行检查。


## 制作 DMG 安装包（Apple Silicon Mac 上执行）

项目提供 `scripts/build_macos_dmg.sh`。在 M 系列 Mac 上完成依赖安装后：

```bash
chmod +x scripts/build_macos_dmg.sh
./scripts/build_macos_dmg.sh
```

成功后会在 `dist/GeoStudio-GIS-macOS-ARM64.dmg` 生成 DMG。打开 DMG 后，将 GeoStudio GIS 拖到 Applications 即可。

注意：
- DMG 必须在 macOS 上制作；不能在当前 Linux 环境中可靠地产生可用的 macOS `.app`/DMG。
- 当前脚本用于本地开发测试，不执行 Developer ID 签名和 Apple 公证。公开分发前应配置 Apple Developer ID、签名、硬化运行时和 notarization。
- 打包后必须在目标 macOS 版本的干净 Apple Silicon 设备上验证 GUI、数据驱动器及 GDAL/PROJ 等原生库。
