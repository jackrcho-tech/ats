import os
import sys
import time
import datetime
import pandas as pd
import numpy as np
import csv
from PyQt5 import QtWidgets, QtGui, QtCore
from PyQt5.QtCore import QTimer, QThread, pyqtSignal, Qt
from PyQt5.QtGui import QIntValidator, QDoubleValidator
from PyQt5.QtWidgets import QApplication, QMainWindow, QTabWidget, QWidget, QFrame, QGridLayout, QLabel
from logic.ats_sync import ats_sync
from tool.logger import logger
from tool.pather import pather
from gui.gui_template import message_dialog, open_file_dialog
from logic.jio_report_core import jio_report_core

aim_type = ["nova"]

class jio_report_worker(QThread):
    
    def __init__(self, jr_core):
        super().__init__()
        self._logger = logger
        self._sync = ats_sync()
        self._jr_core = jr_core

    update_signal_info = pyqtSignal(str)
    update_signal_ui_behavior = pyqtSignal(str)
    
    def set_gui_params(self, gui_params):
        self._gui_params = gui_params

    def abort_check(self):
        return self._sync.jr_abort

    def run(self):
        rtn = self._jr_core.setup(self._gui_params)
        if rtn is False:
            self.update_signal_ui_behavior.emit("abort_done")
            self._logger.print("setup error")
            return
        info = "Start"
        self.update_signal_info.emit(info)

        for test_item in self._gui_params["test_list"]:
            if test_item == "6t":
                self.update_info("\n====6t start====\n")
                rtn = self._jr_core.run_6t(callback_info=self.update_info)
                self.update_info("\n====6t end====\n")
                self.update_info("\n====6t_p1db start====\n")
                rtn_p1db = self._jr_core.run_6t_p1db(callback_info=self.update_info)
                self.update_info("\n====6t_p1db end====\n")
                self.output_excel_6t(rtn, rtn_p1db)
            elif test_item == "7":
                self.update_info("\n====7 start====\n")
                rtn = self._jr_core.run_7(callback_info=self.update_info)
                self.update_info("\n====7 end====\n")
                self.output_excel_7(rtn)
            elif test_item == "6r":
                self.update_info("\n====6r start====\n")
                rtn = self._jr_core.run_6r(callback_info=self.update_info)
                self.update_info("\n====6r end====\n")
                # rtn_ip1 = self._jr_core.run_6r_ip1(callback_info=self.update_info)
                self.output_excel_6r(rtn, None)
            elif test_item == "es":
                rtn = self._jr_core.run_es(callback_info=self.update_info)
                self.output_csv_es(rtn)
        self.update_signal_ui_behavior.emit("run_done")
        self._jr_core.finish()

    def update_info(self, msg):
        self.update_signal_info.emit(msg)

    def stop(self):
        self._stop_thread = True

    def output_excel_6t(self, data, data_p1db):
        if data is None:
            return
        xlsx_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
        for freq_index in range(len(self._gui_params["freq_list"])):
            rf_freq = self._gui_params["freq_list"][freq_index]["rf"]
            for pol in self._gui_params["pol_list"]:
                title = "[6] mmwave module RF Link budget Vs Attenuation TX_{}_{}".format(rf_freq, pol)
                writing_list = []
                row = ["EIRP", None]
                for count in range(18):
                    row.append("Atten_ID 0{}".format(count))
                writing_list.append(row)

                index = 0
                for eirp in [self._gui_params["6t"]["eirp_base"] - i for i in range(self._gui_params["6t"]["eirp_count"])]:
                    row = []
                    row.append(eirp)
                    row.append("EVM")
                    for atten in self._gui_params["6t"]["atten_list"]:
                        row.append(data[rf_freq][pol][atten][index]["evm"])
                        # row.append(None)
                    writing_list.append(row)
                    row = []
                    row.append(None)
                    row.append("Tx_Gain")
                    for atten in self._gui_params["6t"]["atten_list"]:
                        row.append(data[rf_freq][pol][atten][index]["gain"])
                        # row.append(None)
                    writing_list.append(row)
                    row = []
                    row.append(None)
                    row.append("P1 dB")
                    for atten in self._gui_params["6t"]["atten_list"]:
                        row.append(data_p1db[rf_freq][pol][atten]["p1db"])
                    writing_list.append(row)
                    row = []
                    row.append(None)
                    row.append("OIP3")
                    for atten in self._gui_params["6t"]["atten_list"]:
                        row.append(None)
                    writing_list.append(row)
                    index = index + 1
                xlsx_data = pd.DataFrame(writing_list)
                self._logger.xlsx(title, xlsx_time, xlsx_data, "sheet1", "6t")

    def output_csv_es(self, data):
        if data is None:
            return

        csv_title = "EVM_Scan"
        csv_content = []
        row = []
        for freq_index in range(len(self._gui_params["freq_list"])):
            rf_freq = self._gui_params["freq_list"][freq_index]["rf"]
            row.append(rf_freq)
        csv_content.append(row)
        for sg_power in self._gui_params["es"]["sg_power_list"]:
            row = []
            for freq_index in range(len(self._gui_params["freq_list"])):
                rf_freq = self._gui_params["freq_list"][freq_index]["rf"]
                row.append(data[rf_freq][sg_power]["evm"])
            csv_content.append(row)
        self._logger.csv(csv_title, "", csv_content)


    def output_excel_6r(self, data, data_ip1):
        if data is None:
            return
        xlsx_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
        for freq_index in range(len(self._gui_params["freq_list"])):
            rf_freq = self._gui_params["freq_list"][freq_index]["rf"]
            for pol in self._gui_params["pol_list"]:
                title = "[6] mmwave module RF Link budget Vs Attenuation RX_{}_{}".format(rf_freq, pol)
                writing_list = []
                row = ["EIS", None]
                for count in range(18):
                    row.append("Atten_ID 0{}".format(count))
                writing_list.append(row)
                for eis in self._gui_params["6r"]["eis_list"]:
                    row = []
                    row.append(eis)
                    row.append("EVM")
                    for atten in self._gui_params["6r"]["atten_list"]:
                        row.append(data[rf_freq][pol][atten][eis]["evm"])
                        # row.append(None)
                    writing_list.append(row)
                    row = []
                    row.append(None)
                    row.append("Rx_Gain")
                    for atten in self._gui_params["6r"]["atten_list"]:
                        row.append(data[rf_freq][pol][atten][eis]["gain"])
                        # row.append(None)
                    writing_list.append(row)
                    row = []
                    row.append(None)
                    row.append("Module Output Power")
                    for atten in self._gui_params["6r"]["atten_list"]:
                        row.append(data[rf_freq][pol][atten][eis]["mop"])
                        # row.append(None)
                    writing_list.append(row)
                    row = []
                    row.append(None)
                    row.append("Spectral Flatness")
                    for atten in self._gui_params["6r"]["atten_list"]:
                        row.append(data[rf_freq][pol][atten][eis]["sfl"])
                        # row.append(None)
                    writing_list.append(row)
                    row = []
                    row.append(None)
                    row.append("NF")
                    for atten in self._gui_params["6r"]["atten_list"]:
                        row.append(data[rf_freq][pol][atten]["nf_max"])
                        # row.append(None)
                    writing_list.append(row)
                    row = []
                    row.append(None)
                    row.append("IP1")
                    for atten in self._gui_params["6r"]["atten_list"]:
                        # row.append(data_ip1[rf_freq][pol][atten]["ip1"])
                        row.append(None)
                    writing_list.append(row)
                    row = []
                    row.append(None)
                    row.append("IIP3")
                    for atten in self._gui_params["6r"]["atten_list"]:
                        row.append(None)
                    writing_list.append(row)
                xlsx_data = pd.DataFrame(writing_list)
                self._logger.xlsx(title, xlsx_time, xlsx_data, "sheet1", "6r")

    def output_excel_7(self, data):
        if data is None:
            return
        xlsx_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
        for freq_index in range(len(self._gui_params["freq_list"])):
            rf_freq = self._gui_params["freq_list"][freq_index]["rf"]
            for pol in self._gui_params["pol_list"]:
                title = "[7] Tx EVM Gain {}_{}".format(rf_freq, pol)
                writing_list = []
                row = []
                for count in range(8):
                    row.extend(["ID 0{}".format(count), None, None, None])
                writing_list.append(row)
                row = []
                for count in range(8):
                    row.extend(["Input Pwr", "EIRP", "Gain", "EVM"])
                writing_list.append(row)

                for power in self._gui_params["7"]["sg_power_list"]:
                    row = []
                    for atten in self._gui_params["7"]["atten_list"]:
                        row.append(power)
                        row.append(data[rf_freq][pol][atten][power]["eirp"])
                        row.append(data[rf_freq][pol][atten][power]["gain"])
                        row.append(data[rf_freq][pol][atten][power]["evm"])
                    writing_list.append(row)
                # self._logger.print("writing_list={}".format(writing_list))
                xlsx_data = pd.DataFrame(writing_list)
                # self._logger.print("xlsx_data={}".format(xlsx_data))
                self._logger.xlsx(title, xlsx_time, xlsx_data, "sheet1", "7")


