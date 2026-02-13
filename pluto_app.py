import sys
import os
from PyQt5 import QtWidgets
from gui.pluto_gui import pluto_mainwindow

class mainwindow_customized(QtWidgets.QMainWindow):
    def closeEvent(self, event):
        try:
            os._exit(0) 
        except:
            pass


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    MainWindow = mainwindow_customized()
    ui = pluto_mainwindow(MainWindow, app)
    sys.exit(app.exec_())