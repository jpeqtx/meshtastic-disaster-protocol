from __future__ import annotations

import json
from pathlib import Path

from PySide6.QtCore import QStandardPaths, QTimer, QUrl
from PySide6.QtWidgets import QCheckBox, QComboBox, QHBoxLayout, QLabel, QLineEdit, QPushButton, QTextEdit, QVBoxLayout, QWidget, QSplitter

from app.features.ledger.position_policy import project_position
from app.store import AppStore
from app.ui.widgets import NoWheelSpinBox

try:
    from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile
    from PySide6.QtWebEngineWidgets import QWebEngineView
    WEBENGINE_AVAILABLE = True
except Exception:
    WEBENGINE_AVAILABLE = False
    QWebEngineView = None  # type: ignore
    QWebEnginePage = None  # type: ignore
    QWebEngineProfile = None  # type: ignore


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en"><head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<style>
html, body, #map { height:100%; margin:0; padding:0; }
#msg { position:absolute; left:12px; top:12px; z-index:1000; background:rgba(255,255,255,0.92); border:1px solid #888; border-radius:4px; padding:6px 10px; font-size:12px; }
</style></head>
<body>
<div id="msg">Loading map...</div><div id="map"></div>
<script>
const msg = document.getElementById('msg');
const map = L.map('map');
const nodeLayer = L.layerGroup().addTo(map);
const incidentLayer = L.layerGroup().addTo(map);
const homeLayer = L.layerGroup().addTo(map);
const failedTiles = new Set();
let firstRender = true;
let selectedNodeId = null;
let selectedIncidentId = null;
let homePosition = null;
const DEFAULT_FALLBACK = [35.681236, 139.767125];
const DEFAULT_ZOOM = 7;
let tileLayer = null;
function setTileLayerConfig(tileUrl, attribution, maxZoom) {
  if (tileLayer) { map.removeLayer(tileLayer); }
  tileLayer = L.tileLayer(tileUrl, {
    maxZoom: maxZoom || 19, attribution: attribution || '', crossOrigin: true,
    keepBuffer: 2, updateWhenIdle: true,
    errorTileUrl: 'data:image/gif;base64,R0lGODlhAQABAAD/ACwAAAAAAQABAAACADs='
  }).addTo(map);
}
setTileLayerConfig('https://tile.openstreetmap.org/{z}/{x}/{y}.png', '&copy; OpenStreetMap contributors', 19);
function updateMsg(extra) {
  const base = failedTiles.size ? `Tile retry/errors: ${failedTiles.size}` : 'Map OK';
  msg.textContent = extra ? `${base} | ${extra}` : base;
}
function renderHome() {
  homeLayer.clearLayers();
  if (!homePosition) return;
  const marker = L.circleMarker([homePosition.latitude, homePosition.longitude], {
    radius: 6, color: '#2ca02c', weight: 2, fillOpacity: 0.9,
  }).addTo(homeLayer);
  marker.bindPopup(homePosition.label || 'Local device');
}
function renderNodes(nodes) {
  nodeLayer.clearLayers();
  const bounds = [];
  nodes.forEach(node => {
    const marker = L.circleMarker([node.latitude, node.longitude], {
      radius: node.node_id === selectedNodeId ? 10 : 7,
      color: node.node_id === selectedNodeId ? '#d62728' : '#1f77b4',
      weight: node.node_id === selectedNodeId ? 4 : 2,
      fillOpacity: 0.9,
    }).addTo(nodeLayer);
    marker.bindPopup([node.long_name || node.short_name || node.node_id, node.node_id].filter(Boolean).join('<br>'));
    bounds.push([node.latitude, node.longitude]);
  });
  return bounds;
}
function renderIncidents(incidents, bounds) {
  incidentLayer.clearLayers();
  incidents.forEach(item => {
    let marker = null;
    const isSelected = item.incident_id === selectedIncidentId;
    if (item.render_policy === 'area') {
      marker = L.rectangle([
        [item.latitude - 0.05, item.longitude - 0.05],
        [item.latitude + 0.05, item.longitude + 0.05]
      ], { color: isSelected ? '#d62728' : '#ff7f0e', weight: isSelected ? 3 : 2, fillOpacity: 0.20 }).addTo(incidentLayer);
    } else {
      marker = L.rectangle([
        [item.latitude - 0.0025, item.longitude - 0.0025],
        [item.latitude + 0.0025, item.longitude + 0.0025]
      ], { color: isSelected ? '#d62728' : '#ff7f0e', weight: isSelected ? 3 : 2, fillOpacity: isSelected ? 0.50 : 0.35 }).addTo(incidentLayer);
    }
    marker.bindPopup(`${item.incident_id}<br>${item.current_status}<br>${item.position_policy}`);
    bounds.push([item.latitude, item.longitude]);
  });
}
function renderAll(nodes, incidents) {
  renderHome();
  const bounds = renderNodes(nodes);
  renderIncidents(incidents, bounds);
  if (homePosition) bounds.push([homePosition.latitude, homePosition.longitude]);
  if (!bounds.length) {
    if (homePosition) map.setView([homePosition.latitude, homePosition.longitude], DEFAULT_ZOOM);
    else map.setView(DEFAULT_FALLBACK, DEFAULT_ZOOM);
  } else if (firstRender) {
    if (homePosition) map.setView([homePosition.latitude, homePosition.longitude], DEFAULT_ZOOM);
    else if (bounds.length === 1) map.setView(bounds[0], DEFAULT_ZOOM);
    else map.fitBounds(bounds, {padding:[40,40], maxZoom: 10});
  }
  firstRender = false;
  updateMsg(`Nodes: ${nodes.length} | Incidents: ${incidents.length}${homePosition ? ' | Home ready' : ''}`);
}
function updateMap(nodes, incidents, selectedNode, selectedIncident, home, tileConfig) {
  if (tileConfig && tileConfig.tile_url) { setTileLayerConfig(tileConfig.tile_url, tileConfig.attribution, tileConfig.max_zoom || 19); }
  selectedNodeId = selectedNode || null; selectedIncidentId = selectedIncident || null; homePosition = home || null; renderAll(nodes || [], incidents || []);
}
</script>
</body></html>
"""


class MapTab(QWidget):
    def __init__(self, store: AppStore, ledger_service, map_package_service=None, send_waypoint_callback=None, attach_incident_callback=None) -> None:
        super().__init__()
        self.store = store
        self.ledger_service = ledger_service
        self.map_package_service = map_package_service
        self.send_waypoint_callback = send_waypoint_callback
        self.attach_incident_callback = attach_incident_callback
        self._page_ready = False
        self._last_signature = ''
        self._selected_node_id = ''
        self._home_position: dict | None = None
        self._selected_incident_id = ''

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)
        root.setSpacing(14)

        controls = QHBoxLayout()
        self.map_package_combo = QComboBox()
        self._map_packages = self.map_package_service.list_packages() if self.map_package_service is not None else []
        for item in self._map_packages:
            self.map_package_combo.addItem(item.get('label', item.get('package_id', '')), item.get('package_id', ''))
        self.nodes_check = QCheckBox('ノード')
        self.nodes_check.setChecked(True)
        self.incidents_check = QCheckBox('案件')
        self.incidents_check.setChecked(True)
        self.home_check = QCheckBox('自局')
        self.home_check.setChecked(True)
        refresh_btn = QPushButton('再描画')
        refresh_btn.clicked.connect(lambda: self._push_to_map(force=True))
        for w in [QLabel('表示'), self.nodes_check, self.incidents_check, self.home_check, QLabel('地図パック'), self.map_package_combo, refresh_btn]:
            controls.addWidget(w)
        controls.addStretch(1)
        root.addLayout(controls)

        self.splitter = QSplitter()
        if WEBENGINE_AVAILABLE:
            self.profile = QWebEngineProfile('meshtastic_map', self)
            cache_root = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.CacheLocation) or '.')
            cache_dir = cache_root / 'meshtastic_map'
            cache_dir.mkdir(parents=True, exist_ok=True)
            self.profile.setHttpUserAgent('MeshtasticPythonUI/0.1 (+desktop-map-view)')
            try:
                self.profile.setCachePath(str(cache_dir))
                self.profile.setPersistentStoragePath(str(cache_dir))
                self.profile.setHttpCacheType(QWebEngineProfile.HttpCacheType.DiskHttpCache)
            except Exception:
                pass
            self.page = QWebEnginePage(self.profile, self)
            self.view = QWebEngineView()
            self.view.setPage(self.page)
            self.view.loadFinished.connect(self._on_load_finished)
            self.splitter.addWidget(self.view)
            self.view.setHtml(HTML_TEMPLATE, QUrl('https://meshtastic.local/'))
        else:
            self.view = None
            fallback = QWidget()
            fallback_layout = QVBoxLayout(fallback)
            fallback_layout.addWidget(QLabel('QtWebEngine is not available.'))
            self.splitter.addWidget(fallback)

        detail_box = QWidget()
        detail_layout = QVBoxLayout(detail_box)
        detail_layout.setContentsMargins(0, 0, 0, 0)
        detail_layout.setSpacing(8)
        detail_layout.addWidget(QLabel('地図詳細'))
        self.detail = QTextEdit()
        self.detail.setReadOnly(True)
        self.empty_label = QLabel('地図表示対象なし')
        detail_layout.addWidget(self.empty_label)
        detail_layout.addWidget(self.detail)
        waypoint_box = QWidget()
        waypoint_layout = QVBoxLayout(waypoint_box)
        waypoint_row = QHBoxLayout()
        self.waypoint_channel = NoWheelSpinBox(); self.waypoint_channel.setRange(0, 7)
        self.waypoint_destination = QLineEdit('^all')
        waypoint_row.addWidget(QLabel('Waypoint ch'))
        waypoint_row.addWidget(self.waypoint_channel)
        waypoint_row.addWidget(QLabel('宛先'))
        waypoint_row.addWidget(self.waypoint_destination, 1)
        waypoint_layout.addLayout(waypoint_row)
        button_row = QHBoxLayout()
        self.send_incident_waypoint_btn = QPushButton('選択案件をWaypoint送信')
        self.send_incident_waypoint_btn.clicked.connect(self._send_selected_incident_waypoint)
        self.send_home_waypoint_btn = QPushButton('自局をWaypoint送信')
        self.send_home_waypoint_btn.clicked.connect(self._send_home_waypoint)
        self.attach_incident_btn = QPushButton('選択案件を短報へ反映')
        self.attach_incident_btn.clicked.connect(self._attach_selected_incident)
        button_row.addWidget(self.send_incident_waypoint_btn)
        button_row.addWidget(self.send_home_waypoint_btn)
        button_row.addWidget(self.attach_incident_btn)
        button_row.addStretch(1)
        waypoint_layout.addLayout(button_row)
        detail_layout.addWidget(waypoint_box)
        self.splitter.addWidget(detail_box)
        self.splitter.setSizes([900, 320])
        root.addWidget(self.splitter, 1)

        self._debounce = QTimer(self)
        self._debounce.setSingleShot(True)
        self._debounce.timeout.connect(self._push_to_map)
        self.store.nodes_changed.connect(self._schedule_refresh)
        self.ledger_service.ledger_changed.connect(self._schedule_refresh)
        self.nodes_check.toggled.connect(lambda *_: self._push_to_map(force=True))
        self.incidents_check.toggled.connect(lambda *_: self._push_to_map(force=True))
        self.home_check.toggled.connect(lambda *_: self._push_to_map(force=True))
        self.map_package_combo.currentIndexChanged.connect(lambda *_: self._push_to_map(force=True))

    def _selected_map_package(self) -> dict | None:
        package_id = str(self.map_package_combo.currentData() or '')
        if not package_id and self._map_packages:
            return self._map_packages[0]
        if self.map_package_service is None:
            return None
        return self.map_package_service.get_package(package_id)

    def set_selected_node(self, node_id: str) -> None:
        self._selected_node_id = node_id
        self._refresh_detail()
        self._push_to_map(force=True)

    def set_selected_incident(self, incident_id: str) -> None:
        self._selected_incident_id = incident_id or ''
        self._refresh_detail()
        self._push_to_map(force=True)

    def set_home_position(self, latitude: float | None, longitude: float | None, label: str = 'Local device') -> None:
        if latitude is None or longitude is None:
            self._home_position = None
        else:
            self._home_position = {'latitude': float(latitude), 'longitude': float(longitude), 'label': label}
        self._refresh_detail()
        self._push_to_map(force=True)

    def _on_load_finished(self, ok: bool) -> None:
        self._page_ready = ok
        if ok:
            self._push_to_map(force=True)

    def _schedule_refresh(self) -> None:
        if self.view is not None:
            self._debounce.start(250)
        self._refresh_detail()

    def _collect_nodes(self) -> list[dict]:
        if not self.nodes_check.isChecked():
            return []
        nodes = []
        for node in self.store.state.nodes.values():
            if node.latitude is None or node.longitude is None:
                continue
            nodes.append({'node_id': node.node_id, 'short_name': node.short_name, 'long_name': node.long_name, 'latitude': node.latitude, 'longitude': node.longitude})
        nodes.sort(key=lambda x: x['node_id'])
        return nodes

    def _collect_incidents(self) -> list[dict]:
        if not self.incidents_check.isChecked():
            return []
        items = []
        for incident in self.ledger_service.list_incidents_with_location(limit=500):
            projected = project_position(incident.latitude, incident.longitude, incident.position_policy)
            if not projected:
                continue
            items.append({
                'incident_id': incident.incident_id,
                'current_status': incident.current_status,
                'position_policy': projected['display_policy'],
                'render_policy': projected['render_policy'],
                'latitude': projected['latitude'],
                'longitude': projected['longitude'],
            })
        return items

    def _refresh_detail(self) -> None:
        nodes = self._collect_nodes()
        incidents = self._collect_incidents()
        pkg = self._selected_map_package() or {}
        lines = [
            f'表示ノード数     : {len(nodes)}',
            f'表示案件数       : {len(incidents)}',
            f'地図パック       : {pkg.get("label", "-")}',
            f'選択ノード       : {self._selected_node_id}',
            f'選択案件         : {self._selected_incident_id}',
        ]
        if self._selected_incident_id:
            selected = next((item for item in self.ledger_service.list_incidents(limit=1000) if item.incident_id == self._selected_incident_id), None)
            if selected is not None:
                lines.extend([
                    '',
                    '[選択案件詳細]',
                    f'Incident ID       : {selected.incident_id}',
                    f'Category          : {selected.category}',
                    f'Status            : {selected.current_status}',
                    f'Latest Seq        : {selected.latest_seq}',
                    f'Position Policy   : {selected.position_policy}',
                    f'Lat               : {selected.latitude if selected.latitude is not None else ""}',
                    f'Lon               : {selected.longitude if selected.longitude is not None else ""}',
                ])
        self.detail.setPlainText('\n'.join(lines))

    def _send_selected_incident_waypoint(self) -> None:
        if self.send_waypoint_callback is None:
            return
        selected = next((item for item in self._collect_incidents() if item.get('incident_id') == self._selected_incident_id), None)
        if not selected:
            self.detail.append('\n[Waypoint] 選択案件がありません。')
            return
        ok = self.send_waypoint_callback(
            name=str(selected.get('incident_id', '') or 'incident'),
            description=f"{selected.get('current_status', '')} / {selected.get('position_policy', '')}",
            latitude=float(selected.get('latitude')),
            longitude=float(selected.get('longitude')),
            channel_index=int(self.waypoint_channel.value()),
            destination_id=self.waypoint_destination.text().strip() or '^all',
        )
        self.detail.append(f"\n[Waypoint] {'送信しました' if ok else '送信失敗'}")

    def _send_home_waypoint(self) -> None:
        if self.send_waypoint_callback is None or not self._home_position:
            self.detail.append('\n[Waypoint] 自局位置がありません。')
            return
        ok = self.send_waypoint_callback(
            name='HOME',
            description=str(self._home_position.get('label', 'Local device') or 'Local device'),
            latitude=float(self._home_position.get('latitude')),
            longitude=float(self._home_position.get('longitude')),
            channel_index=int(self.waypoint_channel.value()),
            destination_id=self.waypoint_destination.text().strip() or '^all',
        )
        self.detail.append(f"\n[Waypoint] {'送信しました' if ok else '送信失敗'}")


    def _attach_selected_incident(self) -> None:
        if self.attach_incident_callback is None or not self._selected_incident_id:
            self.detail.append('\n[短報] 反映できる選択案件がありません。')
            return
        self.attach_incident_callback(self._selected_incident_id)
        self.detail.append(f'\n[短報] {self._selected_incident_id} を短報へ反映しました。')

    def _push_to_map(self, force: bool = False) -> None:
        self._refresh_detail()
        if self.view is None or not self._page_ready:
            return
        nodes = self._collect_nodes()
        incidents = self._collect_incidents()
        home = self._home_position if self.home_check.isChecked() else None
        payload = {'nodes': nodes, 'incidents': incidents, 'selected_node': self._selected_node_id, 'selected_incident': self._selected_incident_id, 'home': home}
        signature = json.dumps(payload, ensure_ascii=False, sort_keys=True)
        if not force and signature == self._last_signature:
            return
        self._last_signature = signature
        self.view.page().runJavaScript(
            f"updateMap({json.dumps(nodes, ensure_ascii=False)}, {json.dumps(incidents, ensure_ascii=False)}, {json.dumps(self._selected_node_id)}, {json.dumps(self._selected_incident_id)}, {json.dumps(home, ensure_ascii=False)});"
        )


    def get_ui_state(self) -> dict:
        return {
            'show_nodes': self.nodes_check.isChecked(),
            'show_incidents': self.incidents_check.isChecked(),
            'show_home': self.home_check.isChecked(),
            'waypoint_channel': int(self.waypoint_channel.value()),
            'waypoint_destination': self.waypoint_destination.text().strip(),
            'splitter_sizes': self.splitter.sizes(),
        }

    def apply_ui_state(self, state: dict) -> None:
        if 'show_nodes' in state:
            self.nodes_check.setChecked(bool(state['show_nodes']))
        if 'show_incidents' in state:
            self.incidents_check.setChecked(bool(state['show_incidents']))
        if 'show_home' in state:
            self.home_check.setChecked(bool(state['show_home']))
        if state.get('waypoint_channel') is not None:
            self.waypoint_channel.setValue(int(state['waypoint_channel']))
        if state.get('waypoint_destination'):
            self.waypoint_destination.setText(state['waypoint_destination'])
        if state.get('splitter_sizes'):
            self.splitter.setSizes([int(x) for x in state['splitter_sizes']])
        self._refresh_detail()
        self._push_to_map(force=True)
