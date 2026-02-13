import os
import sys
import time
import datetime
import pandas as pd
import numpy as np
import csv
from functools import partial
from PyQt5 import QtWidgets, QtGui, QtCore
from PyQt5.QtCore import QTimer, QThread, pyqtSignal, Qt
from PyQt5.QtGui import QIntValidator, QDoubleValidator
from PyQt5.QtWidgets import QApplication, QMainWindow, QTabWidget, QWidget, QFrame, QGridLayout, QLabel, QComboBox, QCheckBox, QLineEdit, QPushButton
from logic.ats_sync import ats_sync
from tool.logger import logger
from tool.pather import pather
from tool.jsoner import jsoner
from gui.gui_template import message_dialog, open_file_dialog
from logic.rd_report_core import rd_report_core

aim_type = ["nova"]

class rd_report_worker(QThread):
    
    def __init__(self, rr_core):
        super().__init__()
        self._logger = logger
        self._sync = ats_sync()
        self._rr_core = rr_core
        self._test_item_func_map = {
            "temperature sweep":
            {
                "exec": partial(
                    self._rr_core.temperature_sweep, 
                    callback_info=self.update_info
                ),
                "report": self.generate_temperature_sweep_report
            },
        }

    update_signal_info = pyqtSignal(str)
    update_signal_ui_behavior = pyqtSignal(str)
    
    def set_gui_params(self, gui_params):
        self._gui_params = gui_params

    def abort_check(self):
        return self._sync.rr_abort

    def run(self):
        rtn = self._rr_core.setup(self._gui_params)
        if rtn is False:
            self.update_signal_ui_behavior.emit("abort_done")
            self._logger.print("setup error")
            return
        
        info = "Start"
        self.update_signal_info.emit(info)

        for test_item in self._gui_params["test_list"]:
            if self._stop_thread:
                break
            self.update_info("\n===={} execution started====\n".format(test_item))
            rtn = self._test_item_func_map[test_item]["exec"]()
            self.update_info("\n===={} execution ended====\n".format(test_item))
            self.update_info("\n===={} report generation started====\n".format(test_item))
            self._test_item_func_map[test_item]["report"](rtn)
            self.update_info("\n===={} report generation ended====\n".format(test_item))
        self.update_signal_ui_behavior.emit("run_done")
        self._rr_core.finish()

    def update_info(self, msg):
        self.update_signal_info.emit(msg)
        self._logger.seq(msg)

    def stop(self):
        self._stop_thread = True

    def generate_temperature_sweep_report(self, data):
        if data is None:
            return
        xlsx_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
        title = "temperature_sweep"
        writing_list = []
        row = ["EIRP", None]
        writing_list.append(row)
        xlsx_data = pd.DataFrame(writing_list)
        self._logger.xlsx(title, xlsx_time, xlsx_data, "sheet1", "temperature_sweep")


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


