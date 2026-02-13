import sys
import os
from PyQt5 import QtWidgets
from gui.pluto_gui_phase_calibration_unicorn_jio import pluto_gui_phase_calibration_unicorn_jio

if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    ui = pluto_gui_phase_calibration_unicorn_jio()
    sys.exit(app.exec_())