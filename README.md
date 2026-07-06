# SpeedDL - Download Manager for Linux

A powerful, feature-rich download manager for Linux inspired by Internet Download Manager (IDM). SpeedDL provides multi-threaded downloads, browser integration, scheduling, and a Material You / Monet-styled Qt interface.

## Features

- **Multi-threaded Downloads**: Split files into chunks for faster downloads
- **Pause and Resume**: Resume interrupted downloads without losing progress
- **Browser Integration**: Capture downloads from Chrome/Chromium and send them straight to SpeedDL
- **Download Queue**: Organize and prioritize your downloads
- **Scheduler**: Schedule downloads for specific times
- **Speed Limiting**: Control bandwidth usage
- **File Organization**: Auto-categorize downloads by file type
- **System Tray Integration**: Minimize to tray and get notifications
- **Download History**: Track all your downloads in a searchable database
- **Monet Theming**: Pick an accent color and the whole UI's tonal palette (surfaces, buttons, progress bars) regenerates around it, the same way Android's dynamic color engine works

## Requirements

- Python 3.8 or higher
- Linux (tested on Ubuntu, Fedora, Arch, Debian)
- Qt6 libraries

## Installation

```bash
git clone https://github.com/THToufique/speeddl.git
cd speeddl
./install.sh
```

The script will:
- Detect your Linux distribution
- Install required system dependencies
- Set up a virtual environment (using system PyQt6 when available, for a much faster install)
- Configure browser integration
- Create a desktop entry

Supported distributions: **Arch Linux**, **Ubuntu/Debian**, **Fedora**, **openSUSE**, and most other Linux distros via a pip fallback.

### Manual Installation

```bash
cd speeddl

# Option 1: Using pipx (Arch Linux)
sudo pacman -S python-pipx
pipx install -e .

# Option 2: Using a virtual environment
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pip install -e .

# Option 3: User install
pip install --user -r requirements.txt
pip install --user -e .
```

## Usage

Start SpeedDL from a terminal:

```bash
speeddl
```

Or launch it from your application menu after installation.

## Browser Integration

### Chrome/Chromium
1. Navigate to `chrome://extensions`
2. Enable "Developer mode"
3. Click "Load unpacked"
4. Select the `browser-extension/chrome` directory

Once loaded, right-click any link, video, or audio element and choose **"Download with SpeedDL"**, or open the extension popup to paste a URL directly. The extension talks to SpeedDL through a native messaging host installed by `install.sh`; if SpeedDL isn't already running, the extension starts it automatically.

Firefox support isn't shipped yet — tracked as a future addition.

## Configuration

Settings are stored in `~/.config/speeddl/config.json`. You can configure:

- Default download directory
- Number of connections per download
- Speed limits
- Max concurrent downloads
- Theme mode and Monet accent color
- Auto-categorize behavior

## Development

### Project Structure

```
speeddl/
├── src/
│   └── speeddl/
│       ├── core/          # Download engine
│       ├── gui/           # Qt interface + Monet theming
│       ├── database/      # SQLite operations
│       ├── scheduler/     # Download scheduling
│       ├── browser/       # Native messaging host + browser intake queue
│       ├── utils/         # Helper functions
│       └── resources/     # Bundled icons
├── browser-extension/
│   └── chrome/            # Chrome/Chromium extension
└── install.sh              # Universal installer
```

### Running Tests

```bash
pytest tests/
```

## License

MIT License - see LICENSE file for details

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request. See CONTRIBUTING.md for guidelines.

## Support

If you encounter any issues or have questions, please open an issue on GitHub.
