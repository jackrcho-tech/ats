# -*- coding: utf-8 -*-
import os
import time
import datetime
import math
import typing
import platform
import csv
import numpy as np
import pandas as pd
from PyQt5 import QtCore, QtGui, QtWidgets
from PyQt5.QtGui import QIntValidator, QDoubleValidator
from PyQt5.QtCore import QObject, QThread, pyqtSignal, QTimer, Qt, QMutex, QWaitCondition
from PyQt5.QtWidgets import QApplication, QMainWindow, QTabWidget, QWidget, QFrame, QGridLayout, QVBoxLayout, QHBoxLayout, QLabel, QComboBox, QCheckBox, QLineEdit, QPushButton
from logic.ats_sequencer_udc_performance import ats_sequencer_udc_performance
from tool.logger import logger
from tool.pather import pather
from tool.jsoner import jsoner
from gui.gui_template import message_dialog, popup_message_box, ask_new_or_existing
from logic.ats_sync import ats_sync



class the_worker(QThread):
    
    def __init__(self, the_core):
        super().__init__()
        self._logger = logger
        self._sync = ats_sync()
        self._the_core = the_core
        self.mutex = QMutex()
        self.wait_cond = QWaitCondition()
        self._logger.enable_seq = True
        
    signal_info = pyqtSignal(str)
    signal_termination = pyqtSignal()
    signal_exception = pyqtSignal()
    signal_popup = pyqtSignal(str)

    def set_gui_params(self, gui_params):
        self._gui_params = gui_params
        self._the_core.set_gui_params(gui_params)

        self.param_map = {
            "tx": {
                "channels": self._gui_params["tx_channel"],
                "modes": self._gui_params["tx_mode"]
            },
            "rx": {
                "channels": self._gui_params["rx_channel"],
                "modes": self._gui_params["rx_mode"]
            },
            "loopback": {
                "channels": self._gui_params["loopback_channel"],
                "modes": self._gui_params["loopback_mode"]
            }
        }

    def run(self):
        self._stop_thread = False

        for direction in self._gui_params["test_direction"]:
            params = self.param_map[direction]
            for channel in params["channels"]:
                info = "{} {}".format(direction, channel)
                self.mutex.lock()
                self.signal_popup.emit(info)
                self.wait_cond.wait(self.mutex)
                self.mutex.unlock()
                for mode in params["modes"]:
                    results = self._the_core.run(callback_info=self.update_info, direction=direction, channel=channel, mode=mode)
                    self.write_excel_result(direction, mode, channel, results)

        self._the_core.post_run()
        self.signal_termination.emit()

    def update_info(self, msg):
        self.signal_info.emit(msg)
        self._logger.seq(msg)

    def continue_from_gui(self):
        self.mutex.lock()
        self.wait_cond.wakeAll()
        self.mutex.unlock()
 
    def write_excel_result(self, direction, mode, channel, results):
        # self._logger.print("write_excel_result")
        sheet_name = "{}_{}".format(direction, mode)
        # self._logger.print("sheet_name={}".format(sheet_name))
        json_config = self._gui_params["json_config"]["test_mode"][sheet_name]
        # self._logger.print("json_config={}".format(json_config))
        df = self._logger.xlsx_read_sheet(self._gui_params["report_file_path"], sheet_name)
        # self._logger.print("df={}".format(df))
        for index, lo in enumerate(json_config["lo"]):
            rf = json_config["rf"][index]
            df = self._logger.xlsx_update_row(df, channel, lo, rf, results[lo][rf])
        self._logger.xlsx_write_sheet(self._gui_params["report_file_path"], df, sheet_name)

        
    def write_excel_template(self):
        xlsx_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
        xlsx_title = "UDC-{}_OQC_Report_{}".format(self._gui_params["udc_type"], self._gui_params["udc_sn"])
        file_path = pather.gen_log_path(xlsx_title + "_" + xlsx_time + ".xlsx")
        # for direction in self._gui_params["test_direction"]:
        #     params = self.param_map[direction]
        #     for mode in params["modes"]:
        #         sheet_name = "{}_{}".format(direction, mode)
        #         json_config = self._gui_params["json_config"]["test_mode"][sheet_name]
        #         los = json_config["lo"]
        #         _if = json_config["if"][0]
        #         columns = ["S/N", "Channel", "LO (GHz)", "RF (GHz)", "Power detection (dBm)", "EVM (%)", "RF Output (dBm)"]
        #         empty_tail = ["", "", ""]
        #         empty_head = [""]
        #         writing_list = []
        #         b_1st_row = True
        #         data_row_len = 0
        #         for lo in los:
        #             for channel in params["channels"]:
        #                 data_row_len += 1
        #                 preset = [channel, lo, lo + _if]
        #                 if b_1st_row:
        #                     row = [self._gui_params["udc_sn"]] + preset + empty_tail
        #                     b_1st_row = False
        #                 else:
        #                     row = empty_head + preset + empty_tail
        #                 writing_list.append(row)


        #         xlsx_data = pd.DataFrame(writing_list, columns=columns)
        #         file_path = self._logger.xlsx_write_sheet(xlsx_title, xlsx_time, xlsx_data, sheet_name)
        #         self._logger.xlsx_merge_row(file_path, sheet_name, 1, data_row_len)
        sheets = ["tx_400mhz", "tx_800mhz", "tx_800mhz_atten", "rx_400mhz", "rx_800mhz", "loopback_800mhz"]
        sheet_template = {
            "tx_400mhz": {
                "columns": ["S/N", "Channel", "LO (GHz)", "RF (GHz)", "Power detection (dBm)", "EVM (%)", "RF Output (dBm)"],
                "empty_tail": ["", "", ""],
                "empty_head": [""],
                "merge_start_row": 2,
                "channels": [1, 2, 3, 4]
            },
            "tx_800mhz": {
                "columns": ["S/N", "Channel", "LO (GHz)", "RF (GHz)", 
                    "CC0", "CC1", "CC2", "CC3", "CC4", "CC5", "CC6", "CC7"],
                "empty_tail": ["", "", "", "", "", "", "", ""],
                "empty_head": [""],
                "merge_start_row": 3,
                "pre_row": ["", "", "", "", "EVM (%)", "", "", "", "", "", "", ""],
                "channels": [1, 2, 3, 4]
            },
            "tx_800mhz_atten": {
                "columns": ["S/N", "Channel", "LO (GHz)", "RF (GHz)", "Attenuation (dB)", 
                    "CC0", "CC1", "CC2", "CC3", "CC4", "CC5", "CC6", "CC7"],
                "empty_tail": ["", "", "", "", "", "", "", ""],
                "empty_head": [""],
                "merge_start_row": 3,
                "pre_row": ["", "", "", "", "", "EVM (%)", "", "", "", "", "", "", ""],
                "channels": [1, 2, 3, 4]
            },
            "rx_400mhz": {
                "columns": ["S/N", "Channel", "LO (GHz)", "RF (GHz)", "Power detection (dBm)", "EVM (%)", "RF Output (dBm)"],
                "empty_tail": ["", "", ""],
                "empty_head": [""],
                "merge_start_row": 2,
                "channels": [1, 2, 3, 4]
            },
            "rx_800mhz": {
                "columns": ["S/N", "Channel", "LO (GHz)", "RF (GHz)", 
                    "CC0", "CC1", "CC2", "CC3", "CC4", "CC5", "CC6", "CC7"],
                "empty_tail": ["", "", "", "", "", "", "", ""],
                "empty_head": [""],
                "merge_start_row": 3,
                "pre_row": ["", "", "", "", "EVM (%)", "", "", "", "", "", "", ""],
                "channels": [1, 2, 3, 4]
            },
            "loopback_800mhz": {
                "columns": ["S/N", "Channel", "LO (GHz)", "RF (GHz)", 
                    "CC0", "CC1", "CC2", "CC3", "CC4", "CC5", "CC6", "CC7"],
                "empty_tail": ["", "", "", "", "", "", "", ""],
                "empty_head": [""],
                "merge_start_row": 3,
                "pre_row": ["", "", "", "", "EVM (%)", "", "", "", "", "", "", ""],
                "channels": [12, 34]
            }
        }
        for sheet_name in sheets:
            # print("sheet_name={}".format(sheet_name))
            json_config = self._gui_params["json_config"]["test_mode"][sheet_name]
            los = json_config["lo"]
            _if = json_config["if"][0]
            writing_list = []
            columns = sheet_template[sheet_name]["columns"]
            empty_tail = sheet_template[sheet_name]["empty_tail"]
            empty_head = sheet_template[sheet_name]["empty_head"]
            merge_start_row = sheet_template[sheet_name]["merge_start_row"]
            channels = sheet_template[sheet_name]["channels"]
            if "pre_row" in sheet_template[sheet_name].keys():
                writing_list.append(sheet_template[sheet_name]["pre_row"])
            b_1st_row = True
            data_row_len = 0
            for lo in los:
                for channel in channels:
                    data_row_len += 1
                    preset = [channel, lo, lo + _if]
                    if sheet_name == "tx_800mhz_atten":
                        atten = json_config["atten"][0]
                        preset.append(atten)
                    if b_1st_row:
                        row = [self._gui_params["udc_sn"]] + preset + empty_tail
                        b_1st_row = False
                    else:
                        row = empty_head + preset + empty_tail
                    # print("row={}".format(row))
                    writing_list.append(row)
            xlsx_data = pd.DataFrame(writing_list, columns=columns)
            self._logger.xlsx_write_sheet(file_path, xlsx_data, sheet_name)
            if "800mhz" in sheet_name:
                if "atten" in sheet_name:
                    self._logger.xlsx_merge_row(file_path, sheet_name, 2, 6, 1, 8)
                else:
                    self._logger.xlsx_merge_row(file_path, sheet_name, 2, 5, 1, 8)
            self._logger.xlsx_merge_row(file_path, sheet_name, merge_start_row, 1, data_row_len, 1)
        return file_path

    def stop(self):
        self._stop_thread = True

    
