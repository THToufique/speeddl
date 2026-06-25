#!/usr/bin/env python3
"""
SpeedDL - Download Manager for Linux
Main application entry point
"""
import sys
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt

from speeddl.gui import MainWindow
from speeddl.browser.intake import write_pid_file, clear_pid_file


def main():
    """Main application entry point"""
    # Enable High DPI scaling
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setApplicationName("SpeedDL")
    app.setOrganizationName("SpeedDL")

    # Mark this process as the running instance so the browser extension's
    # native host knows it can hand off downloads instead of relaunching us
    write_pid_file()
    app.aboutToQuit.connect(clear_pid_file)

    # Create and show main window
    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
