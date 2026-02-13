import sys
import os
import argparse
from PyQt5 import QtWidgets
from gui.jio_report_gui import jio_report_gui


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    ui = jio_report_gui()
    sys.exit(app.exec_())