class mainwindow_customized(QtWidgets.QWidget):
    def __init__(self, the_core):
        super().__init__()
        self._the_core = the_core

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
            self._the_core.teardown()
            dialog.close()
            event.accept()
        else:
            event.ignore()

style_button_enable = "border: 2px; border-radius: 20px; background-color: #056FE2; color: white"
style_button_disable = "border: 1px solid; border-color: #056FE2; border-radius: 20px; background-color: #D7F0FF; color: #056FE2"

style_status_blue = "background-color : transparent; color : #056FE2"
style_status_orange = "background-color : transparent; color : orange"
style_status_lightgreen = "background-color : transparent; color : lightgreen"
style_status_lightblue = "background-color : transparent; color : lightblue"
style_status_red = "background-color : transparent; color : red"
style_status_lightgrey = "background-color : transparent; color : lightgrey"

class gui_udc_performance(object):
    def __init__(self):
        super().__init__()
        self._logger = logger
        self._sync = ats_sync()
        self._sync.except_notify = [False, ""]

        self._jsoner = jsoner
        # config_path = pather.gen_config_path("config_udc_performance.json")
        # self._json_config = self._jsoner.read_json_file(config_path)
        # print("self._json_config={}".format(self._json_config))

        self._the_core = ats_sequencer_udc_performance()
        
        self._udc_connected = False

        self._thread_worker = the_worker(self._the_core)
        
        self._thread_worker.signal_info.connect(self.updater_info)
        self._thread_worker.signal_termination.connect(self.worker_termination)
        self._thread_worker.signal_exception.connect(self.worker_exception)
        self._thread_worker.signal_popup.connect(self.popup_from_worker)
        self._form = mainwindow_customized(self._the_core)
        self.ui = ui_manager(self._form)
        self.setup_control()
        self._form.show()

        self.timer = QTimer(self._form)
        self.timer.timeout.connect(self.timer_update)

        if self._the_core.status_sg() is False:
            self.ui.behavior("device_error")
            self.ui.append_text_info("SG is offline")

        if self._the_core.status_sa() is False:
            self.ui.behavior("device_error")
            self.ui.append_text_info("SA is offline")

        self._udc_connected = False

        self.ui.behavior("ready")

    def popup_from_worker(self, info):
        popup_message_box("Setup", info)
        self._thread_worker.continue_from_gui()

    def timer_start(self):
        self.timer.start(1000)

    def timer_update(self):
        current_time = self.ui.LABEL_TIMER.text()
        current_minute, current_second = map(int, current_time.split(":"))
        
        if current_second < 59:
            current_second = current_second + 1
        else:
            current_second = 0
            current_minute = current_minute + 1
        self.ui.LABEL_TIMER.setText("{}:{}".format(current_minute, current_second))

    def timer_stop(self):
        self.timer.stop()

    def setup_control(self):
        self.ui.BTN_RUN.clicked.connect(self.btn_run)
        self.ui.BTN_ABORT.clicked.connect(self.btn_abort)
        self.ui.BTN_UDC_CONNECT.clicked.connect(self.btn_udc_connect)

    def set_gui_params(self):
        

        gui_params = {}

        gui_params["udc_type"] = "3748"

        if self.ui.radio_udc_type_2430.isChecked() is True:
            gui_params["udc_type"] = "2430"

        config_path = pather.gen_config_path("config_udc_performance_{}.json".format(gui_params["udc_type"]))
        self._json_config = self._jsoner.read_json_file(config_path)

        gui_params["json_config"] = self._json_config

        gui_params["udc_sn"] = self.ui.line_udc_sn.text()


        gui_params["test_direction"] = []
        for k, cb in self.ui.direction_checkboxes.items():
            if cb.isChecked() is True:
                gui_params["test_direction"].append(k.lower())
        if len(gui_params["test_direction"]) == 0:
            self.updater_info("No test direction is selected")
            return False

        gui_params["tx_mode"] = []
        for k, cb in self.ui.tx_mode_checkboxes.items():
            if cb.isChecked() is True:
                gui_params["tx_mode"].append(k.lower())
        if len(gui_params["tx_mode"]) == 0 and "tx" in gui_params["test_direction"]:
            self.updater_info("No tx mode is selected")
            return False

        gui_params["rx_mode"] = []
        for k, cb in self.ui.rx_mode_checkboxes.items():
            if cb.isChecked() is True:
                gui_params["rx_mode"].append(k.lower())
        if len(gui_params["rx_mode"]) == 0 and "rx" in gui_params["test_direction"]:
            self.updater_info("No rx mode is selected")
            return False

        gui_params["loopback_mode"] = []
        for k, cb in self.ui.loopback_mode_checkboxes.items():
            if cb.isChecked() is True:
                gui_params["loopback_mode"].append(k.lower())
        if len(gui_params["loopback_mode"]) == 0 and "loopback" in gui_params["test_direction"]:
            self.updater_info("No loopback mode is selected")
            return False

        gui_params["tx_channel"] = []
        for k, cb in self.ui.tx_channel_checkboxes.items():
            if cb.isChecked() is True:
                gui_params["tx_channel"].append(k.lower())
        if len(gui_params["tx_channel"]) == 0 and "tx" in gui_params["test_direction"]:
            self.updater_info("No tx channel is selected")
            return False

        gui_params["rx_channel"] = []
        for k, cb in self.ui.rx_channel_checkboxes.items():
            if cb.isChecked() is True:
                gui_params["rx_channel"].append(k.lower())
        if len(gui_params["rx_channel"]) == 0 and "rx" in gui_params["test_direction"]:
            self.updater_info("No rx channel is selected")
            return False

        gui_params["loopback_channel"] = []
        for k, cb in self.ui.loopback_channel_checkboxes.items():
            if cb.isChecked() is True:
                gui_params["loopback_channel"].append(k.lower())
        if len(gui_params["loopback_channel"]) == 0 and "loopback" in gui_params["test_direction"]:
            self.updater_info("No loopback channel is selected")
            return False

        

        self._thread_worker.set_gui_params(gui_params)
        self.gui_params = gui_params
        return True

    def btn_run(self):
        if self.set_gui_params() is False:
            return

        self._report_file_path = ask_new_or_existing(self._form)
        if self._report_file_path is None:
            self._report_file_path = self._thread_worker.write_excel_template()

        self.gui_params["report_file_path"] = self._report_file_path
        self._thread_worker.set_gui_params(self.gui_params)

        self.ui.LABEL_TIMER.setText("0:0")
        self._sync.udc_performance_abort = False
        self._sync.except_notify[0] = False
        self.ui.behavior("run")
        self.timer_start()
        self._thread_worker.start()

    def worker_termination(self):
        self.timer_stop()
        self.ui.behavior("run_done")

    def worker_exception(self):
        popup_message_box("error", "performing exception")
        self.btn_abort()

    def btn_abort(self):
        self.timer_stop()
        self._sync.udc_performance_abort = True
        self.ui.behavior("abort")
        if self._thread_worker.isRunning():
            dialog = message_dialog("Abort", "Aborting...", "blue", self._form)
            self._thread_worker.stop()
            self._thread_worker.wait()
            dialog.close()
        self.ui.behavior("abort_done")

    def updater_info(self, info):
        self.ui.append_text_info(info)

    def btn_udc_connect(self):
        if self.ui.BTN_UDC_CONNECT.text() == "Connect":
            dialog = message_dialog("COM port", "Connecting...", "#056FE2", self._form)
            self.ui.update_widget(self.ui.BTN_UDC_CONNECT, enable=False, text="Connecting...", style=style_button_disable)
            self.ui.update_widget(self.ui.LINE_UDC_COM, enable=False)
            com = self.ui.LINE_UDC_COM.text()
            self._udc_connected = self._the_core.udc_connect(com)
            self.udc_connect_result(self._udc_connected)
            dialog.close()
            if self._udc_connected is False:
                popup_message_box("Error", "comport connecting error")
        else:
            self._the_core.udc_disconnect()
            self._udc_connected = False
            self.ui.update_widget(self.ui.BTN_UDC_CONNECT, enable=True, text="Connect", style=style_button_enable)
            self.ui.update_widget(self.ui.LINE_UDC_COM, enable=True)
        self.ready_check()


    def udc_connect_result(self, bConnected):
        if bConnected is False:
            self.ui.update_widget(self.ui.BTN_UDC_CONNECT, enable=True, text="Connect", style=style_button_enable)
            self.ui.update_widget(self.ui.LINE_UDC_COM, enable=True)
        else:
            self.ui.update_widget(self.ui.BTN_UDC_CONNECT, enable=True, text="Disconnect", style=style_button_enable)
            self.ui.update_widget(self.ui.LINE_UDC_COM, enable=False)

    def ready_check(self):
        if self._udc_connected is True:
            self.ui.behavior("ready")
        else:
            self.ui.behavior("init")

