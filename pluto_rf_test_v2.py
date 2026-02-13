import sys
import os
import argparse
from PyQt5 import QtWidgets
from gui.pluto_gui_rft_v2 import pluto_mainwindow_v2

if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    ui = pluto_mainwindow_v2("gelato")
    sys.exit(app.exec_())
