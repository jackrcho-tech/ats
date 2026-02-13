# -*- coding: utf-8 -*-

import time
import datetime
import threading
import os
import platform

from PyQt5 import QtCore, QtGui, QtWidgets
from PyQt5.QtGui import QIntValidator
from PyQt5.QtCore import Qt, QObject, pyqtSignal, pyqtSlot, QMetaObject, QThread
from PyQt5.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QPushButton, QLabel

from device.ats_iris import ats_iris
from device.ats_switch import ats_switch
from logic.pluto_core import pluto_core

ACTION_CONFIG = [{"instru":{"eirp_offset": 69}, "aim": {"beam": "1", "pol": "v"}, "switch": "1", "slide": ""},
                 {"instru":{"eirp_offset": 69}, "aim": {"beam": "1", "pol": "h"}, "switch": "2", "slide": ""},
                 {"instru":{"eirp_offset": 69}, "aim": {"beam": "13", "pol": "v"}, "switch": "3", "slide": ""},
                 {"instru":{"eirp_offset": 69}, "aim": {"beam": "13", "pol": "h"}, "switch": "4", "slide": ""}, 
                 {"instru":{"eirp_offset": 69}, "aim": {"beam": "16", "pol": "v"}, "switch": "5", "slide": ""},
                 {"instru":{"eirp_offset": 69}, "aim": {"beam": "16", "pol": "h"}, "switch": "6", "slide": ""}]

POL_COLOR = {"v": "#ff7e40", "h": "#ffb808"}

class pluto_worker(QThread):
    def __init__(self, pluto):
        super().__init__()
        self._stop_thread = False
        self._the_pluto = pluto
    update_signal_premeasure = pyqtSignal(dict)
    update_signal_measured = pyqtSignal(dict)
    update_signal_cmp200 = pyqtSignal(dict)
    
    def run(self):
        dict_rtn = {}
        self._the_pluto.pre_run()
        self._stop_thread = False
        while self._stop_thread is False:
            for config in ACTION_CONFIG:
                if self._stop_thread is True:
                    return
                print("\n[{}]\n".format(datetime.datetime.now()))
                dict_rtn["beam"] = config["aim"]["beam"]
                dict_rtn["pol"] = config["aim"]["pol"]
                self.update_signal_premeasure.emit(dict_rtn)
                dict_rtn = self._the_pluto.run(config)
                print("[pluto_worker] results={}".format(dict_rtn))
                if dict_rtn is None:
                    self.update_signal_cmp200.emit({"state": False})
                    print("\ncmp200 error occurred\n")
                    return
                self.update_signal_measured.emit(dict_rtn)
                time.sleep(4)

    def stop(self):
        self._stop_thread = True


