# SpeedDL Quick Start Guide

## Installation

### Prerequisites

Make sure you have Python 3.8+ installed:

```bash
python3 --version
```

### Install from source

1. Clone the repository:
```bash
cd speeddl
```

2. Run the installation script:
```bash
./install.sh
```

Or manually install:
```bash
pip install -r requirements.txt
pip install .
```

## Usage

### Starting SpeedDL

```bash
speeddl
```

Or if not in PATH:
```bash
python3 src/speeddl/main.py
```

### Adding Downloads

1. **Quick Add**: Paste a URL in the input field and click "Add Download"
2. **Advanced Add**: Click "Add" in the toolbar for more options:
   - Custom filename
   - Save location
   - Number of connections
   - Schedule download

### Browser Integration

#### Chrome/Chromium

1. Open `chrome://extensions`
2. Enable "Developer mode" (toggle in top right)
3. Click "Load unpacked"
4. Navigate to `browser-extension/chrome/` and select it
5. Right-click any link → "Download with SpeedDL"

Firefox isn't supported yet.

### Configuration

Settings are stored in `~/.config/speeddl/config.json`

You can modify:
- Default download directory
- Number of connections per download
- Speed limits
- Concurrent downloads
- Theme mode and Monet accent color

### Tips

1. **Faster Downloads**: Increase the number of connections (8-16 works well for most servers)
2. **Resume Support**: Not all servers support resume - the app will auto-detect
3. **Queue Management**: Downloads are automatically queued when max concurrent limit is reached
4. **System Tray**: Enable "Minimize to tray" in settings to keep SpeedDL running in background

## Troubleshooting

### GUI doesn't start

Make sure Qt6 libraries are installed:
```bash
# Ubuntu/Debian
sudo apt install python3-pyqt6 libqt6core6

# Fedora
sudo dnf install python3-qt6

# Arch
sudo pacman -S python-pyqt6
```

### Browser extension not working

1. Make sure SpeedDL is running
2. Check that native messaging host is installed:
   ```bash
   ls ~/.config/google-chrome/NativeMessagingHosts/
   ```
3. Reinstall with `./install.sh`

### Permission denied on install.sh

```bash
chmod +x install.sh
./install.sh
```

### Downloads not starting

1. Check internet connection
2. Verify the URL is accessible
3. Some servers may block download managers - try with fewer connections

## Uninstall

```bash
pip uninstall speeddl
rm -rf ~/.config/speeddl
rm -rf ~/.local/share/speeddl
```

## Getting Help

- Read the full README.md
- Check CONTRIBUTING.md for development setup
- Open an issue on GitHub for bugs or feature requests

Enjoy faster downloads with SpeedDL!
