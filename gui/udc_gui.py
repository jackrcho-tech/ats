# -*- coding: utf-8 -*-

import platform
import os 
import datetime
import numpy as np
import csv

from PyQt5.QtCore import QTimer, QThread, pyqtSignal, Qt
from PyQt5 import QtCore, QtGui, QtWidgets
from PyQt5.QtGui import QIntValidator, QDoubleValidator
from PyQt5.QtWidgets import QApplication, QMainWindow, QTabWidget, QWidget, QFileDialog

from tool.logger import logger
from tool.pather import pather

from gui.gui_template import message_dialog, popup_message_box

from logic.ats_sync import ats_sync
from logic.ats_sequencer_udc_0508 import ats_sequencer_udc_0508

from config.ats_params_udc import ats_params_udc

style_button_enable = "border: 2px; border-radius: 20px; background-color: #056FE2; color: white"
style_button_disable = "border: 1px solid; border-color: #056FE2; border-radius: 20px; background-color: #D7F0FF; color: #056FE2"

MAGIC_OVERHEAD = 0.1


class udc_worker(QThread):
    def __init__(self, udc_sequence):
        super().__init__()
        self._logger = logger
        self._sync = ats_sync()
        self._params = ats_params_udc()
        self._udc_sequence = udc_sequence
    
    update_signal_info = pyqtSignal(str)
    update_signal_finish = pyqtSignal(str)

    def run(self):
        self.update_signal_info.emit("Testing start")
        config = {}
        config["mode"] = self._params.mode.lower()
        config["direction"] = self._params.channel.lower()
        config["sn"] = self._params.sn
        self._udc_sequence.init_instrument(config)

        csv_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
        csv_title = "ats_udc_{}_{}".format(config["sn"], config["direction"])
        
        results_to_write = []
        row = ["udc(GHz)", "sg(GHz)", "sa(GHz)", "amplitude(dBm)", "EVM(%)", "power(dBm)"]
        results_to_write.append(row)

        config_freq = {}
        if "tx" in config["direction"]:
            for freq_lo in np.arange(self._params.lo_min, self._params.lo_max+MAGIC_OVERHEAD, self._params.lo_step):
                config_freq["freq_lo"] = freq_lo
                for freq_if in np.arange(self._params.if_min, self._params.if_max+MAGIC_OVERHEAD, self._params.if_step):
                    freq_rf = freq_if + freq_lo
                    config_freq["freq_gen"] = freq_if
                    config_freq["freq_meas"] = freq_rf
                    freq_limit = freq_if + freq_lo
                    if freq_limit >= self._params.rf_min and freq_limit <= self._params.rf_max:
                        for amp in np.arange(self._params.amp_min, self._params.amp_max+MAGIC_OVERHEAD, self._params.amp_step):
                            config_freq["amp"] = amp
                            results = self._udc_sequence.measure_power_evm(config_freq)
                            row = [freq_lo, freq_if, freq_rf, amp, results["evm"], results["power"]]
                            results_to_write.append(row)
                            info = "\n\n{}, udc={}GHz, sg={}GHz, sa={}GHz, amp={}dBm\r\nEVM={}%, power={}dBm".format(config["direction"], freq_lo, freq_if, freq_rf, amp, results["evm"], results["power"])
                            self.update_signal_info.emit(info)
            csv_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
            self._logger.csv(csv_title, csv_time, results_to_write)
            results_to_write = []
        elif "rx" in config["direction"]:
            for freq_lo in np.arange(self._params.lo_min, self._params.lo_max+MAGIC_OVERHEAD, self._params.lo_step):
                config_freq["freq_lo"] = freq_lo
                for freq_rf in np.arange(self._params.rf_min, self._params.rf_max+MAGIC_OVERHEAD, self._params.rf_step):
                    freq_if = freq_rf - freq_lo
                    config_freq["freq_gen"] = freq_rf
                    config_freq["freq_meas"] = freq_if
                    freq_limit = freq_if + freq_lo
                    if freq_if >= self._params.if_min and freq_if <= self._params.if_max:
                        for amp in np.arange(self._params.amp_min, self._params.amp_max+MAGIC_OVERHEAD, self._params.amp_step):
                            config_freq["amp"] = amp
                            results = self._udc_sequence.measure_power_evm(config_freq)
                            row = [freq_lo, freq_if, freq_rf, amp, results["evm"], results["power"]]
                            results_to_write.append(row)
                            info = "\n\n{}, udc={}GHz, sg={}GHz, sa={}GHz, amp={}dBm\r\nEVM={}%, power={}dBm".format(config["direction"], freq_lo, freq_if, freq_rf, amp, results["evm"], results["power"])
                            self.update_signal_info.emit(info)
            csv_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
            self._logger.csv(csv_title, csv_time, results_to_write)
            results_to_write = []

        self._udc_sequence.teardown()
        self.update_signal_info.emit("Run done")
        self.update_signal_finish.emit("run_done")

    def stop(self):
        self._stop_thread = True
        

