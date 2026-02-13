import sys
import os
import argparse
from PyQt5 import QtWidgets
from gui.aem_gui_phase_calibration import aem_gui_phase_calibration
from gui.pluto_gui_phase_calibration_unicorn import pluto_gui_phase_calibration_unicorn

if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    ui = aem_gui_phase_calibration()
    sys.exit(app.exec_())
