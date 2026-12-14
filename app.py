from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

import geopandas as gpd
import pandas as pd
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QFont
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QFileDialog, QMessageBox, QListWidget,
    QListWidgetItem, QDockWidget, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QWidget, QToolBar, QLabel, QStatusBar, QInputDialog
)
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure


@dataclass
class MapLayer:
    name: str
    path: Path
    data: gpd.GeoDataFrame
    visible: bool = True


class MapCanvas(FigureCanvasQTAgg):
    def __init__(self, parent=None):
        self.figure = Figure(figsize=(8, 6), tight_layout=True)
        self.ax = self.figure.add_subplot(111)
        super().__init__(self.figure)
        self.setParent(parent)
        self.ax.set_facecolor("#f4f7fa")
        self.ax.set_title("地图视图")
        self.ax.set_xlabel("X")
        self.ax.set_ylabel("Y")

    def draw_layers(self, layers):
        self.ax.clear()
        self.ax.set_facecolor("#f4f7fa")
        drawn = 0
        for layer in layers:
            if not layer.visible or layer.data.empty:
                continue
            try:
                layer.data.plot(
                    ax=self.ax, alpha=0.72, linewidth=0.8,
                    edgecolor="#34495e", cmap="tab20"
                )
                drawn += 1
            except Exception as exc:
                print(f"Render warning ({layer.name}): {exc}")
        self.ax.set_title(f"地图视图 · {drawn} 个可见图层")
        self.ax.set_xlabel("X")
        self.ax.set_ylabel("Y")
        self.ax.grid(True, alpha=0.15)
        self.draw()

    def zoom_full(self, layers):
        bounds = [layer.data.total_bounds for layer in layers
                  if layer.visible and not layer.data.empty]
        if not bounds:
            return
        import numpy as np
        all_bounds = np.asarray(bounds)
        xmin, ymin = all_bounds[:, 0].min(), all_bounds[:, 1].min()
        xmax, ymax = all_bounds[:, 2].max(), all_bounds[:, 3].max()
        dx, dy = max(xmax - xmin, 1e-9), max(ymax - ymin, 1e-9)
        self.ax.set_xlim(xmin - dx * .05, xmax + dx * .05)
        self.ax.set_ylim(ymin - dy * .05, ymax + dy * .05)
        self.draw()