class ui_manager(object):
    def __init__(self, form):
        self._logger = logger
        self._sync = ats_sync()
        self._form = form
        self.udc_type = {"2430", "3748"}
        self.setup_ui()
        
    def setup_ui(self):
        self.width = 1300
        self.height = 1000
        self.font = QtGui.QFont()
        self.font.setFamily("Century Gothic")
        self.font.setBold(True)
        self.font.setItalic(False)
        self.font.setWeight(75)
        self.font.setPixelSize(14)
        self._form.setFixedWidth(self.width)
        self._form.setFixedHeight(self.height)
        self._form.setStyleSheet("background-color : #E6E6E6;")
        icon_path = pather.gen_base_path("aethertek_icon.png")
        self._form.setWindowIcon(QtGui.QIcon(icon_path))
        Aethertek_fig_path = pather.gen_base_path("Aethertek.png")
        self.LABEL_FIG = QtWidgets.QLabel(self._form)
        self.LABEL_FIG.setGeometry(QtCore.QRect(1000, 60, 200, 60))
        self.LABEL_FIG.setScaledContents(True)
        self.LABEL_FIG.setPixmap(QtGui.QPixmap(Aethertek_fig_path))
        self.font.setPixelSize(16)


        group_devices = QtWidgets.QGroupBox("Device", self._form)
        group_devices.setGeometry(5,160,600,160)
        group_devices.setFont(self.font)
        group_devices.setStyleSheet("border: 1px solid grey; background-color : transparent; border-radius: 15px;")
        group_devices.lower()

        self.LABEL_UDC_COM = QtWidgets.QLabel('UDC:', self._form)
        self.LABEL_UDC_COM.setGeometry(10, 180, 100, 40) 
        self.LABEL_UDC_COM.setFont(self.font)     
        self.LINE_UDC_COM = QtWidgets.QLineEdit('', self._form)
        self.LINE_UDC_COM.setGeometry(130, 180, 100, 40)
        self.LINE_UDC_COM.setValidator(QIntValidator())
        self.LINE_UDC_COM.setText("13")
        self.BTN_UDC_CONNECT = QtWidgets.QPushButton('Connect', self._form)
        self.BTN_UDC_CONNECT.setGeometry(240, 180, 120, 40)
        self.BTN_UDC_CONNECT.setFont(self.font)

        self.label_udc_sn = QtWidgets.QLabel('SN:', self._form)
        self.label_udc_sn.setGeometry(10, 225, 100, 40) 
        self.label_udc_sn.setFont(self.font)     
        self.line_udc_sn = QtWidgets.QLineEdit('', self._form)
        self.line_udc_sn.setGeometry(130, 225, 230, 40)
        self.line_udc_sn.setText("000")

        self.label_udc_type = QtWidgets.QLabel('UDC Type:', self._form)
        self.label_udc_type.setGeometry(10, 270, 160, 40)
        self.label_udc_type.setFont(self.font)
        self.group_button_udc_type = QtWidgets.QButtonGroup(self._form)
        self.radio_udc_type_2430 = QtWidgets.QRadioButton("2430", self._form)
        self.radio_udc_type_3748 = QtWidgets.QRadioButton("3748", self._form)
        self.radio_udc_type_2430.setGeometry(220, 270, 70, 40)
        self.radio_udc_type_3748.setGeometry(300, 270, 70, 40)
        self.radio_udc_type_2430.setFont(self.font)
        self.radio_udc_type_3748.setFont(self.font)
        self.group_button_udc_type.addButton(self.radio_udc_type_2430)
        self.group_button_udc_type.addButton(self.radio_udc_type_3748)
        self.radio_udc_type_3748.setChecked(True)
        self.radio_udc_type_2430.setChecked(True)

        

        group_test_items = QtWidgets.QGroupBox("Test Items", self._form)
        group_test_items.setGeometry(5,330,600,500)
        group_test_items.setFont(self.font)
        group_test_items.setStyleSheet("border: 1px solid grey; background-color : transparent; border-radius: 15px;")
        group_test_items.lower()

        direction_list = ["TX", "RX", "LoopBack"]
        self.direction_checkboxes = {}
        for row, direction in enumerate(direction_list):
            cb = QtWidgets.QCheckBox(direction, self._form)
            cb.setFont(self.font)
            cb.setStyleSheet("QCheckBox { background-color: transparent; border: none; }")
            cb.setGeometry(10, 350+row*150, 180, 40)
            cb.clicked.connect(self.on_direction_clicked)
            self.direction_checkboxes[direction] = cb

        tx_mode_list = ["400MHz", "800MHz", "800MHz_Atten"]
        self.tx_mode_checkboxes = {}
        for col, mode in enumerate(tx_mode_list):
            cb = QtWidgets.QCheckBox(mode, self._form)
            cb.setFont(self.font)
            cb.setStyleSheet("QCheckBox { background-color: transparent; border: none; }")
            cb.setGeometry(80+col*160, 380, 150, 40)
            self.tx_mode_checkboxes[mode] = cb

        rx_mode_list = ["400MHz", "800MHz"]
        self.rx_mode_checkboxes = {}
        for col, mode in enumerate(rx_mode_list):
            cb = QtWidgets.QCheckBox(mode, self._form)
            cb.setFont(self.font)
            cb.setStyleSheet("QCheckBox { background-color: transparent; border: none; }")
            cb.setGeometry(80+col*160, 530, 150, 40)
            self.rx_mode_checkboxes[mode] = cb

        loopback_mode_list = ["800MHz"]
        self.loopback_mode_checkboxes = {}
        for col, mode in enumerate(loopback_mode_list):
            cb = QtWidgets.QCheckBox(mode, self._form)
            cb.setFont(self.font)
            cb.setStyleSheet("QCheckBox { background-color: transparent; border: none; }")
            cb.setGeometry(80+col*160, 680, 150, 40)
            self.loopback_mode_checkboxes[mode] = cb

        tx_channel_list = ["1", "2", "3", "4"]
        self.tx_channel_checkboxes = {}
        for col, channel in enumerate(tx_channel_list):
            cb = QtWidgets.QCheckBox(channel, self._form)
            cb.setFont(self.font)
            cb.setStyleSheet("QCheckBox { background-color: transparent; border: none; }")
            cb.setGeometry(80+col*80, 430, 100, 40)
            self.tx_channel_checkboxes[channel] = cb

        rx_channel_list = ["1", "2", "3", "4"]
        self.rx_channel_checkboxes = {}
        for col, channel in enumerate(rx_channel_list):
            cb = QtWidgets.QCheckBox(channel, self._form)
            cb.setFont(self.font)
            cb.setStyleSheet("QCheckBox { background-color: transparent; border: none; }")
            cb.setGeometry(80+col*80, 580, 100, 40)
            self.rx_channel_checkboxes[channel] = cb

        loopback_channel_list = ["12", "34"]
        self.loopback_channel_checkboxes = {}
        for col, channel in enumerate(loopback_channel_list):
            cb = QtWidgets.QCheckBox(channel, self._form)
            cb.setFont(self.font)
            cb.setStyleSheet("QCheckBox { background-color: transparent; border: none; }")
            cb.setGeometry(80+col*80, 730, 100, 40)
            self.loopback_channel_checkboxes[channel] = cb
        
        self.on_direction_clicked()

        self.BTN_RUN = QtWidgets.QPushButton(self._form)
        self.BTN_RUN.setGeometry(QtCore.QRect(1000, 930, 100, 40))
        self.BTN_RUN.setFont(self.font)
        self.BTN_ABORT = QtWidgets.QPushButton(self._form)
        self.BTN_ABORT.setGeometry(QtCore.QRect(1120, 930, 100, 40))
        self.BTN_ABORT.setFont(self.font)


        self.BTN_RUN.setStyleSheet('border: 2px; border-radius: 20px; background-color: #056FE2; color: white')
        self.BTN_ABORT.setStyleSheet('border: 2px; border-radius: 20px; background-color: #056FE2; color: white')



        self.LABEL_UDC_COM.setStyleSheet("background-color : transparent; color : #6D6E71")
        # self.label_lo_start.setStyleSheet("background-color : transparent; color : #6D6E71")
        # self.label_lo_end.setStyleSheet("background-color : transparent; color : #6D6E71")
        # self.label_lo_step.setStyleSheet("background-color : transparent; color : #6D6E71")
        self.label_udc_type.setStyleSheet("background-color : transparent; color : #6D6E71")
        self.label_udc_sn.setStyleSheet("background-color : transparent; color : #6D6E71")

        self.LINE_UDC_COM.setStyleSheet('border: 1px solid; border-radius: 20px; border-color: #056FE2')
        # self.line_lo_start.setStyleSheet('border: 1px solid; border-radius: 20px; border-color: #056FE2')
        # self.line_lo_end.setStyleSheet('border: 1px solid; border-radius: 20px; border-color: #056FE2')
        # self.line_lo_step.setStyleSheet('border: 1px solid; border-radius: 20px; border-color: #056FE2')
        # self.line_if.setStyleSheet('border: 1px solid; border-radius: 20px; border-color: #056FE2')
        self.line_udc_sn.setStyleSheet('border: 1px solid; border-radius: 20px; border-color: #056FE2')

        self.BTN_UDC_CONNECT.setStyleSheet('border: 2px; border-radius: 20px; background-color: #056FE2; color: white')

        self.TEXT_INFO = QtWidgets.QTextEdit(self._form)
        self.TEXT_INFO.setGeometry(QtCore.QRect(620, 160, 600, 740))
        self.TEXT_INFO.setFont(self.font)
        self.TEXT_INFO.setReadOnly(True)
        self.TEXT_INFO.setStyleSheet("border: 2px; border-radius: 10px; background-color: palette(base)")


        self.LABEL_TIMER = QtWidgets.QLabel("0:0", self._form)
        self.LABEL_TIMER.setGeometry(300, 80, 100, 40)
        self.LABEL_TIMER.setFont(self.font)
        self.LABEL_TIMER.setStyleSheet("background-color : transparent; color : #6D6E71")
        
        
        self.status_font = QtGui.QFont()
        self.status_font.setFamily("Century Gothic")
        self.status_font.setBold(True)
        self.status_font.setItalic(False)
        self.status_font.setWeight(75)
        self.status_font.setPixelSize(64)
        

        self.LABEL_STATUS = QtWidgets.QLabel("", self._form)
        self.LABEL_STATUS.setGeometry(10, 50, 280, 80)
        self.LABEL_STATUS.setFont(self.status_font)
        self.LABEL_STATUS.setAlignment(Qt.AlignCenter)
        self.LABEL_STATUS.setStyleSheet("background-color : transparent; color : #6D6E71")

        self.set_text()
        self.behavior("init")

    def on_direction_clicked(self):
        for direction, direction_cb in self.direction_checkboxes.items():
            if direction.lower() == "tx":
                if direction_cb.isChecked():
                    for cb in self.tx_mode_checkboxes.values():
                        cb.setEnabled(True)
                    for cb in self.tx_channel_checkboxes.values():
                        cb.setEnabled(True)
                else:
                    for cb in self.tx_mode_checkboxes.values():
                        cb.setEnabled(False)
                    for cb in self.tx_channel_checkboxes.values():
                        cb.setEnabled(False)
            elif direction.lower() == "rx":
                if direction_cb.isChecked():
                    for cb in self.rx_mode_checkboxes.values():
                        cb.setEnabled(True)
                    for cb in self.rx_channel_checkboxes.values():
                        cb.setEnabled(True)
                else:
                    for cb in self.rx_mode_checkboxes.values():
                        cb.setEnabled(False)
                    for cb in self.rx_channel_checkboxes.values():
                        cb.setEnabled(False)
            elif direction.lower() == "loopback":
                if direction_cb.isChecked():
                    for cb in self.loopback_mode_checkboxes.values():
                        cb.setEnabled(True)
                    for cb in self.loopback_channel_checkboxes.values():
                        cb.setEnabled(True)
                else:
                    for cb in self.loopback_mode_checkboxes.values():
                        cb.setEnabled(False)
                    for cb in self.loopback_channel_checkboxes.values():
                        cb.setEnabled(False)


    def set_text(self):
        self._form.setWindowTitle("UDC Performance")
        self.BTN_RUN.setText("Run")
        self.BTN_ABORT.setText("Abort")

    def update_widget(self, ui, enable=True, text=None, style=None):
        assert ui is not None
        if text is not None:
            assert isinstance(text, str)
            ui.setText(text)
        if enable is not None:
            ui.setEnabled(enable)
        if style is not None:
            ui.setStyleSheet(style)

    def behavior(self, scenario):
        if scenario == "run":
            self.update_widget(self.BTN_ABORT, enable=True, style=style_button_enable)
            self.update_widget(self.BTN_RUN, enable=False, style=style_button_disable)
            self.TEXT_INFO.clear()
            self.update_widget(self.LABEL_STATUS, style=style_status_blue, text="Running")
            self.update_widget(self.BTN_UDC_CONNECT, enable=False, style=style_button_disable)
        elif scenario == "run_done":
            self.update_widget(self.BTN_ABORT, enable=False, style=style_button_disable)
            self.update_widget(self.BTN_RUN, enable=True, style=style_button_enable)
            if self._sync.except_notify[0] is True:
                self.update_widget(self.LABEL_STATUS, style=style_status_red, text="Error")
                self._sync.except_notify[0] = False
            elif self._sync.udc_performance_abort is True:
                pass
            else:
                self.update_widget(self.LABEL_STATUS, style=style_status_lightgreen, text="Finished")
            self.update_widget(self.BTN_UDC_CONNECT, enable=True, style=style_button_enable)
        elif scenario == "ready":
            self.update_widget(self.BTN_ABORT, enable=False, style=style_button_disable)
            self.update_widget(self.BTN_RUN, enable=True, style=style_button_enable)
            self.update_widget(self.LABEL_STATUS, style=style_status_lightblue, text="Ready")
            self.update_widget(self.BTN_UDC_CONNECT, enable=True, style=style_button_enable)
        elif scenario == "init":
            self.update_widget(self.BTN_ABORT, enable=False, style=style_button_disable)
            self.update_widget(self.BTN_RUN, enable=False, style=style_button_disable)
            self.update_widget(self.LABEL_STATUS, style=style_status_lightgrey, text="Offline")
            self.update_widget(self.BTN_UDC_CONNECT, enable=True, style=style_button_enable)
        elif scenario == "abort":
            self.update_widget(self.BTN_ABORT, enable=False, style=style_button_disable)
            self.update_widget(self.BTN_RUN, enable=False, style=style_button_disable)
            self.update_widget(self.LABEL_STATUS, style=style_status_orange, text="Aborting")
        elif scenario == "abort_done":
            self.update_widget(self.BTN_ABORT, enable=False, style=style_button_disable)
            self.update_widget(self.BTN_RUN, enable=True, style=style_button_enable)
            self.update_widget(self.LABEL_STATUS, style=style_status_orange, text="Abort")
            self.update_widget(self.BTN_UDC_CONNECT, enable=True, style=style_button_enable)
        elif scenario == "device_error":
            self.update_widget(self.BTN_ABORT, enable=False, style=style_button_disable)
            self.update_widget(self.BTN_RUN, enable=False, style=style_button_disable)
            self.update_widget(self.BTN_UDC_CONNECT, enable=False, style=style_button_disable)
            self.update_widget(self.LABEL_STATUS, style=style_status_lightgrey, text="Error")
    
    def append_text_info(self, info):
        current_time = datetime.datetime.now()
        timestamp = current_time.strftime("%Y_%m_%d_%H_%M_%S")
        self.TEXT_INFO.append(f"{timestamp}:    {info}\n")