class pluto_mainwindow(object):
    def __init__(self, mainwindow, application):
        self._app = application
        self._lock_worker = threading.Lock()
        self.handler_path()
        self._mainwindow = mainwindow
        self.setupUi()
        self.setup_control()
        config = {}
        self._results = {}
        self._update_beam = False
        self._update_result = False
        self._switch_connected = False
        self._iris_connected = False

        self._pluto = pluto_core()
        if self._pluto is None:
            self.set_cmp200_state(False)
        else:
            self.set_cmp200_state(True)
        self._mainwindow.show()

        self._thread_pluto = pluto_worker(self._pluto)
        self._thread_pluto.update_signal_premeasure.connect(self.updater_premeasure)
        self._thread_pluto.update_signal_measured.connect(self.updater_measured)
        self._thread_pluto.update_signal_cmp200.connect(self.updater_cmp200)

    def handler_path(self):
        self._py_path = os.path.dirname(os.path.realpath(__file__))
        if platform.system() == "Darwin":
            self._py_path = self._py_path + "/"
        elif platform.system() == "Windows":
            self._py_path = self._py_path + "\\"
        else:
            self._py_path = self._py_path + "/"

    def setupUi(self):
        self.width = 960
        self.height = 640
        self._mainwindow.setObjectName("MainWindow")
        self._mainwindow.resize(self.width, self.height)
        self._mainwindow.setFixedWidth(self.width)
        self._mainwindow.setFixedHeight(self.height)
        self._mainwindow.setStyleSheet("background-color : #E6E6E6;")
        self.centralwidget = QtWidgets.QWidget(self._mainwindow)
        self.centralwidget.setObjectName("centralwidget")
        icon_path = self._py_path + "aethertek_icon.png"
        self._mainwindow.setWindowIcon(QtGui.QIcon(icon_path))

        background_path = self._py_path + "main_background.png"
        background_image = QtGui.QPixmap(background_path)
        self.LABEL_BACKGROUND = QtWidgets.QLabel(self.centralwidget)
        self.LABEL_BACKGROUND.setGeometry(QtCore.QRect(0, 0, 960, 640))
        self.LABEL_BACKGROUND.setScaledContents(True)
        self.LABEL_BACKGROUND.setPixmap(background_image)
        
        font = QtGui.QFont()
        font.setFamily("Century Gothic")
        font.setBold(True)
        font.setPixelSize(18)

        self.BTN_POL = QtWidgets.QPushButton(self.centralwidget)
        self.BTN_POL.setGeometry(QtCore.QRect(750, 100, 40, 40))
        self.BTN_POL.setFont(font)
        self.BTN_POL.setObjectName("BTN_POL")
        self.BTN_POL.setEnabled(False)

        self.BTN_1 = QtWidgets.QPushButton(self.centralwidget)
        self.BTN_1.setGeometry(QtCore.QRect(230, 310, 60, 60))
        self.BTN_1.setFont(font)
        self.BTN_1.setObjectName("BTN_1")
        self.BTN_4 = QtWidgets.QPushButton(self.centralwidget)
        self.BTN_4.setGeometry(QtCore.QRect(330, 310, 60, 60))
        self.BTN_4.setFont(font)
        self.BTN_4.setObjectName("BTN_4")
        self.BTN_6 = QtWidgets.QPushButton(self.centralwidget)
        self.BTN_6.setGeometry(QtCore.QRect(230, 390, 60, 60))
        self.BTN_6.setFont(font)
        self.BTN_6.setObjectName("BTN_6")
        self.BTN_8 = QtWidgets.QPushButton(self.centralwidget)
        self.BTN_8.setGeometry(QtCore.QRect(130, 310, 60, 60))
        self.BTN_8.setFont(font)
        self.BTN_8.setObjectName("BTN_8")
        self.BTN_2 = QtWidgets.QPushButton(self.centralwidget)
        self.BTN_2.setGeometry(QtCore.QRect(230, 230, 60, 60))
        self.BTN_2.setFont(font)
        self.BTN_2.setObjectName("BTN_2")
        self.BTN_13 = QtWidgets.QPushButton(self.centralwidget)
        self.BTN_13.setGeometry(QtCore.QRect(430, 310, 60, 60))
        self.BTN_13.setFont(font)
        self.BTN_13.setObjectName("BTN_13")
        self.BTN_16 = QtWidgets.QPushButton(self.centralwidget)
        self.BTN_16.setGeometry(QtCore.QRect(230, 470, 60, 60))
        self.BTN_16.setFont(font)
        self.BTN_16.setObjectName("BTN_16")
        self.BTN_19 = QtWidgets.QPushButton(self.centralwidget)
        self.BTN_19.setGeometry(QtCore.QRect(30, 310, 60, 60))
        self.BTN_19.setFont(font)
        self.BTN_19.setObjectName("BTN_19")
        self.BTN_10 = QtWidgets.QPushButton(self.centralwidget)
        self.BTN_10.setGeometry(QtCore.QRect(230, 150, 60, 60))
        self.BTN_10.setFont(font)
        self.BTN_10.setObjectName("BTN_10")
        
        # ----- btn run & stop -----
        font.setPixelSize(15)

        self.BTN_RUN = QtWidgets.QPushButton(self.centralwidget)
        self.BTN_RUN.setEnabled(False)
        self.BTN_RUN.setGeometry(QtCore.QRect(310, 70, 100, 40))
        self.BTN_RUN.setFont(font)
        self.BTN_RUN.setObjectName("BTN_RUN")

        self.BTN_STOP = QtWidgets.QPushButton(self.centralwidget)
        self.BTN_STOP.setEnabled(False)
        self.BTN_STOP.setGeometry(QtCore.QRect(420, 70, 100, 40))
        self.BTN_STOP.setFont(font)
        self.BTN_STOP.setObjectName("BTN_STOP") 
        # -----btn run end -----

        # ----- evm info -----
        font.setPixelSize(24)

        self.LABEL_POL = QtWidgets.QLabel(self.centralwidget)
        self.LABEL_POL.setGeometry(QtCore.QRect(550, 100, 200, 30))
        self.LABEL_POL.setFont(font)
        self.LABEL_POL.setObjectName("LABEL_POL")
        self.LABEL_POL_VALUE = QtWidgets.QLabel(self.centralwidget)
        self.LABEL_POL_VALUE.setGeometry(QtCore.QRect(750, 100, 200, 30))
        self.LABEL_POL_VALUE.setFont(font)
        self.LABEL_POL_VALUE.setObjectName("LABEL_POL_VALUE")
        # self.LABEL_EVM_LOW = QtWidgets.QLabel(self.centralwidget)
        # self.LABEL_EVM_LOW.setGeometry(QtCore.QRect(550, 150, 200, 30))
        # self.LABEL_EVM_LOW.setFont(font)
        # self.LABEL_EVM_LOW.setObjectName("LABEL_EVM_LOW")
        # self.LABEL_EVM_LOW_VALUE = QtWidgets.QLabel(self.centralwidget)
        # self.LABEL_EVM_LOW_VALUE.setGeometry(QtCore.QRect(750, 150, 200, 30))
        # self.LABEL_EVM_LOW_VALUE.setFont(font)
        # self.LABEL_EVM_LOW_VALUE.setObjectName("LABEL_EVM_LOW_VALUE")

        self.LABEL_EVM_HIGH = QtWidgets.QLabel(self.centralwidget)
        self.LABEL_EVM_HIGH.setGeometry(QtCore.QRect(550, 150, 200, 30))
        self.LABEL_EVM_HIGH.setFont(font)
        self.LABEL_EVM_HIGH.setObjectName("LABEL_EVM_HIGH")
        self.LABEL_EVM_HIGH_VALUE = QtWidgets.QLabel(self.centralwidget)
        self.LABEL_EVM_HIGH_VALUE.setGeometry(QtCore.QRect(750, 150, 200, 30))
        self.LABEL_EVM_HIGH_VALUE.setFont(font)
        self.LABEL_EVM_HIGH_VALUE.setObjectName("LABEL_EVM_HIGH_VALUE")

        self.LABEL_EIRP = QtWidgets.QLabel(self.centralwidget)
        self.LABEL_EIRP.setGeometry(QtCore.QRect(550, 200, 200, 30))
        self.LABEL_EIRP.setFont(font)
        self.LABEL_EIRP.setObjectName("LABEL_EIRP")
        self.LABEL_EIRP_VALUE = QtWidgets.QLabel(self.centralwidget)
        self.LABEL_EIRP_VALUE.setGeometry(QtCore.QRect(750, 200, 200, 30))
        self.LABEL_EIRP_VALUE.setFont(font)
        self.LABEL_EIRP_VALUE.setObjectName("LABEL_EIRP_VALUE")

        self.LABEL_POL.setStyleSheet("background-color : transparent; color : #056FE2;")
        # self.LABEL_EVM_LOW.setStyleSheet("background-color : transparent; color : #056FE2;")
        self.LABEL_EVM_HIGH.setStyleSheet("background-color : transparent; color : #056FE2;")
        self.LABEL_EIRP.setStyleSheet("background-color : transparent; color : #056FE2;")
        self.LABEL_POL_VALUE.setStyleSheet("background-color : transparent; color : #056FE2;")
        # self.LABEL_EVM_LOW_VALUE.setStyleSheet("background-color : transparent; color : #056FE2;")
        self.LABEL_EVM_HIGH_VALUE.setStyleSheet("background-color : transparent; color : #056FE2;")
        self.LABEL_EIRP_VALUE.setStyleSheet("background-color : transparent; color : #056FE2;")


        # ----- evm info end -----

        # ----- comport connect -----
        font.setPixelSize(14)
        self.BTN_SWITCH_CONNECT = QtWidgets.QPushButton(self.centralwidget)
        self.BTN_SWITCH_CONNECT.setGeometry(QtCore.QRect(200, 15, 100, 40))
        self.BTN_SWITCH_CONNECT.setFont(font)
        self.BTN_SWITCH_CONNECT.setObjectName("BTN_SWITCH_CONNECT")

        self.LINE_SWITCH_COM = QtWidgets.QLineEdit(self.centralwidget)
        self.LINE_SWITCH_COM.setGeometry(QtCore.QRect(120, 15, 70, 40))
        self.LINE_SWITCH_COM.setText("")
        self.LINE_SWITCH_COM.setObjectName("LINE_SWITCH_COM")
        self.LINE_SWITCH_COM.setValidator(QIntValidator())
        self.LABEL_SWITCH_COM = QtWidgets.QLabel(self.centralwidget)
        self.LABEL_SWITCH_COM.setGeometry(QtCore.QRect(15, 25, 100, 20))
        self.LABEL_SWITCH_COM.setFont(font)
        self.LABEL_SWITCH_COM.setObjectName("LABEL_SWITCH_COM")

        self.BTN_IRIS_CONNECT = QtWidgets.QPushButton(self.centralwidget)
        self.BTN_IRIS_CONNECT.setGeometry(QtCore.QRect(200, 70, 100, 40))
        self.BTN_IRIS_CONNECT.setFont(font)
        self.BTN_IRIS_CONNECT.setObjectName("BTN_IRIS_CONNECT")

        self.LINE_IRIS_COM = QtWidgets.QLineEdit(self.centralwidget)
        self.LINE_IRIS_COM.setGeometry(QtCore.QRect(120, 70, 70, 40))
        self.LINE_IRIS_COM.setObjectName("LINE_IRIS_COM")
        self.LINE_IRIS_COM.setValidator(QIntValidator())
        self.LABEL_IRIS_COM = QtWidgets.QLabel(self.centralwidget)
        self.LABEL_IRIS_COM.setGeometry(QtCore.QRect(15, 80, 100, 20))
        self.LABEL_IRIS_COM.setFont(font)
        self.LABEL_IRIS_COM.setObjectName("LABEL_IRIS_COM")
        # ----- comport connect end -----

        # ----- device state -----
        font.setPixelSize(20)
        self.LABEL_CMP200_TITLE = QtWidgets.QLabel(self.centralwidget)
        self.LABEL_CMP200_TITLE.setStyleSheet("color : #056FE2;")
        self.LABEL_CMP200_TITLE.setGeometry(QtCore.QRect(20, 575, 160, 30))
        self.LABEL_CMP200_TITLE.setFont(font)
        self.LABEL_CMP200_TITLE.setObjectName("LABEL_CMP200_TITLE")

        self.LABEL_CMP200_LED = QtWidgets.QLabel(self.centralwidget)
        self.LABEL_CMP200_LED.setGeometry(QtCore.QRect(180, 580, 20, 20))
        self.LABEL_CMP200_LED.setStyleSheet("background-color : #444444; border-radius : 10px;")
        self.LABEL_CMP200_LED.setObjectName("LABEL_LED_CMP200")

        # ----- device connect state end -----


        # ----- graph area end -----
        # self.BEAM_FRAME.raise_()
        self.BTN_POL.raise_()
        self.BTN_1.raise_()
        self.BTN_2.raise_()
        self.BTN_13.raise_()
        self.BTN_6.raise_()
        self.BTN_19.raise_()
        self.BTN_4.raise_()
        self.BTN_10.raise_()
        self.BTN_8.raise_()
        self.BTN_16.raise_()
        self.BTN_IRIS_CONNECT.raise_()
        self.LINE_IRIS_COM.raise_()
        self.LABEL_IRIS_COM.raise_()
        self._mainwindow.setCentralWidget(self.centralwidget)
        self.menubar = QtWidgets.QMenuBar(self._mainwindow)
        self.menubar.setGeometry(QtCore.QRect(0, 0, 795, 21))
        self.menubar.setObjectName("menubar")
        self._mainwindow.setMenuBar(self.menubar)
        self.statusbar = QtWidgets.QStatusBar(self._mainwindow)
        self.statusbar.setObjectName("statusbar")
        self._mainwindow.setStatusBar(self.statusbar)
        self.set_text()
        self.set_style_sheet()
        QtCore.QMetaObject.connectSlotsByName(self._mainwindow)

    def set_text(self):
        self._mainwindow.setWindowTitle("Pluto")
        self.BTN_1.setText("1")
        self.BTN_2.setText("2")
        self.BTN_13.setText("13")
        self.BTN_6.setText("6")
        self.BTN_19.setText("19")
        self.BTN_4.setText("4")
        self.BTN_10.setText("10")
        self.BTN_8.setText("8")
        self.BTN_16.setText("16")
        self.LABEL_POL.setText("Polar:")
        # self.LABEL_EVM_LOW.setText("EVM RMS Low:")
        self.LABEL_EVM_HIGH.setText("EVM RMS:")
        self.LABEL_EIRP.setText("EIRP:")
        
        self.BTN_IRIS_CONNECT.setText("Connect")
        self.BTN_SWITCH_CONNECT.setText("Connect")
        self.LABEL_IRIS_COM.setText("Iris COM:")
        self.LABEL_SWITCH_COM.setText("Switch COM:")
        self.BTN_RUN.setText("Run")
        self.BTN_STOP.setText("Stop")
        self.LABEL_CMP200_TITLE.setText("CMP 200 State:")
        # self.LABEL_IRIS_DEVICE.setText("Iris State:")

    def set_cmp200_state(self, bOk):
        if bOk is True:
            state_color = "green"
        else:
            state_color = "red"
        style = "background-color : " + state_color + "; border-radius : 5px;"
        self.LABEL_CMP200_LED.setStyleSheet(style)
        if state_color == "red":
            self.update_widget(self.BTN_RUN, False, None, None)
            self.update_widget(self.BTN_STOP, False, None, None)
            self.update_widget(self.BTN_IRIS_CONNECT, False, None, None)
            self.update_widget(self.BTN_SWITCH_CONNECT, False, None, None)
            self.update_widget(self.LINE_IRIS_COM, False, None, None)
            self.update_widget(self.LINE_SWITCH_COM, False, None, None)
        
    def set_style_sheet(self):
        style_beam_enabled = "border : 2px solid green; border-radius : 10; background-color : #E6E6E6; color : #6D6E7E;"
        style_beam_disabled = "border : 2px solid grey; border-radius : 10; background-color : #E6E6E6; color : #6D6E7E;"
        style_pol_initial = "border-radius : 10;"
        
        self.update_widget(self.BTN_POL, None, None, style_pol_initial)
        self.update_widget(self.BTN_1, None, None, style_beam_enabled)
        self.update_widget(self.BTN_13, None, None, style_beam_enabled)
        self.update_widget(self.BTN_16, None, None, style_beam_enabled)
        self.update_widget(self.BTN_2, None, None, style_beam_disabled)
        self.update_widget(self.BTN_4, None, None, style_beam_disabled)
        self.update_widget(self.BTN_6, None, None, style_beam_disabled)
        self.update_widget(self.BTN_8, None, None, style_beam_disabled)
        self.update_widget(self.BTN_10, None, None, style_beam_disabled)
        self.update_widget(self.BTN_19, None, None, style_beam_disabled)

        self.style_btn_enabled = style_btn_enabled = "border : 2px solid #056FE2; border-radius : 20; background-color : #D7F0FF; color : #056FE2"
        self.style_btn_disabled = style_btn_disabled = "border : 2px solid #056FE2; border-radius : 20; background-color : #949494; color : #056FE2"
        self.style_btn_highlight = style_btn_highlight = "border : 2px solid #056FE2; border-radius : 20; background-color : #056FE2; color : white"
        style_label = "color : #056FE2"
        style_line = "border-radius : 20; background-color : white; color : #056FE2; font-weight: bold;"
        self.update_widget(self.BTN_IRIS_CONNECT, None, None, style_btn_enabled)
        self.update_widget(self.BTN_SWITCH_CONNECT, None, None, style_btn_enabled)
        self.update_widget(self.BTN_RUN, None, None, style_btn_enabled)
        self.update_widget(self.BTN_STOP, None, None, style_btn_enabled)
        self.update_widget(self.LABEL_IRIS_COM, None, None, style_label)
        self.update_widget(self.LABEL_SWITCH_COM, None, None, style_label)
        self.update_widget(self.LINE_IRIS_COM, None, None, style_line)
        self.update_widget(self.LINE_SWITCH_COM, None, None, style_line)

    def setup_control(self):
        self.BTN_IRIS_CONNECT.clicked.connect(self.btn_iris_connect)
        self.BTN_SWITCH_CONNECT.clicked.connect(self.btn_switch_connect)
        self.BTN_RUN.clicked.connect(self.btn_run)
        self.BTN_STOP.clicked.connect(self.btn_stop)
    
    def threading_iris_connect(self):
        com = self.LINE_IRIS_COM.text()
        return self._pluto.iris_connect(com)

    def ready_check(self):
        if self._iris_connected is True and self._switch_connected is True:
            self.enable_run_stop_btn()

    def btn_iris_connect(self):
        self._iris_connected = False
        self.update_widget(self.BTN_IRIS_CONNECT, False, "Connecting...", None)
        self.update_widget(self.LINE_IRIS_COM, False, None, None)
        self._iris_connected = self.threading_iris_connect()
        # self._thread_iris_connect = QThread()
        # self._thread_iris_connect.run = self.threading_iris_connect
        # self._thread_iris_connect.start()
        # self._thread_iris_connect.join()
        self.iris_connect_result(self._iris_connected)

        self.ready_check()


    def btn_switch_connect(self):
        com = self.LINE_SWITCH_COM.text()
        self._switch_connected = self._pluto.switch_connect(com)
        self.switch_connect_result(self._switch_connected)
        self.ready_check()
    

    def updater_premeasure(self, dict_data):
        
        beam_id = dict_data["beam"]
        pol = dict_data["pol"]
        pol_color = POL_COLOR[pol]

        style_transparent = "background-color : " + "transparent" + "; border : 2px solid green; border-radius : 10;"
        style_color = "background-color : " + pol_color + "; border : 2px solid green; border-radius : 10;"
        if beam_id == "1":
            self.update_widget(self.BTN_1, None, None, style_color)
            self.update_widget(self.BTN_13, None, None, style_transparent)
            self.update_widget(self.BTN_16, None, None, style_transparent)
        elif beam_id == "13":
            self.update_widget(self.BTN_1, None, None, style_transparent)
            self.update_widget(self.BTN_13, None, None, style_color)
            self.update_widget(self.BTN_16, None, None, style_transparent)
        elif beam_id == "16":
            self.update_widget(self.BTN_1, None, None, style_transparent)
            self.update_widget(self.BTN_13, None, None, style_transparent)
            self.update_widget(self.BTN_16, None, None, style_color)
        self.update_widget(self.BTN_POL, None, pol.upper(), style_color)
        # self.update_widget(self.LABEL_EVM_LOW_VALUE, None, "measuring...", None)
        self.update_widget(self.LABEL_EVM_HIGH_VALUE, None, "measuring...", None)
        self.update_widget(self.LABEL_EIRP_VALUE, None, "measuring...", None)

    def updater_measured(self, dict_data):
        # self.update_widget(self.LABEL_EVM_LOW_VALUE, None, dict_data["EVM RMS Low"], None)
        self.update_widget(self.LABEL_EVM_HIGH_VALUE, None, dict_data["EVM RMS High"], None)
        self.update_widget(self.LABEL_EIRP_VALUE, None, dict_data["EIRP"], None)

    def updater_cmp200(self, dict_data):
        self.set_cmp200_state(dict_data["state"])

    def btn_run(self):
        self.update_widget(self.BTN_RUN, False, "Running", self.style_btn_highlight)
        self._thread_pluto.start()
        self.update_widget(self.BTN_STOP, True, None, None)

    def btn_stop(self):
        self.update_widget(self.BTN_STOP, False, None, None)
        self._thread_pluto.stop()
        self._thread_pluto.wait()
        self.update_widget(self.BTN_RUN, True, "Run", self.style_btn_enabled)
        
    def enable_run_stop_btn(self):
        self.update_widget(self.BTN_RUN, True, None, self.style_btn_enabled)

    def popup_message_box(self, title, message):
        msg = QtWidgets.QMessageBox()
        msg.setWindowTitle(title)
        msg.setText(message)
        msg.exec_()

    def iris_connect_result(self, bConnected):
        if bConnected is False:
            self.update_widget(self.BTN_IRIS_CONNECT, True, "Connect", None)
            self.update_widget(self.LINE_IRIS_COM, True, None, None)
        else:
            self.update_widget(self.BTN_IRIS_CONNECT, False, "Connected", self.style_btn_highlight)
            self.update_widget(self.LINE_IRIS_COM, False, None, None)

    def switch_connect_result(self, bConnected):
        if bConnected is False:
            self.update_widget(self.BTN_SWITCH_CONNECT, True, "Connect", None)
            self.update_widget(self.LINE_SWITCH_COM, True, None, None)
        else:
            self.update_widget(self.BTN_SWITCH_CONNECT, False, "Connected", self.style_btn_highlight)
            self.update_widget(self.LINE_SWITCH_COM, False, None, None)

    def update_widget(self, item, bEnable=None, text_content=None, style=None):
        # self._lock_worker.acquire()
        if bEnable is not None:
            try:
                item.setEnabled(bEnable)
            except:
                print("[exception] setEnabled: item={}, bEnable={}".format(item, bEnable))
        if text_content is not None:
            try:
                item.setText(text_content)
            except:
                print("[exception] setText: item={}, text_content={}".format(item, text_content))
        if style is not None:
            try:
                item.setStyleSheet(style)
            except:
                print("[exception] setStyleSheet: item={}, style={}".format(item, style))

            
