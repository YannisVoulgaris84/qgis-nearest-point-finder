# Nearest Point Finder — QGIS Plugin

A QGIS plugin that finds the nearest point(s) across one or more point layers to a set of coordinates you provide, using **geodesic (real-world ellipsoidal) distance**.

---

## Features

- Select **multiple point layers** simultaneously
- Enter a **target latitude/longitude** (WGS84)
- Get the **nearest point per layer** plus the **overall nearest point** across all selected layers
- Results are **colour-coded and highlighted** on the map canvas
- Two-tab results panel:
  - 🏆 **Overall Nearest** — distance, feature ID, attributes, and coordinates of the closest point across all layers
  - 📋 **Per-Layer Results** — one nearest point entry per selected layer
- The map **re-centres** on the overall nearest point after each search
- Works with point layers in **any CRS** (automatically transforms to WGS84 for distance calculation)

---

## Installation

### From the QGIS Plugin Repository
1. Open QGIS
2. Go to **Plugins → Manage and Install Plugins**
3. Search for **Nearest Point Finder**
4. Click **Install**

### From ZIP (manual)
1. Download the latest ZIP from the [Releases](https://github.com/YannisVoulgaris84/qgis-nearest-point-finder/releases) page
2. In QGIS go to **Plugins → Manage and Install Plugins → Install from ZIP**
3. Select the downloaded ZIP and click **Install Plugin**

---

## Usage

1. Load one or more point layers in QGIS
2. Open the plugin via the toolbar button or **Vector → Nearest Point Finder**
3. Select the layers you want to search (Ctrl+click or Shift+click for multiple)
4. Enter your target **Latitude** and **Longitude** in WGS84 decimal degrees
5. Click **🔍 Find Nearest Points**
6. View results in the two tabs and see highlights on the map

---

## Requirements

- QGIS 3.0 or later
- No additional Python packages required (uses QGIS built-in libraries only)

---

## Screenshots

*(Add screenshots here after installation)*

---

## License

This plugin is released under the [GNU General Public License v2.0](LICENSE).

---

## Author

**Ioannis Voulgaris**
- Email: iovoulga@gmail.com
- GitHub: [@YannisVoulgaris84](https://github.com/YannisVoulgaris84)

---

## Changelog

### v2.0.0
- Multi-layer selection support
- Per-layer results tab
- Overall nearest tab
- Colour-coded highlights on map canvas

### v1.0.0
- Initial release
- Single layer nearest point search with geodesic distance
