import sys
import os
import argparse
from PyQt5 import QtWidgets
from gui.pluto_gui_rft_v2_titan import pluto_mainwindow_v2_titan

if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    ui = pluto_mainwindow_v2_titan("titan")
    sys.exit(app.exec_())
