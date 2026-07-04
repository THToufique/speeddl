#!/bin/bash
# SpeedDL universal installer
# Detects your distro, sets up a virtualenv, installs SpeedDL, and wires
# up browser integration + a desktop entry.

set -e

GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo ""
echo -e "${BLUE}SpeedDL Installer${NC}"
echo ""

# --- Detect distro -----------------------------------------------------
if [ -f /etc/arch-release ]; then
    DISTRO="arch"
    PKG_CMD="sudo pacman -S --needed --noconfirm"
    PYQT_PKG="python-pyqt6"
elif [ -f /etc/debian_version ]; then
    DISTRO="debian"
    PKG_CMD="sudo apt-get install -y"
    PYQT_PKG="python3-pyqt6"
elif [ -f /etc/fedora-release ]; then
    DISTRO="fedora"
    PKG_CMD="sudo dnf install -y"
    PYQT_PKG="python3-qt6"
elif [ -f /etc/opensuse-release ]; then
    DISTRO="opensuse"
    PKG_CMD="sudo zypper install -y"
    PYQT_PKG="python3-qt6"
else
    DISTRO="unknown"
    echo -e "${YELLOW}Unknown distro - PyQt6 will be installed via pip (slower)${NC}"
fi

echo -e "${GREEN}✓${NC} Detected: $DISTRO"

# --- System dependencies (system PyQt6 avoids a slow pip build) --------
if [ "$DISTRO" != "unknown" ]; then
    echo -e "${BLUE}→${NC} Installing system dependencies..."
    case $DISTRO in
        arch)
            $PKG_CMD $PYQT_PKG python-pip 2>&1 | tail -5
            ;;
        debian)
            sudo apt-get update -qq
            $PKG_CMD $PYQT_PKG python3-venv python3-pip 2>&1 | tail -5
            ;;
        fedora|opensuse)
            $PKG_CMD $PYQT_PKG python3-pip 2>&1 | tail -5
            ;;
    esac
    USE_SYSTEM_PYQT=true
    echo -e "${GREEN}✓${NC} System PyQt6 installed"
else
    USE_SYSTEM_PYQT=false
fi

# --- Virtual environment -------------------------------------------------
VENV_DIR="$HOME/.local/share/speeddl-venv"
echo -e "${BLUE}→${NC} Creating virtual environment..."
rm -rf "$VENV_DIR"

if [ "$USE_SYSTEM_PYQT" = true ]; then
    python3 -m venv --system-site-packages "$VENV_DIR"
else
    python3 -m venv "$VENV_DIR"
fi

source "$VENV_DIR/bin/activate"

echo -e "${BLUE}→${NC} Installing Python dependencies..."
pip install --quiet --upgrade pip

if [ "$USE_SYSTEM_PYQT" = true ]; then
    # PyQt6 already comes from the system package above
    pip install --quiet requests aiohttp aiofiles humanize psutil appdirs
else
    pip install --quiet -r requirements.txt
fi

echo -e "${BLUE}→${NC} Installing SpeedDL..."
pip install --quiet -e .

# --- Launcher scripts ------------------------------------------------
echo -e "${BLUE}→${NC} Creating launchers..."
mkdir -p "$HOME/.local/bin"

cat > "$HOME/.local/bin/speeddl" << 'EOF'
#!/bin/bash
VENV_DIR="$HOME/.local/share/speeddl-venv"
if [ ! -d "$VENV_DIR" ]; then
    echo "Error: SpeedDL virtual environment not found. Run install.sh again."
    exit 1
fi
source "$VENV_DIR/bin/activate"
exec python -m speeddl.main "$@"
EOF

cat > "$HOME/.local/bin/speeddl-native-host" << 'EOF'
#!/bin/bash
# Invoked by the browser, not meant to be run by hand.
VENV_DIR="$HOME/.local/share/speeddl-venv"
source "$VENV_DIR/bin/activate"
exec python -m speeddl.browser.native_host "$@"
EOF

chmod +x "$HOME/.local/bin/speeddl" "$HOME/.local/bin/speeddl-native-host"

if [[ ":$PATH:" != *":$HOME/.local/bin:"* ]]; then
    echo -e "${YELLOW}⚠${NC} Adding ~/.local/bin to PATH"
    [ -f "$HOME/.bashrc" ] && echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
    [ -f "$HOME/.zshrc" ] && echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc
    export PATH="$HOME/.local/bin:$PATH"
fi

# --- App icon ------------------------------------------------------------
mkdir -p "$HOME/.config/speeddl"
ICON_SRC="$("$VENV_DIR/bin/python" -c "import os, speeddl; print(os.path.join(os.path.dirname(speeddl.__file__), 'resources', 'icons', 'icon256.png'))")"
cp "$ICON_SRC" "$HOME/.config/speeddl/icon.png" 2>/dev/null || true

# --- Browser integration --------------------------------------------
# The extension ID below is fixed by the "key" embedded in
# browser-extension/chrome/manifest.json, so it's stable across installs
# of that same extension (see CONTRIBUTING.md for why this matters).
echo -e "${BLUE}→${NC} Setting up browser integration..."

EXTENSION_ID="kopakjndnhhdnodckcfimiggkimkneho"

mkdir -p "$HOME/.config/google-chrome/NativeMessagingHosts" 2>/dev/null || true
mkdir -p "$HOME/.config/chromium/NativeMessagingHosts" 2>/dev/null || true

cat > "$HOME/.config/speeddl/com.speeddl.native.json" << EOF
{
  "name": "com.speeddl.native",
  "description": "SpeedDL native messaging host",
  "path": "$HOME/.local/bin/speeddl-native-host",
  "type": "stdio",
  "allowed_origins": [
    "chrome-extension://$EXTENSION_ID/"
  ]
}
EOF

ln -sf "$HOME/.config/speeddl/com.speeddl.native.json" "$HOME/.config/google-chrome/NativeMessagingHosts/com.speeddl.native.json" 2>/dev/null || true
ln -sf "$HOME/.config/speeddl/com.speeddl.native.json" "$HOME/.config/chromium/NativeMessagingHosts/com.speeddl.native.json" 2>/dev/null || true

echo -e "${GREEN}✓${NC} Browser integration configured"

# --- Desktop entry -----------------------------------------------------
echo -e "${BLUE}→${NC} Creating desktop entry..."
mkdir -p "$HOME/.local/share/applications"

cat > "$HOME/.local/share/applications/speeddl.desktop" << EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=SpeedDL
Comment=Download Manager for Linux
Exec=speeddl
Icon=$HOME/.config/speeddl/icon.png
Terminal=false
Categories=Network;FileTransfer;
Keywords=download;manager;speed;
EOF

echo -e "${GREEN}✓${NC} Desktop entry created"

echo ""
echo -e "${GREEN}Installation complete.${NC}"
echo ""
echo -e "Start SpeedDL with: ${BLUE}speeddl${NC}"
echo ""
echo "Browser integration (Chrome/Chromium):"
echo "  1. Open chrome://extensions"
echo "  2. Enable Developer mode"
echo "  3. Load unpacked → select browser-extension/chrome"
echo ""
echo -e "${YELLOW}Note:${NC} restart your terminal if the 'speeddl' command isn't found."
echo ""
