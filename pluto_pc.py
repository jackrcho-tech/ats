import sys
import os
import argparse
from PyQt5 import QtWidgets
from gui.pluto_gui_phase_calibration import pluto_gui_phase_calibration
from gui.pluto_gui_phase_calibration_unicorn import pluto_gui_phase_calibration_unicorn

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("aim_type", 
                        choices=["iris", "gelato", "unicorn", "gelato_hoya"],
                        help="AiM type, options=[iris, gelato, unicorn, gelato_hoya]")
    args = parser.parse_args()
    aim_type = args.aim_type
    app = QtWidgets.QApplication(sys.argv)
    if aim_type == "unicorn":
        ui = pluto_gui_phase_calibration_unicorn()
    else:
        ui = pluto_gui_phase_calibration(aim_type)
    sys.exit(app.exec_())
