"""Resolve Qt paths explicitly. Embedded qt.conf truncates prefixes at commas."""
import os
from pathlib import Path
import PySide6
qt_dir=Path(PySide6.__file__).resolve().parent
plugins=qt_dir/'plugins'
os.environ['QT_PLUGIN_PATH']=str(plugins)
os.environ['QT_QPA_PLATFORM_PLUGIN_PATH']=str(plugins/'platforms')
os.environ['QT_QPA_PLATFORM']='windows'
from PySide6.QtCore import QCoreApplication
QCoreApplication.setLibraryPaths([str(plugins)])