class rd_report_gui(QMainWindow):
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
            self._rr_core.teardown() 
            dialog.close()
            event.accept()
        else:
            event.ignore()

    def __init__(self):
        super().__init__()
        self._sync = ats_sync()
        self._logger = logger
        _jsoner = jsoner
        config_path = pather.gen_config_path("config_rd_report.json")
        self._json_config = _jsoner.read_json_file(config_path)
        print(self._json_config)
        self._rr_core = rd_report_core()
        self.aim_connected = False

        self._thread_rr_worker = rd_report_worker(self._rr_core)
        self._thread_rr_worker.update_signal_info.connect(self.append_info)
        self._thread_rr_worker.update_signal_ui_behavior.connect(self.ui_behavior)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.timer_update)
        
        self.font = QtGui.QFont("Century Gothic", 14, QtGui.QFont.Bold)
        self.status_font = QtGui.QFont("Century Gothic", 64, QtGui.QFont.Bold)

        self.setup_ui()
        self.setup_control()
        self.ui_behavior("init")
        self.show()



    def setup_ui(self):
        self.setWindowTitle("RD Report")
        self.resize(1600, 1000)

        icon_path = pather.gen_base_path("aethertek_icon.png")
        self.setWindowIcon(QtGui.QIcon(icon_path))

        self.central_widget = QtWidgets.QWidget(self)
        self.setCentralWidget(self.central_widget)

        main_v_layout = QtWidgets.QVBoxLayout(self.central_widget)
        main_v_layout.setContentsMargins(20,20,20,20)
        main_v_layout.setSpacing(10)

        top_layout_widget = QtWidgets.QWidget()
        top_layout_widget.setFixedHeight(80)
        top_layout = QtWidgets.QHBoxLayout()
        top_layout.setSpacing(30)
        top_layout_widget.setLayout(top_layout)
        main_v_layout.addWidget(top_layout_widget)

        logo_path = pather.gen_base_path("Aethertek.png")
        self.label_logo = QLabel()
        self.label_logo.setPixmap(QtGui.QPixmap(logo_path))
        self.label_logo.setScaledContents(True)
        self.label_logo.setFixedSize(150,50)
        self.label_logo.setSizePolicy(QtWidgets.QSizePolicy.Fixed, QtWidgets.QSizePolicy.Fixed)
        top_layout.addWidget(self.label_logo, stretch=2)

        self.label_status = QLabel("")
        self.label_status.setFont(self.status_font)
        self.label_status.setAlignment(Qt.AlignCenter)
        self.label_status.setStyleSheet("background-color: transparent; color: #6D6E71")
        top_layout.addWidget(self.label_status, stretch=2)

        self.label_timer = QLabel("0:0")
        self.label_timer.setFont(self.font)
        self.label_timer.setStyleSheet("background-color: transparent; color: #6D6E71")
        top_layout.addWidget(self.label_timer, stretch=1)

        btn_style = """
        QPushButton {
            border: 1px solid #056FE2;
            border-radius: 20px;
            background-color: #D7F0FF;
            color: #056FE2;
        }
        """
        btn_style_blue = """
        QPushButton {
            border: 2px solid #056FE2;
            border-radius: 20px;
            background-color: #056FE2;
            color: white;
        }
        """

        self.btn_run = QPushButton("Start")
        self.btn_run.setFont(self.font)
        self.btn_run.setFixedSize(150, 40)
        self.btn_run.setStyleSheet(btn_style)
        top_layout.addWidget(self.btn_run, stretch=1)

        self.btn_abort = QPushButton("Abort")
        self.btn_abort.setFont(self.font)
        self.btn_abort.setEnabled(False)
        self.btn_abort.setFixedSize(150, 40)
        self.btn_abort.setStyleSheet(btn_style)
        top_layout.addWidget(self.btn_abort, stretch=1)

        bottom_layout = QtWidgets.QHBoxLayout()
        bottom_layout.setSpacing(10)
        main_v_layout.addLayout(bottom_layout)

        left_layout = QtWidgets.QVBoxLayout()
        left_layout.setSpacing(20)

        left_widget = QtWidgets.QWidget()
        left_widget.setLayout(left_layout)

        bottom_layout.addWidget(left_widget, stretch=1)

        group_settings = QtWidgets.QGroupBox("Configurations")
        group_settings.setFont(self.font)
        group_settings.setStyleSheet(
            "border: 1px solid grey; background-color : transparent; border-radius: 15px;"
        )
        left_layout.addWidget(group_settings, stretch=2)
        config_layout = QtWidgets.QGridLayout(group_settings)

        config_layout.addWidget(QLabel("POL:"), 0, 0)
        self.combobox_pol = QComboBox()
        self.combobox_pol.setFont(self.font)
        for pol in ["p45","n45"]:
            self.combobox_pol.addItem(pol)
        config_layout.addWidget(self.combobox_pol, 0, 1)

        freq_list = ["26.67GHz","27GHz","27.33GHz"]
        self.freq_checkboxes = []
        for i,freq in enumerate(freq_list):
            cb = QCheckBox(freq)
            cb.setFont(self.font)
            cb.setStyleSheet("QCheckBox { background-color: transparent; border: none; }")
            self.freq_checkboxes.append(cb)
            config_layout.addWidget(cb, 1, i)

        config_layout.addWidget(QLabel("LO:"), 2, 0)
        self.line_lo = QLineEdit("")
        self.line_lo.setValidator(QIntValidator())
        self.line_lo.setFixedHeight(40)
        self.line_lo.setStyleSheet(
            "border: 1px solid; border-radius: 20px; border-color: #056FE2"
        )
        config_layout.addWidget(self.line_lo, 2, 1)

        config_layout.addWidget(QLabel("EIS:"), 3, 0)
        self.line_eis = QLineEdit("")
        self.line_eis.setValidator(QIntValidator())
        self.line_eis.setFixedHeight(40)
        self.line_eis.setStyleSheet(
            "border: 1px solid; border-radius: 20px; border-color: #056FE2"
        )
        config_layout.addWidget(self.line_eis, 3, 1)

        config_layout.addWidget(QLabel("RX Atten.:"), 4, 0)
        config_layout.addWidget(QLabel("Start:"), 4, 1)
        self.line_rx_atten_start = QLineEdit("")
        self.line_rx_atten_start.setValidator(QIntValidator())
        self.line_rx_atten_start.setFixedHeight(40)
        self.line_rx_atten_start.setStyleSheet(
            "border: 1px solid; border-radius: 20px; border-color: #056FE2"
        )
        config_layout.addWidget(self.line_rx_atten_start, 4, 2)

        config_layout.addWidget(QLabel("End:"), 4, 3)
        self.line_rx_atten_end = QLineEdit("")
        self.line_rx_atten_end.setValidator(QIntValidator())
        self.line_rx_atten_end.setFixedHeight(40)
        self.line_rx_atten_end.setStyleSheet(
            "border: 1px solid; border-radius: 20px; border-color: #056FE2"
        )
        config_layout.addWidget(self.line_rx_atten_end, 4, 4)

        config_layout.addWidget(QLabel("Step:"), 4, 5)
        self.line_rx_atten_step = QLineEdit("")
        self.line_rx_atten_step.setValidator(QIntValidator())
        self.line_rx_atten_step.setFixedHeight(40)
        self.line_rx_atten_step.setStyleSheet(
            "border: 1px solid; border-radius: 20px; border-color: #056FE2"
        )
        config_layout.addWidget(self.line_rx_atten_step, 4, 6)

        self.checkbox_logseq = QCheckBox("Enable Log")
        self.checkbox_logseq.setFont(self.font)
        self.checkbox_logseq.setStyleSheet("QCheckBox { background-color: transparent; border: none; }")
        config_layout.addWidget(self.checkbox_logseq,5,0)

        self.groupbox_device = QtWidgets.QGroupBox("Device")
        self.groupbox_device.setFont(self.font)
        self.groupbox_device.setStyleSheet(
            "border: 1px solid grey; background-color : transparent; border-radius: 15px;"
        )
        left_layout.addWidget(self.groupbox_device, stretch=1)
        device_layout = QtWidgets.QHBoxLayout(self.groupbox_device)
        device_layout.setContentsMargins(10,5,10,5)

        self.label_aim_com = QLabel("AiM:")
        self.label_aim_com.setFont(self.font)
        self.label_aim_com.setFixedHeight(40)
        device_layout.addWidget(self.label_aim_com, stretch=1)

        self.line_aim_com = QLineEdit("30")
        self.line_aim_com.setValidator(QIntValidator())
        self.line_aim_com.setFixedHeight(40)
        self.line_aim_com.setStyleSheet(
            "border: 1px solid; border-radius: 20px; border-color: #056FE2"
        )
        device_layout.addWidget(self.line_aim_com, stretch=1)

        self.btn_aim_connect = QPushButton("Connect")
        self.btn_aim_connect.setFont(self.font)
        self.btn_aim_connect.setFixedHeight(40)
        self.btn_aim_connect.setStyleSheet(btn_style_blue)
        device_layout.addWidget(self.btn_aim_connect, stretch=1)

        self.groupbox_test_item = QtWidgets.QGroupBox("Test Items")
        self.groupbox_test_item.setFont(self.font)
        self.groupbox_test_item.setStyleSheet(
            "border: 1px solid grey; background-color : transparent; border-radius: 15px;"
        )
        left_layout.addWidget(self.groupbox_test_item, stretch=1)
        test_layout = QtWidgets.QVBoxLayout(self.groupbox_test_item)
        test_items = [
            "Temperature Wweep",
            "Gain Calibration",
            "TX",
            "RX"
        ]
        self.test_checkboxes = []
        for item in test_items:
            cb = QCheckBox(item)
            cb.setFont(self.font)
            cb.setStyleSheet("QCheckBox { background-color: transparent; border: none; }")
            self.test_checkboxes.append(cb)
            test_layout.addWidget(cb)

        right_layout = QtWidgets.QVBoxLayout()
        right_widget = QtWidgets.QWidget()
        right_widget.setLayout(right_layout)

        bottom_layout.addWidget(right_widget, stretch=1)

        self.text_info = QtWidgets.QTextEdit()
        self.text_info.setFont(self.font)
        self.text_info.setReadOnly(True)
        self.text_info.setStyleSheet("background-color: white; border-radius: 15px")
        right_layout.addWidget(self.text_info)



    def setup_control(self):
        self.btn_aim_connect.clicked.connect(self.btn_aim_connect_clicked)
        self.btn_run.clicked.connect(self.btn_run_clicked)
        self.btn_abort.clicked.connect(self.btn_abort_clicked)
        self.checkbox_logseq.clicked.connect(self.checkbox_logseq_checked)
        
    def checkbox_logseq_checked(self):
        self._logger.enable_seq = self.checkbox_logseq.isChecked()

    def timer_start(self):
        self.timer.start(1000)

    def timer_update(self):
        current_time = self.label_timer.text()
        current_minute, current_second = map(int, current_time.split(":"))
        if current_second < 59:
            current_second = current_second + 1
        else:
            current_second = 0
            current_minute = current_minute + 1
        self.label_timer.setText("{}:{}".format(current_minute, current_second))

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

        if len(self._gui_params["freq_list"]) == 0:
            self.append_info("No Frequency is selected")
            return False

        self._gui_params["cable_loss"] = {6.105: 5.8, 6.425: 5.9, 6.745: 6, 
                                         26.67: {"n45":-56.31, "p45":-56.40},
                                         27: {"n45":-56.31, "p45":-56.70},
                                         27.33: {"n45":-56.33, "p45":-56.76}}

        self._gui_params["pol_list"] = [self.combobox_pol.currentText()]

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

        return True

    def btn_run_clicked(self):
        if self.setup_gui_params() is False:
            return
        self._thread_rr_worker.set_gui_params(self._gui_params)
        
        self._sync.rr_abort = False
        self._sync.rr_pass = True

        self.text_info.clear()
        self.label_timer.setText("0:0")
        self.ui_behavior("run")

        self.timer_start()
        self._thread_rr_worker.start()

    def btn_abort_clicked(self):
        self.ui_behavior("abort")
        self._sync.rr_abort = True
        if self._thread_rr_worker.isRunning():
            dialog = message_dialog("Abort", "Aborting...", "blue", self)
            self._thread_rr_worker.stop()
            self._thread_rr_worker.wait()
            dialog.close()
        self.ui_behavior("abort_done")

    def popup_message_box(self, title, message):
        msg = QtWidgets.QMessageBox()
        msg.setWindowTitle(title)
        msg.setText(message)
        msg.exec_()

    def btn_aim_connect_clicked(self):
        if self.btn_aim_connect.text().lower() == "connect":
            dialog = message_dialog("COM port", "Connecting...", "#056FE2", self)
            self.update_widget(self.btn_aim_connect, enable=False, text="Connecting...")
            self.update_widget(self.line_aim_com, enable=False)
            exception_occurred = False
            exception_info = ""
            try:
                self.aim_connected = self._rr_core.aim_connect(self.line_aim_com.text())
            except Exception as e:
                exception_occurred = True
                exception_info = e
            if self.aim_connected is False or exception_occurred is True:
                self.popup_message_box("Error", "comport connecting error {}".format(exception_info))
                self.update_widget(self.btn_aim_connect, enable=True, text="Connect", style=style_button_enable)
                self.update_widget(self.line_aim_com, enable=True)
            else:
                self.update_widget(self.btn_aim_connect, enable=True, text="Disconnect", style=style_button_enable)
                self.update_widget(self.line_aim_com, enable=False)
            dialog.close()
        else:
            self._rr_core.aim_disconnect()
            self.aim_connected = False
            self.update_widget(self.btn_aim_connect, enable=True, text="Connect", style=style_button_enable)

        self.device_check()

    def device_check(self):
        if self.aim_connected is True:
            self.ui_behavior("ready")
        else:
            self.ui_behavior("init")

    def ui_behavior(self, scenario):
        if scenario == "run":
            self.update_widget(self.btn_run, enable=False, style=style_button_disable)
            self.update_widget(self.btn_abort, enable=True, style=style_button_enable)
            self.update_widget(self.label_status, style=style_status_blue, text="Running")
            self.update_widget(self.btn_aim_connect, enable=False, style=style_button_disable)
        elif scenario == "run_done":
            self.update_widget(self.btn_run, enable=True, style=style_button_enable)
            self.update_widget(self.btn_abort, enable=False, style=style_button_disable)
            if self._sync.rr_abort is True:
                pass
            else:
                self.update_widget(self.label_status, style=style_status_lightgreen, text="Finished")
            self.update_widget(self.btn_aim_connect, enable=True, style=style_button_enable)
            self.timer_stop()
        elif scenario == "ready":
            self.update_widget(self.btn_run, enable=True, style=style_button_enable)
            self.update_widget(self.btn_abort, enable=False, style=style_button_disable)
            self.update_widget(self.label_status, style=style_status_lightblue, text="Ready")
            self.update_widget(self.btn_aim_connect, enable=True, style=style_button_enable)
        elif scenario == "init":
            self.update_widget(self.btn_run, enable=False, style=style_button_disable)
            self.update_widget(self.btn_abort, enable=False, style=style_button_disable)
            self.update_widget(self.label_status, style=style_status_lightgrey, text="Offline")
            self.update_widget(self.btn_aim_connect, enable=True, style=style_button_enable)
        elif scenario == "abort":
            self.update_widget(self.btn_run, enable=False, style=style_button_disable)
            self.update_widget(self.btn_abort, enable=False, style=style_button_disable)
            self.update_widget(self.label_status, style=style_status_orange, text="Aborting")
            self.timer_stop()
        elif scenario == "abort_done":
            self.update_widget(self.btn_run, enable=True, style=style_button_enable)
            self.update_widget(self.btn_abort, enable=False, style=style_button_disable)
            self.update_widget(self.label_status, style=style_status_orange, text="Abort")
            self.update_widget(self.btn_aim_connect, enable=True, style=style_button_enable)

    def append_info(self, info):
        assert isinstance(info, str)
        self.text_info.append(info)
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




