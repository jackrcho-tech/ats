import sys
import os
import argparse
from PyQt5 import QtWidgets
from gui.pluto_gui_phase_calibration import pluto_gui_phase_calibration


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    ui = pluto_gui_phase_calibration()
    sys.exit(app.exec_())
