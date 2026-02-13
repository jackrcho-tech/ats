
import sys
import os
from PyQt5 import QtWidgets
from gui.udc_gui import udc_gui


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    ui = udc_gui()
    sys.exit(app.exec_())