class AttributeWindow(QWidget):
    def __init__(self, gdf: gpd.GeoDataFrame, title: str):
        super().__init__()
        self.setWindowTitle(f"属性表 - {title}")
        self.resize(900, 480)
        layout = QVBoxLayout(self)
        table = QTableWidget()
        display = gdf.drop(columns=["geometry"], errors="ignore")
        table.setRowCount(len(display))
        table.setColumnCount(len(display.columns))
        table.setHorizontalHeaderLabels([str(c) for c in display.columns])
        for r in range(len(display)):
            for c, col in enumerate(display.columns):
                value = display.iloc[r, c]
                item = QTableWidgetItem("" if pd.isna(value) else str(value))
                table.setItem(r, c, item)
        table.setSortingEnabled(True)
        table.resizeColumnsToContents()
        layout.addWidget(table)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("GeoStudio GIS 专业版")
        self.resize(1440, 900)
        self.layers: list[MapLayer] = []
        self.canvas = MapCanvas(self)
        self.setCentralWidget(self.canvas)
        self._build_actions()
        self._build_layer_panel()
        self._build_status()
        self.canvas.draw_layers(self.layers)

    def _build_actions(self):
        toolbar = QToolBar("GIS 工具栏")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        actions = [
            ("添加数据", self.add_data),
            ("移除图层", self.remove_layer),
            ("缩放至全图", self.zoom_full),
            ("属性表", self.open_attributes),
            ("缓冲区", self.run_buffer),
        ]
        for label, callback in actions:
            action = QAction(label, self)
            action.triggered.connect(callback)
            toolbar.addAction(action)

        menu = self.menuBar()
        file_menu = menu.addMenu("文件")
        for label, callback in [("添加数据…", self.add_data), ("退出", self.close)]:
            action = QAction(label, self)
            action.triggered.connect(callback)
            file_menu.addAction(action)

        view_menu = menu.addMenu("视图")
        action = QAction("缩放至全图", self)
        action.triggered.connect(self.zoom_full)
        view_menu.addAction(action)

        analysis_menu = menu.addMenu("分析")
        action = QAction("缓冲区…", self)
        action.triggered.connect(self.run_buffer)
        analysis_menu.addAction(action)

    def _build_layer_panel(self):
        dock = QDockWidget("内容 / 图层", self)
        dock.setAllowedAreas(Qt.LeftDockWidgetArea | Qt.RightDockWidgetArea)
        self.layer_list = QListWidget()
        self.layer_list.itemChanged.connect(self.on_layer_changed)
        self.layer_list.itemDoubleClicked.connect(lambda _: self.open_attributes())
        dock.setWidget(self.layer_list)
        self.addDockWidget(Qt.LeftDockWidgetArea, dock)

    def _build_status(self):
        status = QStatusBar()
        status.showMessage("就绪 · 支持矢量数据：Shapefile、GeoJSON、GeoPackage、GML、KML 等")
        self.setStatusBar(status)

    def add_data(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, "添加 GIS 数据", "",
            "GIS 数据 (*.shp *.gpkg *.geojson *.json *.gml *.kml *.zip);;所有文件 (*)"
        )
        for path_str in paths:
            path = Path(path_str)
            try:
                gdf = gpd.read_file(path)
                if gdf.empty:
                    QMessageBox.warning(self, "空图层", f"{path.name} 不包含要素。")
                    continue
                layer = MapLayer(path.stem, path, gdf)
                self.layers.append(layer)
                item = QListWidgetItem(layer.name)
                item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
                item.setCheckState(Qt.Checked)
                item.setData(Qt.UserRole, len(self.layers) - 1)
                self.layer_list.addItem(item)
                self.statusBar().showMessage(
                    f"已加载 {path.name} · {len(gdf):,} 个要素 · CRS: {gdf.crs or '未知'}"
                )
            except Exception as exc:
                QMessageBox.critical(self, "数据读取失败", f"无法读取 {path.name}\n\n{exc}")
        self.refresh_map()

    def on_layer_changed(self, item):
        index = item.data(Qt.UserRole)
        if index is not None and index < len(self.layers):
            self.layers[index].visible = item.checkState() == Qt.Checked
            self.refresh_map()

    def refresh_map(self):
        self.canvas.draw_layers(self.layers)

    def zoom_full(self):
        self.refresh_map()
        self.canvas.zoom_full(self.layers)

    def selected_layer(self):
        row = self.layer_list.currentRow()
        if row < 0 or row >= len(self.layers):
            QMessageBox.information(self, "选择图层", "请先在左侧图层列表中选择一个图层。")
            return None
        return self.layers[row]

    def remove_layer(self):
        row = self.layer_list.currentRow()
        if row < 0:
            return
        self.layer_list.takeItem(row)
        self.layers.pop(row)
        # Rebuild indices after deletion.
        for i in range(self.layer_list.count()):
            self.layer_list.item(i).setData(Qt.UserRole, i)
        self.refresh_map()

    def open_attributes(self):
        layer = self.selected_layer()
        if layer:
            window = AttributeWindow(layer.data, layer.name)
            window.setAttribute(Qt.WA_DeleteOnClose)
            window.show()
            self._attribute_windows = getattr(self, "_attribute_windows", [])
            self._attribute_windows.append(window)

    def run_buffer(self):
        layer = self.selected_layer()
        if not layer:
            return
        if layer.data.crs is None:
            QMessageBox.warning(self, "缺少坐标系", "该图层没有 CRS。请先定义或转换坐标系。")
            return
        distance, ok = QInputDialog.getDouble(
            self, "缓冲区分析", "缓冲距离（图层坐标单位）", 100.0, 0.000001, 1e12, 3
        )
        if not ok:
            return
        try:
            source = layer.data
            # Buffer distances must be meaningful in a projected CRS.
            if source.crs.is_geographic:
                QMessageBox.warning(
                    self, "坐标系提示",
                    "当前图层使用经纬度坐标系。缓冲距离将按度计算，结果通常不符合实际距离。"
                    "建议先投影到适合研究区的米制坐标系。"
                )
            result = source.copy()
            result["geometry"] = source.geometry.buffer(distance)
            output, _ = QFileDialog.getSaveFileName(
                self, "保存缓冲区结果", f"{layer.name}_buffer.gpkg",
                "GeoPackage (*.gpkg);;GeoJSON (*.geojson);;Shapefile (*.shp)"
            )
            if not output:
                return
            result.to_file(output)
            out_path = Path(output)
            self.layers.append(MapLayer(out_path.stem, out_path, result))
            item = QListWidgetItem(out_path.stem)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Checked)
            item.setData(Qt.UserRole, len(self.layers) - 1)
            self.layer_list.addItem(item)
            self.refresh_map()
            self.statusBar().showMessage(f"缓冲区处理完成：{output}")
        except Exception as exc:
            QMessageBox.critical(self, "处理失败", str(exc))


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("GeoStudio GIS 专业版")
    app.setStyle("Fusion")
    app.setFont(QFont("PingFang SC", 13))
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
