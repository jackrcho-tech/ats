import sys
import os
from PyQt5 import QtWidgets
from gui.pluto_gui_phase_calibration_unicorn import pluto_gui_phase_calibration_unicorn

if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    ui = pluto_gui_phase_calibration_unicorn("unicorn")
    sys.exit(app.exec_())
