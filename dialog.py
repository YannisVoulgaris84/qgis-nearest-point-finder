# -*- coding: utf-8 -*-
import math
from qgis.PyQt.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QTextEdit,
    QGroupBox, QMessageBox, QSizePolicy,
    QListWidget, QListWidgetItem, QAbstractItemView,
    QTabWidget
)
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QColor
from qgis.core import (
    QgsProject, QgsWkbTypes, QgsDistanceArea,
    QgsCoordinateReferenceSystem, QgsCoordinateTransform,
    QgsPointXY
)
from qgis.gui import QgsHighlight


HIGHLIGHT_COLORS = [
    QColor(30,  144, 255, 220),   # dodger blue
    QColor(255, 165, 0,   220),   # orange
    QColor(50,  205, 50,  220),   # lime green
    QColor(186, 85,  211, 220),   # medium orchid
    QColor(0,   206, 209, 220),   # dark turquoise
    QColor(255, 215, 0,   220),   # gold
    QColor(255, 105, 180, 220),   # hot pink
]
OVERALL_COLOR = QColor(255, 50, 50, 255)


class NearestPointDialog(QDialog):
    def __init__(self, iface):
        super().__init__(iface.mainWindow())
        self.iface = iface
        self.highlights = []
        self.setWindowTitle('Nearest Point Finder  v2')
        self.setMinimumWidth(480)
        self.setMinimumHeight(580)
        self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
        self._build_ui()

    def _build_ui(self):
        main_layout = QVBoxLayout()
        main_layout.setSpacing(10)

        layer_group = QGroupBox('Point Layers  (Ctrl+click or Shift+click to select multiple)')
        layer_layout = QVBoxLayout()
        self.layer_list = QListWidget()
        self.layer_list.setSelectionMode(QAbstractItemView.MultiSelection)
        self.layer_list.setMinimumHeight(120)
        layer_layout.addWidget(self.layer_list)
        sel_btn_layout = QHBoxLayout()
        btn_all = QPushButton('Select All')
        btn_all.clicked.connect(self.layer_list.selectAll)
        btn_none = QPushButton('Clear Selection')
        btn_none.clicked.connect(self.layer_list.clearSelection)
        sel_btn_layout.addWidget(btn_all)
        sel_btn_layout.addWidget(btn_none)
        layer_layout.addLayout(sel_btn_layout)
        layer_group.setLayout(layer_layout)
        main_layout.addWidget(layer_group)

        coord_group = QGroupBox('Target Coordinates (WGS 84)')
        coord_layout = QVBoxLayout()
        lat_layout = QHBoxLayout()
        lat_layout.addWidget(QLabel('Latitude :'))
        self.lat_input = QLineEdit()
        self.lat_input.setPlaceholderText('e.g. 37.9838')
        lat_layout.addWidget(self.lat_input)
        coord_layout.addLayout(lat_layout)
        lon_layout = QHBoxLayout()
        lon_layout.addWidget(QLabel('Longitude:'))
        self.lon_input = QLineEdit()
        self.lon_input.setPlaceholderText('e.g. 23.7275')
        lon_layout.addWidget(self.lon_input)
        coord_layout.addLayout(lon_layout)
        coord_group.setLayout(coord_layout)
        main_layout.addWidget(coord_group)

        btn_layout = QHBoxLayout()
        self.find_btn = QPushButton('🔍  Find Nearest Points')
        self.find_btn.setStyleSheet(
            'QPushButton { background-color: #4CAF50; color: white; '
            'font-weight: bold; padding: 7px; font-size: 13px; }'
            'QPushButton:disabled { background-color: #aaa; }'
        )
        self.find_btn.clicked.connect(self.find_nearest)
        btn_layout.addWidget(self.find_btn)
        self.clear_btn = QPushButton('Clear Highlights')
        self.clear_btn.clicked.connect(self.clear_highlights)
        btn_layout.addWidget(self.clear_btn)
        main_layout.addLayout(btn_layout)

        self.tabs = QTabWidget()
        self.overall_box = QTextEdit()
        self.overall_box.setReadOnly(True)
        self.overall_box.setStyleSheet('font-family: monospace; font-size: 11px;')
        self.tabs.addTab(self.overall_box, '🏆  Overall Nearest')
        self.perlayer_box = QTextEdit()
        self.perlayer_box.setReadOnly(True)
        self.perlayer_box.setStyleSheet('font-family: monospace; font-size: 11px;')
        self.tabs.addTab(self.perlayer_box, '📋  Per-Layer Results')
        main_layout.addWidget(self.tabs)

        self.setLayout(main_layout)

    def populate_layers(self):
        previously_selected = set()
        for i in range(self.layer_list.count()):
            item = self.layer_list.item(i)
            if item.isSelected():
                previously_selected.add(item.data(Qt.UserRole))
        self.layer_list.clear()

        point_layers = [
            layer for layer in QgsProject.instance().mapLayers().values()
            if hasattr(layer, 'geometryType') and
               layer.geometryType() == QgsWkbTypes.PointGeometry
        ]
        if not point_layers:
            self.find_btn.setEnabled(False)
            item = QListWidgetItem('— No point layers found —')
            item.setFlags(item.flags() & ~Qt.ItemIsSelectable)
            self.layer_list.addItem(item)
            return

        self.find_btn.setEnabled(True)
        for layer in point_layers:
            item = QListWidgetItem(layer.name())
            item.setData(Qt.UserRole, layer.id())
            self.layer_list.addItem(item)
            if layer.id() in previously_selected:
                item.setSelected(True)

    def find_nearest(self):
        self.clear_highlights()
        self.overall_box.clear()
        self.perlayer_box.clear()

        selected_items = self.layer_list.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, 'No Layers', 'Please select at least one point layer.')
            return

        layers = [
            QgsProject.instance().mapLayer(item.data(Qt.UserRole))
            for item in selected_items
            if QgsProject.instance().mapLayer(item.data(Qt.UserRole))
        ]

        try:
            target_lat = float(self.lat_input.text().strip())
            target_lon = float(self.lon_input.text().strip())
        except ValueError:
            QMessageBox.warning(self, 'Invalid Input', 'Please enter valid numeric coordinates.')
            return
        if not (-90 <= target_lat <= 90) or not (-180 <= target_lon <= 180):
            QMessageBox.warning(self, 'Invalid Input',
                                'Latitude must be −90…90 and Longitude −180…180.')
            return

        wgs84 = QgsCoordinateReferenceSystem('EPSG:4326')
        target_point = QgsPointXY(target_lon, target_lat)
        da = QgsDistanceArea()
        da.setSourceCrs(wgs84, QgsProject.instance().transformContext())
        da.setEllipsoid('WGS84')

        per_layer_results = []
        overall_best = None

        for idx, layer in enumerate(layers):
            transform = QgsCoordinateTransform(layer.crs(), wgs84, QgsProject.instance())
            nearest_feat = None
            min_dist = math.inf
            nearest_pt_wgs84 = None

            for feature in layer.getFeatures():
                geom = feature.geometry()
                if geom is None or geom.isEmpty():
                    continue
                try:
                    pt_wgs84 = transform.transform(geom.asPoint())
                except Exception:
                    continue
                dist = da.measureLine(target_point, pt_wgs84)
                if dist < min_dist:
                    min_dist = dist
                    nearest_feat = feature
                    nearest_pt_wgs84 = pt_wgs84

            result = {
                'layer': layer,
                'feature': nearest_feat,
                'distance': min_dist if nearest_feat else None,
                'pt_wgs84': nearest_pt_wgs84,
                'color_idx': idx,
            }
            per_layer_results.append(result)
            if nearest_feat and (overall_best is None or min_dist < overall_best['distance']):
                overall_best = result

        for i, res in enumerate(per_layer_results):
            if res['feature'] is None:
                continue
            color = HIGHLIGHT_COLORS[i % len(HIGHLIGHT_COLORS)]
            self._add_highlight(res['layer'], res['feature'], color, 4)

        if overall_best:
            self._add_highlight(overall_best['layer'], overall_best['feature'], OVERALL_COLOR, 7)

        self._fill_overall_tab(overall_best, target_lat, target_lon)
        self._fill_perlayer_tab(per_layer_results, overall_best, target_lat, target_lon)
        self.tabs.setCurrentIndex(0)

        if overall_best:
            canvas = self.iface.mapCanvas()
            dest_crs = canvas.mapSettings().destinationCrs()
            pt = QgsCoordinateTransform(
                QgsCoordinateReferenceSystem('EPSG:4326'), dest_crs, QgsProject.instance()
            ).transform(overall_best['pt_wgs84'])
            canvas.setCenter(pt)
            canvas.refresh()

    def _fmt_dist(self, metres):
        if metres is None:
            return 'N/A'
        return f'{metres / 1000:.3f} km' if metres >= 1000 else f'{metres:.2f} m'

    def _feat_attrs(self, layer, feature):
        return [f'   {f.name()}: {feature.attributes()[i]}' for i, f in enumerate(layer.fields())]

    def _fill_overall_tab(self, best, tlat, tlon):
        if best is None:
            self.overall_box.setPlainText('No results found.')
            return
        lines = [
            '🏆  OVERALL NEAREST POINT',
            '=' * 40,
            f'Layer            : {best["layer"].name()}',
            f'Geodesic Distance: {self._fmt_dist(best["distance"])}',
            f'Feature ID       : {best["feature"].id()}',
            '', '📋 Attributes:',
        ] + self._feat_attrs(best['layer'], best['feature']) + [
            '',
            f'📍 Point coordinates (WGS84):',
            f'   Lat: {best["pt_wgs84"].y():.6f}',
            f'   Lon: {best["pt_wgs84"].x():.6f}',
            '',
            f'🎯 Target coordinates:',
            f'   Lat: {tlat:.6f}',
            f'   Lon: {tlon:.6f}',
        ]
        self.overall_box.setPlainText('\n'.join(lines))

    def _fill_perlayer_tab(self, results, overall_best, tlat, tlon):
        blocks = []
        for i, res in enumerate(results):
            layer = res['layer']
            is_overall = (
                overall_best and res['feature'] is not None and
                res['feature'].id() == overall_best['feature'].id() and
                layer.id() == overall_best['layer'].id()
            )
            header = f'[{i+1}] {layer.name()}{"  ◀ OVERALL NEAREST" if is_overall else ""}'
            lines = [header, '-' * len(header)]
            if res['feature'] is None:
                lines.append('   ⚠ No valid features found in this layer.')
            else:
                lines += [
                    f'   Distance  : {self._fmt_dist(res["distance"])}',
                    f'   Feature ID: {res["feature"].id()}',
                    '   Attributes:',
                ] + self._feat_attrs(layer, res['feature']) + [
                    f'   Lat: {res["pt_wgs84"].y():.6f}',
                    f'   Lon: {res["pt_wgs84"].x():.6f}',
                ]
            blocks.append('\n'.join(lines))
        self.perlayer_box.setPlainText('\n\n'.join(blocks))

    def _add_highlight(self, layer, feature, color, width=4):
        h = QgsHighlight(self.iface.mapCanvas(), feature, layer)
        h.setColor(color)
        h.setWidth(width)
        h.show()
        self.highlights.append(h)

    def clear_highlights(self):
        for h in self.highlights:
            h.hide()
            del h
        self.highlights = []
        self.iface.mapCanvas().refresh()

    def closeEvent(self, event):
        self.clear_highlights()
        super().closeEvent(event)
