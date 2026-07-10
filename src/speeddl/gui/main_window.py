"""
Main application window
"""
import os
import sys
import subprocess
import asyncio
from pathlib import Path

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QLabel, QLineEdit,
    QProgressBar, QMenu, QSystemTrayIcon, QMessageBox, QFileDialog,
    QStatusBar, QToolBar, QDialog
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QThread, QUrl
from PyQt6.QtGui import QAction, QIcon, QCursor, QDesktopServices

from ..core.engine import Download, DownloadEngine, DownloadStatus
from ..scheduler.queue import DownloadScheduler, ScheduleType
from ..database.manager import DatabaseManager
from ..browser.intake import read_pending_tickets
from ..utils import Config, format_size, is_valid_url, get_filename_from_url, sanitize_filename
from .dialogs import AddDownloadDialog, SettingsDialog, AboutDialog
from . import theme
from .icons import app_icon

STATUS_LABELS = {
    DownloadStatus.QUEUED: "Queued",
    DownloadStatus.DOWNLOADING: "Downloading",
    DownloadStatus.PAUSED: "Paused",
    DownloadStatus.COMPLETED: "Completed",
    DownloadStatus.FAILED: "Failed",
    DownloadStatus.CANCELLED: "Cancelled",
}


class AsyncDownloadThread(QThread):
    """Thread to run asyncio event loop"""
    def __init__(self, scheduler):
        super().__init__()
        self.scheduler = scheduler
        self.loop = None
    
    def run(self):
        """Run the asyncio event loop"""
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        self.loop.run_until_complete(self.scheduler.start())
    
    def stop(self):
        """Stop the event loop"""
        if self.loop:
            self.scheduler.stop()
            self.loop.stop()


