# -*- coding: utf-8 -*-
import os
import time
import datetime
import math
import typing
import platform
import csv
from PyQt5 import QtCore, QtGui, QtWidgets
from PyQt5.QtGui import QIntValidator, QDoubleValidator
from PyQt5.QtCore import QObject, QThread, pyqtSignal
from logic.slide_core import slide_core
from gui.gui_template import message_dialog


class mainwindow_customized(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()

    def closeEvent(self, event):
        reply = QtWidgets.QMessageBox.question(
            self,
            'Confirm Close',
            'Are you sure you want to close the application?',
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
            QtWidgets.QMessageBox.No
        )
        if reply == QtWidgets.QMessageBox.Yes:
            dialog = message_dialog("Close", "Closing...", "blue", self)
            self._slide_core.slide_close()
            dialog.close()
            event.accept()
        else:
            event.ignore()

_slide_config = [{"x": 0, "y": 30},
                     {"x": -30, "y": 0},
                     {"x": 0, "y": -30},
                     {"x": 30, "y": 0},
                     {"x": 0, "y": 0}]

class slide_mainwindow(mainwindow_customized):
    def __init__(self):
        super().__init__()
        self._slide_core = slide_core()
        self._slide_core.slide_open()
        self.setup_ui()
        self.setup_control()
        self.show()

    def setup_ui(self):
        self.width = 640
        self.height = 480
        self.font = QtGui.QFont()
        self.font.setFamily("Century Gothic")
        self.font.setBold(True)
        self.font.setItalic(False)
        self.font.setWeight(75)
        self.font.setPixelSize(14)
        self.setObjectName("mainwindow")
        self.setFixedWidth(self.width)
        self.setFixedHeight(self.height)
        self.setStyleSheet("background-color : #E6E6E6;")
        self.font.setPixelSize(18)

        self.BTN_0 = QtWidgets.QPushButton('0', self)
        self.BTN_0.setGeometry(300, 200, 80, 40)
        self.BTN_0.setFont(self.font)
        self.BTN_0.setObjectName("BTN_0")

        self.BTN_LEFT = QtWidgets.QPushButton('LEFT', self)
        self.BTN_LEFT.setGeometry(200, 200, 80, 40)
        self.BTN_LEFT.setFont(self.font)
        self.BTN_LEFT.setObjectName("BTN_LEFT")

        self.BTN_RIGHT = QtWidgets.QPushButton('RIGHT', self)
        self.BTN_RIGHT.setGeometry(400, 200, 80, 40)
        self.BTN_RIGHT.setFont(self.font)
        self.BTN_RIGHT.setObjectName("BTN_RIGHT")

        self.BTN_FRONT = QtWidgets.QPushButton('FRONT', self)
        self.BTN_FRONT.setGeometry(300, 300, 80, 40)
        self.BTN_FRONT.setFont(self.font)
        self.BTN_FRONT.setObjectName("BTN_FRONT")

        self.BTN_BACK = QtWidgets.QPushButton('BACK', self)
        self.BTN_BACK.setGeometry(300, 100, 80, 40)
        self.BTN_BACK.setFont(self.font)
        self.BTN_BACK.setObjectName("BTN_BACK")

    def setup_control(self):
        self.BTN_0.clicked.connect(self.btn_0)
        self.BTN_LEFT.clicked.connect(self.btn_left)
        self.BTN_RIGHT.clicked.connect(self.btn_right)
        self.BTN_FRONT.clicked.connect(self.btn_front)
        self.BTN_BACK.clicked.connect(self.btn_back)

    def enable_all(self):
        self.BTN_0.setEnabled(True)
        self.BTN_LEFT.setEnabled(True)
        self.BTN_RIGHT.setEnabled(True)
        self.BTN_FRONT.setEnabled(True)
        self.BTN_BACK.setEnabled(True)

    def disable_all(self):
        self.BTN_0.setEnabled(False)
        self.BTN_LEFT.setEnabled(False)
        self.BTN_RIGHT.setEnabled(False)
        self.BTN_FRONT.setEnabled(False)
        self.BTN_BACK.setEnabled(False)

    def btn_0(self):
        self.disable_all()
        self._slide_core.run(_slide_config[4])
        self.enable_all()

    def btn_left(self):
        self.disable_all()
        self._slide_core.run(_slide_config[2])
        self.enable_all()

    def btn_right(self):
        self.disable_all()
        self._slide_core.run(_slide_config[0])
        self.enable_all()

    def btn_front(self):
        self.disable_all()
        self._slide_core.run(_slide_config[3])
        self.enable_all()

    def btn_back(self):
        self.disable_all()
        self._slide_core.run(_slide_config[1])
        self.enable_all()
        





    