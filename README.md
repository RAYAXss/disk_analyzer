# Disk Analyzer

A powerful tool to analyze disk usage and visualize file sizes in your directories.

## Features

- Real-time, progressive directory scanning (files and folders appear as they're found)
- Detailed file size analysis with color-coded sizes
- Live progress bar with item count and scan speed
- Cancel button to stop a scan in progress

## Quick start

Requires Python 3.10+.

- **Windows, no console window**: double-click `run.vbs`.
- **Windows, with console (useful for errors/debugging)**: double-click `run.bat`.
- **Linux/macOS**: `./run.sh`

Each script creates the virtual environment and installs dependencies on first run, then launches the app.

## Manual installation

### Windows
```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

### Linux/macOS
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python main.py
```

## Usage

1. Click "📂 Nouveau dossier" to select a folder for analysis
2. Watch the tree populate live and the progress bar track completion
3. Use "✕ Annuler" to stop a scan early

## Troubleshooting

- **Permission Denied**: folders you can't read are shown as empty rather than failing the scan
- **Slow scanning**: scanning a whole drive (e.g. `C:\`) walks every file on it — this is inherent to a full disk scan, not a bug; scope to a subfolder for faster results