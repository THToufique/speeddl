"""
Dialog windows for the application
"""
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QFileDialog, QSpinBox, QCheckBox, QComboBox,
    QTabWidget, QWidget, QGroupBox, QFormLayout, QTextBrowser
)
from PyQt6.QtCore import Qt
from pathlib import Path

from ..utils import Config, is_valid_url
from . import theme
from .icons import app_icon


class AddDownloadDialog(QDialog):
    """Dialog for adding a new download"""
    
    def __init__(self, parent=None, config=None):
        super().__init__(parent)
        self.config = config or Config()
        self.init_ui()
    
    def init_ui(self):
        """Initialize the user interface"""
        self.setWindowTitle("Add Download")
        self.setModal(True)
        self.resize(600, 250)
        
        layout = QVBoxLayout(self)
        
        # URL input
        url_layout = QHBoxLayout()
        url_layout.addWidget(QLabel("URL:"))
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("https://example.com/file.zip")
        url_layout.addWidget(self.url_input)
        layout.addLayout(url_layout)
        
        # Save to input
        save_layout = QHBoxLayout()
        save_layout.addWidget(QLabel("Save to:"))
        self.save_input = QLineEdit()
        self.save_input.setText(str(self.config.get_download_path()))
        save_layout.addWidget(self.save_input)
        
        browse_btn = QPushButton("Browse...")
        browse_btn.clicked.connect(self.browse_directory)
        save_layout.addWidget(browse_btn)
        layout.addLayout(save_layout)
        
        # Filename input
        filename_layout = QHBoxLayout()
        filename_layout.addWidget(QLabel("Filename:"))
        self.filename_input = QLineEdit()
        self.filename_input.setPlaceholderText("Leave empty to auto-detect")
        filename_layout.addWidget(self.filename_input)
        layout.addLayout(filename_layout)
        
        # Number of connections
        conn_layout = QHBoxLayout()
        conn_layout.addWidget(QLabel("Connections:"))
        self.connections_spin = QSpinBox()
        self.connections_spin.setMinimum(1)
        self.connections_spin.setMaximum(32)
        self.connections_spin.setValue(self.config.get('num_connections', 8))
        conn_layout.addWidget(self.connections_spin)
        conn_layout.addStretch()
        layout.addLayout(conn_layout)
        
        # Start download checkbox
        self.start_checkbox = QCheckBox("Start download immediately")
        self.start_checkbox.setChecked(True)
        layout.addWidget(self.start_checkbox)
        
        # Buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        ok_btn = QPushButton("OK")
        ok_btn.setObjectName("primaryAction")
        ok_btn.clicked.connect(self.accept_download)
        button_layout.addWidget(ok_btn)
        
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(cancel_btn)
        
        layout.addLayout(button_layout)
    
    def browse_directory(self):
        """Browse for save directory"""
        directory = QFileDialog.getExistingDirectory(
            self, "Select Download Directory",
            self.save_input.text()
        )
        if directory:
            self.save_input.setText(directory)
    
    def accept_download(self):
        """Validate and accept the download"""
        url = self.url_input.text().strip()
        
        if not url:
            return
        
        if not is_valid_url(url):
            # Show error
            return
        
        self.accept()
    
    def get_values(self):
        """Get dialog values"""
        url = self.url_input.text().strip()
        save_dir = self.save_input.text()
        filename = self.filename_input.text().strip()
        
        if not filename:
            from ..utils import get_filename_from_url, sanitize_filename
            filename = sanitize_filename(get_filename_from_url(url))
        
        filepath = str(Path(save_dir) / filename)
        connections = self.connections_spin.value()
        
        return url, filepath, connections


