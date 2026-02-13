import sys
from PyQt5 import QtWidgets
from gui.slide_gui import slide_mainwindow


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    ui = slide_mainwindow()
    sys.exit(app.exec_())
