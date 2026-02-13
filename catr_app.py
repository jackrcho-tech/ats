import sys
import os
from PyQt5 import QtWidgets
from gui.catr_gui import catr_gui

if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    ui = catr_gui()
    sys.exit(app.exec_())