class SettingsDialog(QDialog):
    """Settings dialog"""
    
    def __init__(self, parent=None, config=None):
        super().__init__(parent)
        self.config = config or Config()
        self.init_ui()
        self.load_settings()
    
    def init_ui(self):
        """Initialize the user interface"""
        self.setWindowTitle("Settings")
        self.setModal(True)
        self.resize(600, 500)
        
        layout = QVBoxLayout(self)
        
        # Tab widget
        tabs = QTabWidget()
        
        # General tab
        general_tab = QWidget()
        general_layout = QVBoxLayout(general_tab)
        
        general_group = QGroupBox("General Settings")
        general_form = QFormLayout(general_group)
        
        self.download_path_input = QLineEdit()
        browse_btn = QPushButton("Browse...")
        browse_btn.clicked.connect(self.browse_download_path)
        path_layout = QHBoxLayout()
        path_layout.addWidget(self.download_path_input)
        path_layout.addWidget(browse_btn)
        general_form.addRow("Download Path:", path_layout)
        
        self.connections_spin = QSpinBox()
        self.connections_spin.setMinimum(1)
        self.connections_spin.setMaximum(32)
        general_form.addRow("Default Connections:", self.connections_spin)
        
        self.concurrent_spin = QSpinBox()
        self.concurrent_spin.setMinimum(1)
        self.concurrent_spin.setMaximum(10)
        general_form.addRow("Max Concurrent Downloads:", self.concurrent_spin)
        
        general_layout.addWidget(general_group)
        
        # Behavior group
        behavior_group = QGroupBox("Behavior")
        behavior_layout = QVBoxLayout(behavior_group)
        
        self.auto_start_check = QCheckBox("Auto-start downloads")
        behavior_layout.addWidget(self.auto_start_check)
        
        self.minimize_tray_check = QCheckBox("Minimize to system tray")
        behavior_layout.addWidget(self.minimize_tray_check)
        
        self.notifications_check = QCheckBox("Show notifications")
        behavior_layout.addWidget(self.notifications_check)
        
        self.auto_categorize_check = QCheckBox("Auto-categorize downloads")
        behavior_layout.addWidget(self.auto_categorize_check)
        
        general_layout.addWidget(behavior_group)
        general_layout.addStretch()
        
        tabs.addTab(general_tab, "General")
        
        # Network tab
        network_tab = QWidget()
        network_layout = QVBoxLayout(network_tab)
        
        network_group = QGroupBox("Network Settings")
        network_form = QFormLayout(network_group)
        
        self.max_speed_spin = QSpinBox()
        self.max_speed_spin.setMinimum(0)
        self.max_speed_spin.setMaximum(100000)
        self.max_speed_spin.setSuffix(" KB/s")
        self.max_speed_spin.setSpecialValueText("Unlimited")
        network_form.addRow("Max Speed:", self.max_speed_spin)
        
        self.timeout_spin = QSpinBox()
        self.timeout_spin.setMinimum(10)
        self.timeout_spin.setMaximum(300)
        self.timeout_spin.setSuffix(" seconds")
        network_form.addRow("Connection Timeout:", self.timeout_spin)
        
        self.user_agent_input = QLineEdit()
        network_form.addRow("User Agent:", self.user_agent_input)
        
        network_layout.addWidget(network_group)
        network_layout.addStretch()
        
        tabs.addTab(network_tab, "Network")
        
        # Appearance tab
        appearance_tab = QWidget()
        appearance_layout = QVBoxLayout(appearance_tab)
        
        appearance_group = QGroupBox("Appearance")
        appearance_form = QFormLayout(appearance_group)
        
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["Dark", "Light"])
        appearance_form.addRow("Theme:", self.theme_combo)

        self.accent_combo = QComboBox()
        for name in theme.PRESET_SEEDS:
            self.accent_combo.addItem(name)
        appearance_form.addRow("Accent Color (Monet):", self.accent_combo)
        
        appearance_layout.addWidget(appearance_group)
        appearance_layout.addStretch()
        
        tabs.addTab(appearance_tab, "Appearance")
        
        layout.addWidget(tabs)
        
        # Buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        reset_btn = QPushButton("Reset to Defaults")
        reset_btn.clicked.connect(self.reset_settings)
        button_layout.addWidget(reset_btn)
        
        ok_btn = QPushButton("OK")
        ok_btn.setObjectName("primaryAction")
        ok_btn.clicked.connect(self.save_settings)
        button_layout.addWidget(ok_btn)
        
        cancel_btn = QPushButton("Cancel")
        cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(cancel_btn)
        
        layout.addLayout(button_layout)
    
    def browse_download_path(self):
        """Browse for download directory"""
        directory = QFileDialog.getExistingDirectory(
            self, "Select Download Directory",
            self.download_path_input.text()
        )
        if directory:
            self.download_path_input.setText(directory)
    
    def load_settings(self):
        """Load current settings"""
        self.download_path_input.setText(str(self.config.get_download_path()))
        self.connections_spin.setValue(self.config.get('num_connections', 8))
        self.concurrent_spin.setValue(self.config.get('max_concurrent_downloads', 3))
        self.auto_start_check.setChecked(self.config.get('auto_start_downloads', True))
        self.minimize_tray_check.setChecked(self.config.get('minimize_to_tray', True))
        self.notifications_check.setChecked(self.config.get('show_notifications', True))
        self.auto_categorize_check.setChecked(self.config.get('auto_categorize', True))
        
        max_speed = self.config.get('max_speed')
        if max_speed:
            self.max_speed_spin.setValue(max_speed // 1024)
        else:
            self.max_speed_spin.setValue(0)
        
        self.timeout_spin.setValue(self.config.get('timeout', 30))
        self.user_agent_input.setText(self.config.get('user_agent', 'SpeedDL/1.0'))
        
        theme_name = self.config.get('theme', 'dark')
        self.theme_combo.setCurrentIndex(0 if theme_name != 'light' else 1)

        accent = self.config.get('accent_color', theme.DEFAULT_SEED)
        accent_name = next(
            (name for name, hex_value in theme.PRESET_SEEDS.items() if hex_value == accent),
            "Amethyst"
        )
        self.accent_combo.setCurrentText(accent_name)
    
    def save_settings(self):
        """Save settings"""
        self.config.set('download_path', self.download_path_input.text())
        self.config.set('num_connections', self.connections_spin.value())
        self.config.set('max_concurrent_downloads', self.concurrent_spin.value())
        self.config.set('auto_start_downloads', self.auto_start_check.isChecked())
        self.config.set('minimize_to_tray', self.minimize_tray_check.isChecked())
        self.config.set('show_notifications', self.notifications_check.isChecked())
        self.config.set('auto_categorize', self.auto_categorize_check.isChecked())
        
        max_speed = self.max_speed_spin.value()
        self.config.set('max_speed', max_speed * 1024 if max_speed > 0 else None)
        
        self.config.set('timeout', self.timeout_spin.value())
        self.config.set('user_agent', self.user_agent_input.text())
        
        self.config.set('theme', 'dark' if self.theme_combo.currentIndex() == 0 else 'light')
        self.config.set('accent_color', theme.PRESET_SEEDS[self.accent_combo.currentText()])
        
        self.accept()
    
    def reset_settings(self):
        """Reset settings to defaults"""
        self.config.reset()
        self.load_settings()


class AboutDialog(QDialog):
    """About dialog"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()
    
    def init_ui(self):
        """Initialize the user interface"""
        self.setWindowTitle("About SpeedDL")
        self.setModal(True)
        self.resize(500, 400)
        
        layout = QVBoxLayout(self)

        icon_label = QLabel()
        icon_label.setPixmap(app_icon().pixmap(96, 96))
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(icon_label)
        
        # Title
        title = QLabel("<h1>SpeedDL</h1>")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        
        # Version
        version = QLabel("<h3>Version 1.1.0</h3>")
        version.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(version)
        
        # Description
        description = QTextBrowser()
        description.setOpenExternalLinks(True)
        description.setHtml("""
            <p style="text-align: center;">
                A powerful download manager for Linux with multi-threaded downloads,
                browser integration, and scheduling features.
            </p>
            <br>
            <p style="text-align: center;">
                <b>Features:</b><br>
                • Multi-threaded downloads<br>
                • Pause and resume support<br>
                • Browser integration<br>
                • Download scheduling<br>
                • Speed limiting<br>
                • System tray integration
            </p>
            <br>
            <p style="text-align: center;">
                <b>License:</b> MIT<br>
                <b>Website:</b> <a href="https://github.com/THToufique/speeddl">
                    https://github.com/THToufique/speeddl
                </a>
            </p>
        """)
        layout.addWidget(description)
        
        # Close button
        close_btn = QPushButton("Close")
        close_btn.setObjectName("primaryAction")
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn)
