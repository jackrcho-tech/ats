import sys
import os
from PyQt5 import QtWidgets
from gui.catr_rp_gui import catr_rp_gui

if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    ui = catr_rp_gui()
    sys.exit(app.exec_())
