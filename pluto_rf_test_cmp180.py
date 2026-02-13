import sys
import os
import argparse
from PyQt5 import QtWidgets
from gui.pluto_gui_engineer import pluto_mainwindow_engineer

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("aim_type", 
                        choices=["iris", "gelato"],
                        help="AiM type, options=[iris, gelato]")
    args = parser.parse_args()
    aim_type = args.aim_type

    app = QtWidgets.QApplication(sys.argv)
    ui = pluto_mainwindow_engineer(aim_type, "cmp180")
    sys.exit(app.exec_())