style_button_enable = "border: 2px; border-radius: 20px; background-color: #056FE2; color: white"
style_button_disable = "border: 1px solid; border-color: #056FE2; border-radius: 20px; background-color: #D7F0FF; color: #056FE2"

style_status_blue = "background-color : transparent; color : blue"
style_status_orange = "background-color : transparent; color : orange"
style_status_lightgreen = "background-color : transparent; color : lightgreen"
style_status_lightblue = "background-color : transparent; color : lightblue"
style_status_red = "background-color : transparent; color : red"
style_status_lightgrey = "background-color : transparent; color : lightgrey"

style_element_init = "border : 2px solid green; border-radius : 15px; background-color : #E6E6E6; color: black"
style_element_running = "border : 2px solid green; border-radius : 15px; background-color : cyan; color: black"
style_element_pass = "border : 2px solid green; border-radius : 15px; background-color : lightgreen; color: black"
style_element_fail = "border : 2px solid green; border-radius : 15px; background-color : red; color: black"


amplitude_spec = -60.0

class jio_report_gui(QMainWindow):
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
            QtWidgets.QApplication.processEvents()
            self._jr_core.teardown() 
            dialog.close()
            event.accept()
        else:
            event.ignore()

    def __init__(self):
        super().__init__()
        self._sync = ats_sync()
        self._logger = logger
        self._jr_core = jio_report_core()
        self.aim_connected = False

        self._thread_jr_worker = jio_report_worker(self._jr_core)
        self._thread_jr_worker.update_signal_info.connect(self.append_info)
        self._thread_jr_worker.update_signal_ui_behavior.connect(self.ui_behavior)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.timer_update)
        
        self.setup_ui()
        self.setup_control()
        self.ui_behavior("init")
        self.show()

    def setup_ui(self):
        self.central_widget = QWidget(self)
        self.setCentralWidget(self.central_widget)
        self.setWindowTitle("JIO Report")

        self.width = 1300
        self.height = 800
        self.font = QtGui.QFont()
        self.font.setFamily("Century Gothic")
        self.font.setBold(True)
        self.font.setItalic(False)
        self.font.setWeight(75)
        self.font.setPixelSize(14)
        self.status_font = QtGui.QFont()
        self.status_font.setFamily("Century Gothic")
        self.status_font.setBold(True)
        self.status_font.setItalic(False)
        self.status_font.setWeight(75)
        self.status_font.setPixelSize(64)
        self.setFixedWidth(self.width)
        self.setFixedHeight(self.height)

        
        icon_path = pather.gen_base_path("aethertek_icon.png")
        self.setWindowIcon(QtGui.QIcon(icon_path))
        logo_path = pather.gen_base_path("Aethertek.png")
        self.LABEL_LOGO = QtWidgets.QLabel(self.central_widget)
        self.LABEL_LOGO.setGeometry(QtCore.QRect(40, 10, 150, 50))
        self.LABEL_LOGO.setScaledContents(True)
        self.LABEL_LOGO.setPixmap(QtGui.QPixmap(logo_path))

        self.LABEL_TIMER = QLabel("0:0", self)
        self.LABEL_TIMER.setGeometry(1140, 80, 100, 40)
        self.LABEL_TIMER.setFont(self.font)
        self.LABEL_TIMER.setStyleSheet("background-color : transparent; color : #6D6E71")
        
        self.BTN_RUN = QtWidgets.QPushButton("Start", self.central_widget)
        self.BTN_RUN.setGeometry(900, 80, 90, 40)
        self.BTN_RUN.setFont(self.font)
        self.BTN_RUN.setStyleSheet("border: 1px solid; border-color: #056FE2; border-radius: 20px; background-color: #D7F0FF; color: #056FE2")

        self.BTN_ABORT = QtWidgets.QPushButton("Abort", self.central_widget)
        self.BTN_ABORT.setGeometry(1000, 80, 90, 40)
        self.BTN_ABORT.setFont(self.font)
        self.BTN_ABORT.setEnabled(False)
        self.BTN_ABORT.setStyleSheet("border: 1px solid; border-color: #056FE2; border-radius: 20px; background-color: #D7F0FF; color: #056FE2")

        self.LABEL_STATUS = QLabel("", self)
        self.LABEL_STATUS.setGeometry(590, 50, 280, 80)
        self.LABEL_STATUS.setFont(self.status_font)
        self.LABEL_STATUS.setAlignment(Qt.AlignCenter)
        self.LABEL_STATUS.setStyleSheet("background-color : transparent; color : #6D6E71")

        self.TEXT_INFO = QtWidgets.QTextEdit(self.central_widget)
        self.TEXT_INFO.setGeometry(700, 150, 550, 630)
        self.TEXT_INFO.setFont(self.font)
        self.TEXT_INFO.setReadOnly(True)
        self.TEXT_INFO.setStyleSheet("background-color: white; border-radius: 15px")
        
        group_settings = QtWidgets.QGroupBox("Configurations", self.central_widget)
        group_settings.setGeometry(35,150,600,200)
        group_settings.setFont(self.font)
        group_settings.setStyleSheet("border: 1px solid grey; background-color : transparent; border-radius: 15px;")
        group_settings.lower()

        self.LABEL_POL = QtWidgets.QLabel("POL:", self.central_widget)
        self.LABEL_POL.setGeometry(60, 180, 50, 40)
        self.LABEL_POL.setFont(self.font)
        self.LABEL_POL.setStyleSheet("background-color : transparent; color : #6D6E71")
        self.COMBOBOX_POL = QtWidgets.QComboBox(self.central_widget)
        for pol in ["p45", "n45"]:
            self.COMBOBOX_POL.addItem(pol)
        self.COMBOBOX_POL.setGeometry(120, 182, 130, 40)
        self.COMBOBOX_POL.setFont(self.font)
        
        self.CHECKBOX_FREQ_0 = QtWidgets.QCheckBox(self)
        self.CHECKBOX_FREQ_0.setGeometry(QtCore.QRect(60, 230, 100, 40))
        self.CHECKBOX_FREQ_0.setFont(self.font)
        self.CHECKBOX_FREQ_0.setChecked(False)
        self.CHECKBOX_FREQ_0.setText("26.67GHz")

        self.CHECKBOX_FREQ_1 = QtWidgets.QCheckBox(self)
        self.CHECKBOX_FREQ_1.setGeometry(QtCore.QRect(180, 230, 100, 40))
        self.CHECKBOX_FREQ_1.setFont(self.font)
        self.CHECKBOX_FREQ_1.setChecked(False)
        self.CHECKBOX_FREQ_1.setText("27GHz")

        self.CHECKBOX_FREQ_2 = QtWidgets.QCheckBox(self)
        self.CHECKBOX_FREQ_2.setGeometry(QtCore.QRect(300, 230, 100, 40))
        self.CHECKBOX_FREQ_2.setFont(self.font)
        self.CHECKBOX_FREQ_2.setChecked(False)
        self.CHECKBOX_FREQ_2.setText("27.33GHz")

        self.CHECKBOX_LOGSEQ = QtWidgets.QCheckBox(self)
        self.CHECKBOX_LOGSEQ.setGeometry(QtCore.QRect(60, 280, 100, 40))
        self.CHECKBOX_LOGSEQ.setFont(self.font)
        self.CHECKBOX_LOGSEQ.setChecked(False)
        self.CHECKBOX_LOGSEQ.setText("Enable Log")


        self.GROUPBOX_DEVICE = QtWidgets.QGroupBox("Device", self.central_widget)
        self.GROUPBOX_DEVICE.setGeometry(35,370,600,80)
        self.GROUPBOX_DEVICE.setFont(self.font)
        self.GROUPBOX_DEVICE.setStyleSheet("border: 1px solid grey; background-color : transparent; border-radius: 15px;")
        self.GROUPBOX_DEVICE.lower()

        self.LABEL_AIM_COM = QtWidgets.QLabel('AiM:', self.central_widget)
        self.LABEL_AIM_COM.setGeometry(60, 390, 100, 40)
        self.LABEL_AIM_COM.setFont(self.font)
        self.LABEL_AIM_COM.setStyleSheet("background-color : transparent; color : #6D6E71")
        self.LINE_AIM_COM = QtWidgets.QLineEdit('', self.central_widget)
        self.LINE_AIM_COM.setGeometry(170, 390, 100, 40)
        self.LINE_AIM_COM.setValidator(QIntValidator())
        self.LINE_AIM_COM.setText("30")
        self.LINE_AIM_COM.setStyleSheet('border: 1px solid; border-radius: 20px; border-color: #056FE2')
        self.BTN_AIM_CONNECT = QtWidgets.QPushButton('Connect', self.central_widget)
        self.BTN_AIM_CONNECT.setGeometry(330, 390, 90, 40)
        self.BTN_AIM_CONNECT.setFont(self.font)
        self.BTN_AIM_CONNECT.setStyleSheet('border: 2px; border-radius: 20px; background-color: #056FE2; color: white')

        self.GROUPBOX_TEST_ITEM = QtWidgets.QGroupBox("Test Items", self.central_widget)
        self.GROUPBOX_TEST_ITEM.setGeometry(35,480,600,300)
        self.GROUPBOX_TEST_ITEM.setFont(self.font)
        self.GROUPBOX_TEST_ITEM.setStyleSheet("border: 1px solid grey; background-color : transparent; border-radius: 15px;")
        self.GROUPBOX_TEST_ITEM.lower()

        self.CHECKBOX_6T = QtWidgets.QCheckBox(self)
        self.CHECKBOX_6T.setGeometry(QtCore.QRect(60, 500, 500, 40))
        self.CHECKBOX_6T.setFont(self.font)
        self.CHECKBOX_6T.setChecked(False)
        self.CHECKBOX_6T.setText("[6] mmwave module RF Link budget Vs Attenuation (TX)")

        self.CHECKBOX_6R = QtWidgets.QCheckBox(self)
        self.CHECKBOX_6R.setGeometry(QtCore.QRect(60, 550, 500, 40))
        self.CHECKBOX_6R.setFont(self.font)
        self.CHECKBOX_6R.setChecked(False)
        self.CHECKBOX_6R.setText("[6] mmwave module RF Link budget Vs Attenuation (RX)")

        self.CHECKBOX_7 = QtWidgets.QCheckBox(self)
        self.CHECKBOX_7.setGeometry(QtCore.QRect(60, 600, 500, 40))
        self.CHECKBOX_7.setFont(self.font)
        self.CHECKBOX_7.setChecked(False)
        self.CHECKBOX_7.setText("[7] Tx EVM Gain")

        self.CHECKBOX_ES = QtWidgets.QCheckBox(self)
        self.CHECKBOX_ES.setGeometry(QtCore.QRect(60, 650, 500, 40))
        self.CHECKBOX_ES.setFont(self.font)
        self.CHECKBOX_ES.setChecked(False)
        self.CHECKBOX_ES.setText("EVM Scan")

    def setup_control(self):
        self.BTN_AIM_CONNECT.clicked.connect(self.btn_aim_connect)
        self.BTN_RUN.clicked.connect(self.btn_run)
        self.BTN_ABORT.clicked.connect(self.btn_abort)
        self.CHECKBOX_LOGSEQ.clicked.connect(self.checkbox_logseq)
        self.CHECKBOX_ES.clicked.connect(self.checkbox_es)
        
    def checkbox_logseq(self):
        self._logger.enable_seq = self.CHECKBOX_LOGSEQ.isChecked()

    def checkbox_es(self):
        if self.CHECKBOX_ES.isChecked():
            self.ui_behavior("ready")
        else:
            self.device_check()

    def timer_start(self):
        self.timer.start(1000)

    def timer_update(self):
        current_time = self.LABEL_TIMER.text()
        current_minute, current_second = map(int, current_time.split(":"))
        if current_second < 59:
            current_second = current_second + 1
        else:
            current_second = 0
            current_minute = current_minute + 1
        self.LABEL_TIMER.setText("{}:{}".format(current_minute, current_second))

    def timer_stop(self):
        self.timer.stop()

    def setup_gui_params_6t(self):
        self._gui_params["6t"] = {}
        
        self._gui_params["6t"]["eirp_base"] = 48
        self._gui_params["6t"]["eirp_count"] = 24
        # self._gui_params["6t"]["eirp_count"] = 2

        atten_count = 18
        # atten_count = 2
        self._gui_params["6t"]["atten_count"] = atten_count
        self._gui_params["6t"]["atten_list"] = range(0, atten_count * 2, 2)

    def read_csv_es(self):
        
        try:
            csv_file = open(pather.gen_log_path("evm_scan_.csv"))
        except:
            self._logger.print("Reading evm scan table failed")
            return

        csvreader = csv.reader(csv_file)
        csv_rows = []
        for row in csvreader:
            if len(row):
                csv_rows.append(row)

        freq_list = []
        freq_list.append({"if": 6.105, "rf": 26.67, "lo": 5.14125})
        freq_list.append({"if": 6.425, "rf": 27, "lo": 5.14375})
        freq_list.append({"if": 6.745, "rf": 27.33, "lo": 5.14625})

        sg_power_start = -31
        sg_power_end = 5
        sg_power_step = 1
        sg_power_list = list(np.arange(sg_power_start, sg_power_end + 0.001, sg_power_step))


        self.es_table = {}
        for freq_index in range(len(freq_list)):
            rf_freq = freq_list[freq_index]["rf"]
            self.es_table[rf_freq] = {}
        
        row = 1
        for sg_power in sg_power_list:
            for freq_index in range(len(freq_list)):
                rf_freq = freq_list[freq_index]["rf"]
                self.es_table[rf_freq][sg_power] = round((float)(csv_rows[row][freq_index]), 2)
            row = row + 1


        csv_file.close()

        self._gui_params["6r"]["es_table"] = self.es_table

        print("evm sacn table={}".format(self.es_table))

    def setup_gui_params_6r(self):
        self._gui_params["6r"] = {}

        atten_count = 18
        # atten_count = 1
        self._gui_params["6r"]["atten_count"] = atten_count
        self._gui_params["6r"]["atten_list"] = range(0, atten_count * 2, 2)
        
        eis_start = -87.13
        eis_end = -25.13
        # eis_end = -84.13
        
        eis_step = 1
        temp_list = np.arange(eis_start, eis_end + 0.001, eis_step)
        self._gui_params["6r"]["eis_list"] = [round(x, 2) for x in temp_list]

        self.read_csv_es()



    def setup_gui_params_7(self):
        self._gui_params["7"] = {}

        atten_count = 8
        # atten_count = 1
        self._gui_params["7"]["atten_list"] = range(0, atten_count * 2, 2)
        
        sg_power_start = -35
        sg_power_end = -10
        # sg_power_end = -34
        sg_power_step = 0.5
        self._gui_params["7"]["sg_power_list"] = list(np.arange(sg_power_start, sg_power_end + 0.001, sg_power_step))

    def setup_gui_params_es(self):
        self._gui_params["es"] = {}

        sg_power_start = -31
        sg_power_end = 5
        sg_power_step = 1
        self._gui_params["es"]["sg_power_list"] = list(np.arange(sg_power_start, sg_power_end + 0.001, sg_power_step))

        self._gui_params["freq_list"] = []
        self._gui_params["freq_list"].append({"if": 6.105, "rf": 26.67, "lo": 5.14125})
        self._gui_params["freq_list"].append({"if": 6.425, "rf": 27, "lo": 5.14375})
        self._gui_params["freq_list"].append({"if": 6.745, "rf": 27.33, "lo": 5.14625})

    def setup_gui_params(self):
        self._gui_params = {}

        self._gui_params["freq_list"] = []
        if self.CHECKBOX_FREQ_0.isChecked():
            self._gui_params["freq_list"].append({"if": 6.105, "rf": 26.67, "lo": 5.14125})
        if self.CHECKBOX_FREQ_1.isChecked():
            self._gui_params["freq_list"].append({"if": 6.425, "rf": 27, "lo": 5.14375})
        if self.CHECKBOX_FREQ_2.isChecked():
            self._gui_params["freq_list"].append({"if": 6.745, "rf": 27.33, "lo": 5.14625})

        if len(self._gui_params["freq_list"]) == 0 and self.CHECKBOX_ES.isChecked() is False:
            self.append_info("No Frequency is selected")
            return False

        self._gui_params["cable_loss"] = {6.105: 5.8, 6.425: 5.9, 6.745: 6, 
                                         26.67: {"n45":-56.31, "p45":-56.40},
                                         27: {"n45":-56.31, "p45":-56.70},
                                         27.33: {"n45":-56.33, "p45":-56.76}}

        self._gui_params["pol_list"] = [self.COMBOBOX_POL.currentText()]

        self._gui_params["test_list"] = []
        if self.CHECKBOX_6T.isChecked() is True:
            self._gui_params["test_list"].append("6t")
            self.setup_gui_params_6t()
        if self.CHECKBOX_6R.isChecked() is True:
            self._gui_params["test_list"].append("6r")
            self.setup_gui_params_6r()
        if self.CHECKBOX_7.isChecked() is True:
            self._gui_params["test_list"].append("7")
            self.setup_gui_params_7()

        if self.CHECKBOX_ES.isChecked() is True:
            self._gui_params["test_list"].append("es")
            self.setup_gui_params_es()

        return True

    def btn_run(self):
        if self.setup_gui_params() is False:
            return
        self._thread_jr_worker.set_gui_params(self._gui_params)
        
        self._sync.jr_abort = False

        self.TEXT_INFO.clear()
        self.LABEL_TIMER.setText("0:0")
        self.ui_behavior("run")

        self.timer_start()
        self._thread_jr_worker.start()

    def btn_abort(self):
        self.ui_behavior("abort")
        self._sync.jr_abort = True
        if self._thread_jr_worker.isRunning():
            dialog = message_dialog("Abort", "Aborting...", "blue", self)
            self._thread_jr_worker.stop()
            self._thread_jr_worker.wait()
            dialog.close()
        self.ui_behavior("abort_done")

    def popup_message_box(self, title, message):
        msg = QtWidgets.QMessageBox()
        msg.setWindowTitle(title)
        msg.setText(message)
        msg.exec_()

    def btn_aim_connect(self):
        if self.BTN_AIM_CONNECT.text().lower() == "connect":
            dialog = message_dialog("COM port", "Connecting...", "#056FE2", self)
            self.update_widget(self.BTN_AIM_CONNECT, enable=False, text="Connecting...")
            self.update_widget(self.LINE_AIM_COM, enable=False)
            exception_occurred = False
            exception_info = ""
            try:
                self.aim_connected = self._jr_core.aim_connect(self.LINE_AIM_COM.text())
            except Exception as e:
                exception_occurred = True
                exception_info = e
            if self.aim_connected is False or exception_occurred is True:
                self.popup_message_box("Error", "comport connecting error {}".format(exception_info))
                self.update_widget(self.BTN_AIM_CONNECT, enable=True, text="Connect", style=style_button_enable)
                self.update_widget(self.LINE_AIM_COM, enable=True)
            else:
                self.update_widget(self.BTN_AIM_CONNECT, enable=True, text="Disconnect", style=style_button_enable)
                self.update_widget(self.LINE_AIM_COM, enable=False)
            dialog.close()
        else:
            self._jr_core.aim_disconnect()
            self.aim_connected = False
            self.update_widget(self.BTN_AIM_CONNECT, enable=True, text="Connect", style=style_button_enable)

        self.device_check()

    def device_check(self):
        if self.aim_connected is True:
            self.ui_behavior("ready")
        else:
            self.ui_behavior("init")

    def ui_behavior(self, scenario):
        if scenario == "run":
            self.update_widget(self.BTN_RUN, enable=False, style=style_button_disable)
            self.update_widget(self.BTN_ABORT, enable=True, style=style_button_enable)
            self.update_widget(self.LABEL_STATUS, style=style_status_blue, text="Running")
            self.update_widget(self.BTN_AIM_CONNECT, enable=False, style=style_button_disable)
        elif scenario == "run_done":
            self.update_widget(self.BTN_RUN, enable=True, style=style_button_enable)
            self.update_widget(self.BTN_ABORT, enable=False, style=style_button_disable)
            if self._sync.jr_abort is True:
                pass
            else:
                self.update_widget(self.LABEL_STATUS, style=style_status_lightgreen, text="Finished")
            self.update_widget(self.BTN_AIM_CONNECT, enable=True, style=style_button_enable)
            self.timer_stop()
        elif scenario == "ready":
            self.update_widget(self.BTN_RUN, enable=True, style=style_button_enable)
            self.update_widget(self.BTN_ABORT, enable=False, style=style_button_disable)
            self.update_widget(self.LABEL_STATUS, style=style_status_lightblue, text="Ready")
            self.update_widget(self.BTN_AIM_CONNECT, enable=True, style=style_button_enable)
        elif scenario == "init":
            self.update_widget(self.BTN_RUN, enable=False, style=style_button_disable)
            self.update_widget(self.BTN_ABORT, enable=False, style=style_button_disable)
            self.update_widget(self.LABEL_STATUS, style=style_status_lightgrey, text="Offline")
            self.update_widget(self.BTN_AIM_CONNECT, enable=True, style=style_button_enable)
        elif scenario == "abort":
            self.update_widget(self.BTN_RUN, enable=False, style=style_button_disable)
            self.update_widget(self.BTN_ABORT, enable=False, style=style_button_disable)
            self.update_widget(self.LABEL_STATUS, style=style_status_orange, text="Aborting")
            self.timer_stop()
        elif scenario == "abort_done":
            self.update_widget(self.BTN_RUN, enable=True, style=style_button_enable)
            self.update_widget(self.BTN_ABORT, enable=False, style=style_button_disable)
            self.update_widget(self.LABEL_STATUS, style=style_status_orange, text="Abort")
            self.update_widget(self.BTN_AIM_CONNECT, enable=True, style=style_button_enable)

    def append_info(self, info):
        assert isinstance(info, str)
        self.TEXT_INFO.append(info)
        # self._logger.seq("[INFO] {}".format(info))

    def update_widget(self, ui, enable=True, text=None, style=None):
        assert ui is not None
        if text is not None:
            assert isinstance(text, str)
            ui.setText(text)
        if enable is not None:
            ui.setEnabled(enable)
        if style is not None:
            ui.setStyleSheet(style)