class udc_gui(QMainWindow):
    def __init__(self):
        super().__init__()
        self._logger = logger
        self._sync = ats_sync()
        self._params = ats_params_udc()

        try: 
            self._udc_sequence = ats_sequencer_udc_0508([])
        except:
            print("UDC sequence lauch failed")
            # return
        
        self.udc_release = ["UDC3748", "UDC0508"]
        self.udc_mode = ["None", "GPS", "External", "Internal"]
        self.udc_channel = ["tx1", "tx2", "tx3", "tx4", "rx1", "rx2", "rx3", "rx4"]
        
        self._thread_udc_worker = udc_worker(self._udc_sequence)
        self._thread_udc_worker.update_signal_info.connect(self.append_info)
        self._thread_udc_worker.update_signal_finish.connect(self.ui_behavior)
        
        #UI
        self.setup_ui()
        self.dict_config_ui_widgets()
        self.ui_behavior("init")
        # self.ui_behavior("ready") # for dev 
        self.show()
    
    def read_csv_config(self):
        log_path = pather.log_path()
        file_type = "CSV UTF-8 (*.csv)"
        filename, _ = QFileDialog.getOpenFileName(self, 'Open File', log_path, file_type)
        config_csv = {}
        if filename:
            with open(filename, mode = 'r', newline='') as csv_file:
                csv_reader = csv.reader(csv_file)
                header = next(csv_reader)
                for row in csv_reader:
                    config_csv[row[0]] = []
                    for column in range(1, len(row)):
                        if len(row[column]) > 0:
                            config_csv[row[0]].append(row[column])
        return config_csv

    def read_ui_config(self):
        csv_list = []
        row = ["config_item", "config"]
        csv_list.append(row)
        for key, value in self.dict_ui_line_widgets.items():
            config = [key, value.text()]
            csv_list.append(config)
        
        for key,value in self.dict_ui_combobox_widgets.items():
            config = [key, value.currentText()]
            csv_list.append(config)
        return csv_list

    def setup_ui(self):
        self.central_widget = QWidget(self)
        self.setCentralWidget(self.central_widget)
        self.setWindowTitle("UDC")

        self.width = 960
        self.height = 640
        self.font = QtGui.QFont()
        self.font.setFamily("Century Gothic")
        self.font.setBold(True)
        self.font.setItalic(False)
        self.font.setWeight(75)
        self.font.setPixelSize(14)
        self.setFixedHeight(self.height)
        self.setFixedWidth(self.width)
        
        icon_path = pather.gen_base_path("aethertek_icon.png")
        self.setWindowIcon(QtGui.QIcon(icon_path))
        logo_path = pather.gen_base_path("Aethertek.png")
        label_logo = QtWidgets.QLabel(self.central_widget)
        label_logo.setGeometry(QtCore.QRect(40, 10, 150, 50))
        label_logo.setScaledContents(True)
        label_logo.setPixmap(QtGui.QPixmap(logo_path))

        self.label_sg_ip = QtWidgets.QLabel('SG IP:', self.central_widget)
        self.label_sg_ip.setGeometry(50, 230, 100, 40)
        self.label_sg_ip.setFont(self.font)
        self.line_sg_ip = QtWidgets.QLineEdit('', self.central_widget)
        self.line_sg_ip.setGeometry(160, 230, 200, 40)
        self.line_sg_ip.setFont(self.font)
        self.btn_sg_connect = QtWidgets.QPushButton('Connect', self.central_widget)
        self.btn_sg_connect.setGeometry(370, 230, 90, 40)
        self.btn_sg_connect.setFont(self.font)

        self.label_sa_ip = QtWidgets.QLabel('SA IP:', self.central_widget)
        self.label_sa_ip.setGeometry(50, 280, 100, 40)
        self.label_sa_ip.setFont(self.font)
        self.line_sa_ip = QtWidgets.QLineEdit('', self.central_widget)
        self.line_sa_ip.setGeometry(160, 280, 200, 40)
        self.line_sa_ip.setFont(self.font)
        self.btn_sa_connect = QtWidgets.QPushButton('Connect', self.central_widget)
        self.btn_sa_connect.setGeometry(370, 280, 90, 40)
        self.btn_sa_connect.setFont(self.font)

        label_product = QtWidgets.QLabel('Product:', self.central_widget)
        label_product.setGeometry(50, 330, 100, 40)
        label_product.setFont(self.font)
        self.combobox_product = QtWidgets.QComboBox(self.central_widget)
        self.combobox_product.setGeometry(160, 330, 90, 40)
        for product in self.udc_release:
            self.combobox_product.addItem(product)
        self.combobox_product.setFont(self.font)

        self.label_udc_com = QtWidgets.QLabel('COM:', self.central_widget)
        self.label_udc_com.setGeometry(260, 330, 50, 40)
        self.label_udc_com.setFont(self.font)
        self.line_udc_com = QtWidgets.QLineEdit('', self.central_widget)
        self.line_udc_com.setGeometry(320, 330, 40, 40)
        self.line_udc_com.setFont(self.font)
        self.btn_udc_connect = QtWidgets.QPushButton('Connect', self.central_widget)
        self.btn_udc_connect.setGeometry(370, 330, 90, 40)
        self.btn_udc_connect.setFont(self.font)

        label_mode = QtWidgets.QLabel('Mode:', self.central_widget)
        label_mode.setGeometry(50, 380, 100, 40)
        label_mode.setFont(self.font)
        self.combobox_mode = QtWidgets.QComboBox(self.central_widget)
        self.combobox_mode.setGeometry(160, 380, 90, 40)
        for mode in self.udc_mode:
            self.combobox_mode.addItem(mode)
        self.combobox_mode.setFont(self.font)
        self.combobox_mode.setEnabled(False)

        label_channel = QtWidgets.QLabel('Channel:', self.central_widget)
        label_channel.setGeometry(50, 430, 100, 40)
        label_channel.setFont(self.font)
        self.combobox_channel = QtWidgets.QComboBox(self.central_widget)
        self.combobox_channel.setGeometry(160, 430, 90, 40)
        for channel in self.udc_channel:
            self.combobox_channel.addItem(channel.upper())
        self.combobox_channel.setFont(self.font)

        label_sn = QtWidgets.QLabel('SN:', self.central_widget)
        label_sn.setGeometry(50, 480, 100, 40)
        label_sn.setFont(self.font)
        self.line_sn = QtWidgets.QLineEdit('', self.central_widget)
        self.line_sn.setGeometry(160, 480, 90, 40)
        self.line_sn.setFont(self.font)
        self.line_sn.setValidator(QIntValidator())

        self.label_rf_min = QtWidgets.QLabel('RF MIN:', self.central_widget)
        self.label_rf_min.setGeometry(550, 230, 100, 40)
        self.label_rf_min.setFont(self.font)
        self.line_rf_min = QtWidgets.QLineEdit('', self.central_widget)
        self.line_rf_min.setGeometry(620, 230, 75, 40)
        self.line_rf_min.setFont(self.font)
        self.line_rf_min.setValidator(QDoubleValidator())

        self.label_rf_max = QtWidgets.QLabel('RF MAX:', self.central_widget)
        self.label_rf_max.setGeometry(720, 230, 100, 40)
        self.label_rf_max.setFont(self.font)
        self.line_rf_max = QtWidgets.QLineEdit('', self.central_widget)
        self.line_rf_max.setGeometry(790, 230, 75, 40)
        self.line_rf_max.setFont(self.font)
        self.line_rf_max.setValidator(QDoubleValidator())

        label_rf_step = QtWidgets.QLabel('RF STEP:', self.central_widget)
        label_rf_step.setGeometry(550, 280, 100, 40)
        label_rf_step.setFont(self.font)
        self.line_rf_step = QtWidgets.QLineEdit('', self.central_widget)
        self.line_rf_step.setGeometry(620, 280, 75, 40)
        self.line_rf_step.setFont(self.font)
        self.line_rf_step.setValidator(QIntValidator())
        
        self.label_if_min = QtWidgets.QLabel('IF MIN:', self.central_widget)
        self.label_if_min.setGeometry(550, 330, 100, 40)
        self.label_if_min.setFont(self.font)
        self.line_if_min = QtWidgets.QLineEdit('', self.central_widget)
        self.line_if_min.setGeometry(620, 330, 75, 40)
        self.line_if_min.setFont(self.font)
        self.line_if_min.setValidator(QDoubleValidator())

        self.label_if_max = QtWidgets.QLabel('IF MAX:', self.central_widget)
        self.label_if_max.setGeometry(720, 330, 100, 40)
        self.label_if_max.setFont(self.font)
        self.line_if_max = QtWidgets.QLineEdit('', self.central_widget)
        self.line_if_max.setGeometry(790, 330, 75, 40)
        self.line_if_max.setFont(self.font)
        self.line_if_max.setValidator(QDoubleValidator())

        label_if_step = QtWidgets.QLabel('IF STEP:', self.central_widget)
        label_if_step.setGeometry(550, 380, 100, 40)
        label_if_step.setFont(self.font)
        self.line_if_step = QtWidgets.QLineEdit('', self.central_widget)
        self.line_if_step.setGeometry(620, 380, 75, 40)
        self.line_if_step.setFont(self.font)
        self.line_if_step.setValidator(QIntValidator())

        self.label_lo_min = QtWidgets.QLabel('LO MIN:', self.central_widget)
        self.label_lo_min.setGeometry(550, 430, 100, 40)
        self.label_lo_min.setFont(self.font)
        self.line_lo_min = QtWidgets.QLineEdit('', self.central_widget)
        self.line_lo_min.setGeometry(620, 430, 75, 40)
        self.line_lo_min.setFont(self.font)
        self.line_lo_min.setValidator(QDoubleValidator())

        self.label_lo_max = QtWidgets.QLabel('LO MAX:', self.central_widget)
        self.label_lo_max.setGeometry(720, 430, 100, 40)
        self.label_lo_max.setFont(self.font)
        self.line_lo_max = QtWidgets.QLineEdit('', self.central_widget)
        self.line_lo_max.setGeometry(790, 430, 75, 40)
        self.line_lo_max.setFont(self.font)
        self.line_lo_max.setValidator(QDoubleValidator())

        label_lo_step = QtWidgets.QLabel('LO STEP:', self.central_widget)
        label_lo_step.setGeometry(550, 480, 100, 40)
        label_lo_step.setFont(self.font)
        self.line_lo_step = QtWidgets.QLineEdit('', self.central_widget)
        self.line_lo_step.setGeometry(620, 480, 75, 40)
        self.line_lo_step.setFont(self.font)
        self.line_lo_step.setValidator(QIntValidator())

        self.label_amp_min = QtWidgets.QLabel('AMP MIN:', self.central_widget)
        self.label_amp_min.setGeometry(550, 530, 100, 40)
        self.label_amp_min.setFont(self.font)
        self.line_amp_min = QtWidgets.QLineEdit('', self.central_widget)
        self.line_amp_min.setGeometry(620, 530, 75, 40)
        self.line_amp_min.setFont(self.font)
        self.line_amp_min.setValidator(QDoubleValidator())

        self.label_amp_max = QtWidgets.QLabel('AMP MAX:', self.central_widget)
        self.label_amp_max.setGeometry(720, 530, 100, 40)
        self.label_amp_max.setFont(self.font)
        self.line_amp_max = QtWidgets.QLineEdit('', self.central_widget)
        self.line_amp_max.setGeometry(790, 530, 75, 40)
        self.line_amp_max.setFont(self.font)
        self.line_amp_max.setValidator(QDoubleValidator())

        label_amp_step = QtWidgets.QLabel('AMP STEP:', self.central_widget)
        label_amp_step.setGeometry(550, 580, 100, 40)
        label_amp_step.setFont(self.font)
        self.line_amp_step = QtWidgets.QLineEdit('', self.central_widget)
        self.line_amp_step.setGeometry(620, 580, 75, 40)
        self.line_amp_step.setFont(self.font)
        self.line_amp_step.setValidator(QIntValidator())

        self.btn_run = QtWidgets.QPushButton('Test', self.central_widget)
        self.btn_run.setGeometry(670, 50, 100, 40)
        self.btn_run.setFont(self.font)

        self.btn_abort = QtWidgets.QPushButton('Abort', self.central_widget)
        self.btn_abort.setGeometry(780, 50, 100, 40)
        self.btn_abort.setFont(self.font)

        label_info = QtWidgets.QLabel('Info', self.central_widget)
        label_info.setGeometry(50,65,50,40)
        label_info.setFont(self.font)
        self.text_info = QtWidgets.QTextEdit(self.central_widget)
        self.text_info.setGeometry(50,100,830,100)
        self.text_info.setFont(self.font)
        self.text_info.setReadOnly(True)

        self.btn_save_csv = QtWidgets.QPushButton("Save Config", self.central_widget)
        self.btn_save_csv.setGeometry(370, 530, 90, 40)
        self.btn_save_csv.setFont(self.font)

        self.btn_load_csv = QtWidgets.QPushButton("Load Config", self.central_widget)
        self.btn_load_csv.setGeometry(370, 580, 90, 40)
        self.btn_load_csv.setFont(self.font)

        self.btn_run.setStyleSheet(style_button_enable)
        self.btn_abort.setStyleSheet(style_button_disable)
        self.btn_udc_connect.setStyleSheet(style_button_enable)
        self.btn_sa_connect.setStyleSheet(style_button_enable)
        self.btn_sg_connect.setStyleSheet(style_button_enable)
        self.btn_save_csv.setStyleSheet(style_button_enable)
        self.btn_load_csv.setStyleSheet(style_button_enable)

        self.btn_run.clicked.connect(self.action_btn_run)
        self.btn_abort.clicked.connect(self.action_btn_abort)
        self.btn_sg_connect.clicked.connect(self.action_btn_sg_connect)
        self.btn_sa_connect.clicked.connect(self.action_btn_sa_connect)
        self.btn_udc_connect.clicked.connect(self.action_btn_udc_connect)
        self.btn_load_csv.clicked.connect(self.action_btn_csv_load)
        self.btn_save_csv.clicked.connect(self.action_btn_csv_save)

    def set_params(self):
        self._params.rf_min = (float)(self.line_rf_min.text())
        self._params.rf_max = (float)(self.line_rf_max.text())
        self._params.rf_step = (int)(self.line_rf_step.text())
        self._params.if_min = (float)(self.line_if_min.text())
        self._params.if_max = (float)(self.line_if_max.text())
        self._params.if_step = (int)(self.line_if_step.text())
        self._params.lo_min = (float)(self.line_lo_min.text())
        self._params.lo_max = (float)(self.line_lo_max.text())
        self._params.lo_step = (int)(self.line_lo_step.text())
        self._params.amp_min = (float)(self.line_amp_min.text())
        self._params.amp_max = (float)(self.line_amp_max.text())
        self._params.amp_step = (int)(self.line_amp_step.text())
        self._params.mode = self.combobox_mode.currentText()
        self._params.channel = self.combobox_channel.currentText()
        self._params.sn = self.line_sn.text()

    def ui_behavior(self, scenario):
        if scenario == "run":
            self.update_widget(self.btn_run, enable=False, style=style_button_disable)
            self.update_widget(self.btn_abort, enable=True, style=style_button_enable)
        elif scenario == "run_done":
            self.update_widget(self.btn_run, enable=True, style=style_button_enable)
            self.update_widget(self.btn_abort, enable=False, style=style_button_disable)
        elif scenario == "ready":
            self.update_widget(self.btn_run, enable=True, style=style_button_enable)
            self.update_widget(self.btn_abort, enable=False, style=style_button_disable)
        elif scenario == "init":
            self.update_widget(self.btn_run, enable=False, style=style_button_disable)
            self.update_widget(self.btn_abort, enable=False, style=style_button_disable)
        elif scenario == "abort":
            self.update_widget(self.btn_run, enable=False, style=style_button_disable)
            self.update_widget(self.btn_abort, enable=False, style=style_button_disable)
        elif scenario == "abort_done":
            self.update_widget(self.btn_run, enable=True, style=style_button_enable)
            self.update_widget(self.btn_abort, enable=False, style=style_button_disable)

    def action_btn_abort(self):
        self._sync.udc_abort = True
        self.ui_behavior("abort")
        if self._thread_udc_worker.isRunning():
            self._thread_udc_worker.stop()
            self._thread_udc_worker.wait()
        self.ui_behavior("abort_done")

    def action_btn_run(self):
        self._sync.udc_abort = False
        if self.config_check() is True:
            self.set_params()
            self.ui_behavior("run")
            self._thread_udc_worker.start()

    def action_btn_sg_connect(self):
        self.sg_resource_ip = self.line_sg_ip.text()
        dialog = message_dialog("SG", "Connecting...", "#056FE2", self)
        self.update_widget(self.btn_sg_connect, enable=False, text="Connecting...")
        self.update_widget(self.line_sg_ip, enable=False)
        exception_occurred = False
        exception_info = ""
        try: 
            self.sg_connected = self._udc_sequence.sg_connect(self.sg_resource_ip)
        except Exception as e:
            exception_occurred = True
            exception_info = e

        if self.sg_connected is False or exception_occurred is True:
            popup_message_box("Error", "SG connecting error {}".format(exception_info))
            self.update_widget(self.btn_sg_connect, enable=True, text="Connect", style=style_button_enable)
            self.update_widget(self.line_sg_ip, enable=True)
        else:
            self.update_widget(self.btn_sg_connect, enable=False, text="Connected", style=style_button_disable)
            self.update_widget(self.line_sg_ip, enable=False)
            self.device_check()
        dialog.close()

    def action_btn_sa_connect(self):
        self.sa_resource_ip = self.line_sa_ip.text()
        dialog = message_dialog("SA", "Connecting...", "#056FE2", self)
        self.update_widget(self.btn_sa_connect, enable=False, text="Connecting...")
        self.update_widget(self.line_sa_ip, enable=False)
        exception_occurred = False
        exception_info = ""
        try: 
            self.sa_connected = self._udc_sequence.sa_connect(self.sa_resource_ip)
        except Exception as e:
            exception_occurred = True
            exception_info = e

        if self.sa_connected is False or exception_occurred is True:
            popup_message_box("Error", "SA connecting error {}".format(exception_info))
            self.update_widget(self.btn_sa_connect, enable=True, text="Connect", style=style_button_enable)
            self.update_widget(self.line_sa_ip, enable=True)
        else:
            self.update_widget(self.btn_sa_connect, enable=False, text="Connected", style=style_button_disable)
            self.update_widget(self.line_sa_ip, enable=False)
            self.device_check()
        dialog.close()

    def action_btn_udc_connect(self):
        self.com = self.line_udc_com.text()
        config_udc = {}
        config_udc["port_name"] = "COM" + str(self.com)
        config_udc["baudrate"] = 230400
        config_udc["read_timeout"] = 3
        self._params.product = self.combobox_product.currentText()
        product = self._params.product.lower()
        dialog = message_dialog("COM port", "Connecting...", "#056FE2", self)
        self.update_widget(self.btn_udc_connect, enable=False, text="Connecting...")
        self.update_widget(self.line_udc_com, enable=False)
        exception_occurred = False
        exception_info = ""
        try:
            self.udc_connected = self._udc_sequence.udc_connect(config_udc, product)
        except Exception as e:
            exception_occurred = True
            exception_info = e

        if self.udc_connected is False or exception_occurred is True:
            popup_message_box("Error", "comport connecting error {}".format(exception_info))
            self.update_widget(self.btn_udc_connect, enable=True, text="Connect", style=style_button_enable)
            self.update_widget(self.line_udc_com, enable=True)
        else:
            self.update_widget(self.btn_udc_connect, enable=False, text="Connected", style=style_button_disable)
            self.update_widget(self.line_udc_com, enable=False)
            self.update_widget(self.combobox_product, enable=False)
            if product == "udc3748":
                self.update_widget(self.combobox_mode, enable=True)
            self.device_check()
        dialog.close()
    
    def action_btn_csv_save(self):
        log_path = pather.log_path()
        file_type = "CSV UTF-8 (*.csv)"
        filename, _ = QFileDialog.getSaveFileName(self, 'Save File', log_path, file_type)
        csv_lines = self.read_ui_config()
        if filename:
            with open(filename, 'w', newline='') as csv_file:
                csv_writer = csv.writer(csv_file)
                csv_writer.writerows(csv_lines)
        
    def action_btn_csv_load(self):
        list_config_csv = self.read_csv_config()
        for item in list_config_csv: 
            if not list_config_csv[item]:
                continue
            for line_widgets in self.dict_ui_line_widgets:
                if item == line_widgets:
                    self.dict_ui_line_widgets[line_widgets].setText(str(list_config_csv[item][0]))
                    continue
            for combobox_widgets in self.dict_ui_combobox_widgets:
                if item == combobox_widgets:
                    self.dict_ui_combobox_widgets[combobox_widgets].setCurrentText(str(list_config_csv[item][0]))
                    continue

    def device_check(self):
        if self.udc_connected is True and self.sg_connected is True and self.sa_connected is True:
            self.ui_behavior("ready")
        else:
            self.ui_behavior("init")
    
    def dict_config_ui_widgets(self):
        self.dict_ui_line_widgets = {
            "sg_ip": self.line_sg_ip,
            "sa_ip": self.line_sa_ip,
            "udc_com": self.line_udc_com,
            "sn": self.line_sn,
            "rf_min": self.line_rf_min,
            "rf_max": self.line_rf_max,
            "rf_step": self.line_rf_step,
            "if_min": self.line_if_min,
            "if_max": self.line_if_max,
            "if_step": self.line_if_step,
            "lo_min": self.line_lo_min,
            "lo_max": self.line_lo_max,
            "lo_step": self.line_lo_step,
            "amp_min": self.line_amp_min,
            "amp_max": self.line_amp_max,
            "amp_step": self.line_amp_step
        }
        self.dict_ui_combobox_widgets = {
            "product": self.combobox_product,
            "mode": self.combobox_mode,
            "channel": self.combobox_channel,
        }
    
    def config_check(self):
        for item in self.dict_ui_line_widgets:
            if self.dict_ui_line_widgets[item].text() == "":
                popup_message_box("Error", "Config setting error")
                return False
        for item in self.dict_ui_combobox_widgets:
            if self.dict_ui_combobox_widgets[item].currentText() == "":
                popup_message_box("Error", "Config setting error")
                return False
        return True

    def update_widget(self, ui, enable=True, text=None, style=None):
        assert ui is not None
        if text is not None:
            assert isinstance(text, str)
            ui.setText(text)
        if enable is not None:
            ui.setEnabled(enable)
        if style is not None:
            ui.setStyleSheet(style)

    def append_info(self, info):
        assert isinstance(info, str)
        current_time = datetime.datetime.now()
        current_time = current_time.strftime("%Y_%m_%d_%H_%M_%S")
        info = current_time + "\t\t" + info
        self.text_info.append(info)