class MainWindow(QMainWindow):
    """Main application window"""
    
    download_progress = pyqtSignal(Download)
    
    def __init__(self):
        super().__init__()
        
        self.config = Config()
        self.db = DatabaseManager()
        self.engine = DownloadEngine(max_speed=self.config.get('max_speed'))
        self.scheduler = DownloadScheduler(
            self.engine,
            max_concurrent=self.config.get('max_concurrent_downloads', 3)
        )
        self.scheduler.set_progress_callback(self._on_download_progress)
        
        self.download_rows = {}   # Map download URL to table row
        self.download_db_ids = {}  # Map download URL to its database record id
        self.async_thread = None
        
        self.apply_theme()
        self.init_ui()
        self.init_tray()
        self.start_scheduler()
        
        # Update UI periodically
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_downloads_table)
        self.update_timer.start(500)  # Update every 500ms

        # Pick up downloads captured by the browser extension
        self.intake_timer = QTimer()
        self.intake_timer.timeout.connect(self.poll_browser_intake)
        self.intake_timer.start(1000)

    def apply_theme(self):
        """Apply the Monet-derived stylesheet for the configured accent/mode"""
        seed = self.config.get('accent_color', theme.DEFAULT_SEED)
        dark_mode = self.config.get('theme', 'dark') != 'light'
        self.setStyleSheet(theme.build_stylesheet(seed, dark_mode))
    
    def init_ui(self):
        """Initialize the user interface"""
        self.setWindowTitle("SpeedDL - Download Manager")
        self.setGeometry(100, 100, 1200, 700)
        self.setWindowIcon(app_icon())
        
        # Create central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(16, 12, 16, 16)
        layout.setSpacing(12)
        
        # Toolbar
        self.create_toolbar()
        
        # URL input section
        url_layout = QHBoxLayout()
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("Paste a link to start a download\u2026")
        self.url_input.returnPressed.connect(self.quick_add_download)
        url_layout.addWidget(self.url_input)
        
        add_btn = QPushButton("Add Download")
        add_btn.setObjectName("primaryAction")
        add_btn.clicked.connect(self.show_add_dialog)
        url_layout.addWidget(add_btn)
        
        layout.addLayout(url_layout)
        
        # Downloads table
        self.downloads_table = QTableWidget()
        self.downloads_table.setColumnCount(7)
        self.downloads_table.setHorizontalHeaderLabels([
            "Filename", "Size", "Progress", "Speed", "Status", "ETA", "Actions"
        ])
        self.downloads_table.setAlternatingRowColors(True)
        self.downloads_table.verticalHeader().setVisible(False)
        self.downloads_table.setShowGrid(False)
        self.downloads_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.downloads_table.verticalHeader().setDefaultSectionSize(44)
        
        # Set column widths
        header = self.downloads_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        self.downloads_table.setColumnWidth(2, 200)
        header.setSectionResizeMode(6, QHeaderView.ResizeMode.ResizeToContents)
        
        # Enable context menu
        self.downloads_table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.downloads_table.customContextMenuRequested.connect(self.show_context_menu)
        
        layout.addWidget(self.downloads_table)
        
        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.update_status_bar()
    
    def create_toolbar(self):
        """Create application toolbar"""
        toolbar = QToolBar("Main Toolbar")
        toolbar.setMovable(False)
        toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        self.addToolBar(toolbar)
        
        # Add Download action
        add_action = QAction("+ Add", self)
        add_action.triggered.connect(self.show_add_dialog)
        toolbar.addAction(add_action)
        
        toolbar.addSeparator()
        
        # Pause All action
        pause_action = QAction("Pause All", self)
        pause_action.triggered.connect(self.pause_all_downloads)
        toolbar.addAction(pause_action)
        
        # Resume All action
        resume_action = QAction("Resume All", self)
        resume_action.triggered.connect(self.resume_all_downloads)
        toolbar.addAction(resume_action)
        
        toolbar.addSeparator()
        
        # Settings action
        settings_action = QAction("Settings", self)
        settings_action.triggered.connect(self.show_settings)
        toolbar.addAction(settings_action)
        
        # About action
        about_action = QAction("About", self)
        about_action.triggered.connect(self.show_about)
        toolbar.addAction(about_action)
    
    def init_tray(self):
        """Initialize system tray icon"""
        self.tray_icon = QSystemTrayIcon(self)
        self.tray_icon.setIcon(app_icon())
        self.tray_icon.setToolTip("SpeedDL")
        
        tray_menu = QMenu()
        show_action = tray_menu.addAction("Show")
        show_action.triggered.connect(self.show)
        
        quit_action = tray_menu.addAction("Quit")
        quit_action.triggered.connect(self.quit_application)
        
        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.activated.connect(self.tray_icon_activated)
        
        if self.config.get('minimize_to_tray'):
            self.tray_icon.show()
    
    def tray_icon_activated(self, reason):
        """Handle tray icon activation"""
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            if self.isVisible():
                self.hide()
            else:
                self.show()
                self.activateWindow()
    
    def start_scheduler(self):
        """Start the download scheduler in background thread"""
        self.async_thread = AsyncDownloadThread(self.scheduler)
        self.async_thread.start()
    
    def _on_download_progress(self, download: Download):
        """Handle download progress updates"""
        self.download_progress.emit(download)

        db_id = self.download_db_ids.get(download.url)
        if db_id is None:
            return

        if download.status == DownloadStatus.COMPLETED:
            self.db.update_download_status(db_id, 'completed', download.downloaded_size)
        elif download.status == DownloadStatus.FAILED:
            self.db.update_download_status(db_id, 'failed', download.downloaded_size,
                                            download.error_message)
        elif download.status in (DownloadStatus.DOWNLOADING, DownloadStatus.PAUSED,
                                  DownloadStatus.QUEUED):
            self.db.update_download_status(
                db_id, download.status.value, download.downloaded_size
            )

    def _make_download(self, url: str, filepath: str, num_connections: int) -> Download:
        """Build a Download with the configured default headers applied"""
        download = Download(url, filepath, num_connections=num_connections)
        # Many hosts/CDNs reject requests that look like a bot; presenting
        # as a normal browser avoids spurious failures on otherwise-valid links
        download.headers['User-Agent'] = self.config.get(
            'user_agent',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36'
        )
        return download

    def poll_browser_intake(self):
        """Pull in any downloads captured by the browser extension"""
        tickets = read_pending_tickets()
        for ticket in tickets:
            url = ticket.get('url')
            if not url or not is_valid_url(url):
                continue

            filename = ticket.get('filename') or get_filename_from_url(url)
            filename = sanitize_filename(filename)
            download_path = self.config.get_download_path()
            filepath = str(download_path / filename)

            download = self._make_download(url, filepath, self.config.get('num_connections', 8))
            if ticket.get('referrer'):
                download.headers['Referer'] = ticket['referrer']
            if ticket.get('user_agent'):
                # The browser's own User-Agent is more authentic than our default
                download.headers['User-Agent'] = ticket['user_agent']

            self.scheduler.add_download(download, ScheduleType.IMMEDIATE)
            self.add_download_to_table(download)

            db_id = self.db.add_download(url, filepath, filename)
            self.download_db_ids[url] = db_id

        if tickets and self.config.get('minimize_to_tray'):
            self.show()
            self.activateWindow()
    
    def quick_add_download(self):
        """Quick add download from URL input"""
        url = self.url_input.text().strip()
        
        if not url:
            return
        
        if not is_valid_url(url):
            QMessageBox.warning(self, "Invalid URL", "Please enter a valid URL")
            return
        
        filename = get_filename_from_url(url)
        filename = sanitize_filename(filename)
        download_path = self.config.get_download_path()
        filepath = str(download_path / filename)
        
        download = self._make_download(url, filepath, self.config.get('num_connections', 8))
        self.scheduler.add_download(download, ScheduleType.IMMEDIATE)
        
        self.add_download_to_table(download)
        self.url_input.clear()
        
        # Add to database
        db_id = self.db.add_download(url, filepath, filename)
        self.download_db_ids[url] = db_id
    
    def show_add_dialog(self):
        """Show add download dialog"""
        dialog = AddDownloadDialog(self, self.config)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            url, filepath, num_connections = dialog.get_values()
            
            download = self._make_download(url, filepath, num_connections)
            self.scheduler.add_download(download, ScheduleType.IMMEDIATE)
            
            self.add_download_to_table(download)
            
            # Add to database
            filename = Path(filepath).name
            db_id = self.db.add_download(url, filepath, filename)
            self.download_db_ids[url] = db_id
    
    def add_download_to_table(self, download: Download):
        """Add download to the table"""
        row = self.downloads_table.rowCount()
        self.downloads_table.insertRow(row)
        
        # Filename
        self.downloads_table.setItem(row, 0, QTableWidgetItem(download.filename))
        
        # Size
        size_item = QTableWidgetItem(format_size(download.total_size))
        self.downloads_table.setItem(row, 1, size_item)
        
        # Progress bar
        progress_bar = QProgressBar()
        progress_bar.setValue(0)
        self.downloads_table.setCellWidget(row, 2, progress_bar)
        
        # Speed
        self.downloads_table.setItem(row, 3, QTableWidgetItem("0 B/s"))
        
        # Status
        status_item = QTableWidgetItem(STATUS_LABELS[download.status])
        self.downloads_table.setItem(row, 4, status_item)
        
        # ETA
        self.downloads_table.setItem(row, 5, QTableWidgetItem("Calculating..."))
        
        # Actions
        actions_widget = QWidget()
        actions_layout = QHBoxLayout(actions_widget)
        actions_layout.setContentsMargins(4, 2, 4, 2)
        actions_layout.setSpacing(6)
        
        pause_btn = QPushButton("Pause")
        pause_btn.clicked.connect(lambda: self.toggle_pause_download(download))
        actions_layout.addWidget(pause_btn)
        
        cancel_btn = QPushButton("Cancel")
        cancel_btn.setObjectName("destructive")
        cancel_btn.clicked.connect(lambda: self.cancel_download(download))
        actions_layout.addWidget(cancel_btn)
        
        self.downloads_table.setCellWidget(row, 6, actions_widget)
        
        self.download_rows[download.url] = row
    
    def update_downloads_table(self):
        """Update downloads table with current progress"""
        all_tracked = (
            list(self.scheduler.active_downloads)
            + list(self.scheduler.paused_downloads)
            + list(self.scheduler.queue)
            + list(self.scheduler.completed_downloads)
        )

        for sd in all_tracked:
            download = sd.download
            if download.url not in self.download_rows:
                continue

            row = self.download_rows[download.url]

            # Update size
            if download.total_size > 0:
                size_text = format_size(download.total_size)
                self.downloads_table.item(row, 1).setText(size_text)

            # Update progress bar
            progress_bar = self.downloads_table.cellWidget(row, 2)
            if progress_bar:
                progress_bar.setValue(int(download.progress))

            # Update speed
            self.downloads_table.item(row, 3).setText(download.get_speed_human())

            # Update status (with a Monet-tinted color for quick scanning)
            status_item = self.downloads_table.item(row, 4)
            status_item.setText(STATUS_LABELS.get(download.status, download.status.value))
            if download.status == DownloadStatus.FAILED and download.error_message:
                status_item.setToolTip(download.error_message)
            else:
                status_item.setToolTip("")

            # Update ETA
            if download.status == DownloadStatus.DOWNLOADING:
                self.downloads_table.item(row, 5).setText(download.get_eta())
            elif download.status == DownloadStatus.COMPLETED:
                self.downloads_table.item(row, 5).setText("Done")
            else:
                self.downloads_table.item(row, 5).setText("-")

            # Keep the pause/resume button label in sync with real state
            actions_widget = self.downloads_table.cellWidget(row, 6)
            if actions_widget:
                pause_btn = actions_widget.findChild(QPushButton)
                if pause_btn and pause_btn.objectName() != "destructive":
                    if download.status == DownloadStatus.PAUSED:
                        pause_btn.setText("Resume")
                    elif download.status in (DownloadStatus.COMPLETED, DownloadStatus.FAILED,
                                              DownloadStatus.CANCELLED):
                        pause_btn.setEnabled(False)
                    else:
                        pause_btn.setText("Pause")

        self.update_status_bar()
    
    def show_context_menu(self, position):
        """Show context menu for download"""
        row = self.downloads_table.rowAt(position.y())
        if row < 0:
            return

        download = self._download_for_row(row)
        if download is None:
            return
        
        menu = QMenu()
        
        open_action = menu.addAction("Open File")
        open_folder_action = menu.addAction("Open Folder")
        menu.addSeparator()
        remove_action = menu.addAction("Remove from List")
        delete_action = menu.addAction("Delete File")
        
        action = menu.exec(QCursor.pos())

        if action == open_action:
            self.open_download_file(download)
        elif action == open_folder_action:
            self.open_download_folder(download)
        elif action == remove_action:
            self.remove_download_from_list(download)
        elif action == delete_action:
            self.delete_download_file(download)

    def _download_for_row(self, row):
        for url, r in self.download_rows.items():
            if r == row:
                for sd in (self.scheduler.active_downloads + self.scheduler.paused_downloads
                           + self.scheduler.queue + self.scheduler.completed_downloads):
                    if sd.download.url == url:
                        return sd.download
        return None

    def open_download_file(self, download: Download):
        if os.path.exists(download.filepath):
            QDesktopServices.openUrl(QUrl.fromLocalFile(download.filepath))
        else:
            QMessageBox.warning(self, "File Not Found",
                                 "This file doesn't exist on disk yet.")

    def open_download_folder(self, download: Download):
        folder = os.path.dirname(download.filepath)
        if os.path.isdir(folder):
            QDesktopServices.openUrl(QUrl.fromLocalFile(folder))
        else:
            QMessageBox.warning(self, "Folder Not Found",
                                 "The destination folder doesn't exist.")

    def remove_download_from_list(self, download: Download):
        self.scheduler.remove_download(download)
        row = self.download_rows.pop(download.url, None)
        if row is not None:
            self.downloads_table.removeRow(row)
            self._reindex_rows_after_removal(row)

    def delete_download_file(self, download: Download):
        reply = QMessageBox.question(
            self, "Delete File",
            f"Permanently delete \"{download.filename}\" from disk?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        try:
            if os.path.exists(download.filepath):
                os.remove(download.filepath)
        except OSError as e:
            QMessageBox.warning(self, "Delete Failed", str(e))
            return

        self.remove_download_from_list(download)

    def _reindex_rows_after_removal(self, removed_row):
        """Shift cached row indices down after a row is removed"""
        for url, row in list(self.download_rows.items()):
            if row > removed_row:
                self.download_rows[url] = row - 1
    
    def toggle_pause_download(self, download: Download):
        """Pause a running download, or resume a paused one"""
        if download.status == DownloadStatus.PAUSED:
            self.scheduler.resume_download(download)
        elif download.status == DownloadStatus.DOWNLOADING:
            self.engine.pause_download(download)
    
    def cancel_download(self, download: Download):
        """Cancel a specific download"""
        self.engine.cancel_download(download)
        self.scheduler.remove_download(download)
    
    def pause_all_downloads(self):
        """Pause all active downloads"""
        self.scheduler.pause_all()
    
    def resume_all_downloads(self):
        """Resume all paused downloads"""
        self.scheduler.resume_all()
    
    def show_settings(self):
        """Show settings dialog"""
        dialog = SettingsDialog(self, self.config)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            # Reload config and apply changes
            self.config = Config()
            self.engine.max_speed = self.config.get('max_speed')
            self.scheduler.max_concurrent = self.config.get('max_concurrent_downloads', 3)
            self.apply_theme()
    
    def show_about(self):
        """Show about dialog"""
        dialog = AboutDialog(self)
        dialog.exec()
    
    def update_status_bar(self):
        """Update status bar with queue info"""
        status = self.scheduler.get_queue_status()
        text = (
            f"Active: {status['active']} | Queued: {status['queued']} | "
            f"Paused: {status['paused']} | Completed: {status['completed']}"
        )
        self.status_bar.showMessage(text)
    
    def closeEvent(self, event):
        """Handle window close event"""
        if self.config.get('minimize_to_tray'):
            event.ignore()
            self.hide()
        else:
            reply = QMessageBox.question(
                self, 'Exit',
                'Are you sure you want to exit? Active downloads will be paused.',
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            
            if reply == QMessageBox.StandardButton.Yes:
                self.quit_application()
            else:
                event.ignore()
    
    def quit_application(self):
        """Quit the application"""
        # Stop scheduler
        if self.async_thread:
            self.async_thread.stop()
            self.async_thread.wait()
        
        # Close database
        self.db.close()
        
        # Quit
        sys.exit(0)
