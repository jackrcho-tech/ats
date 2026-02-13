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
from PyQt5.QtWidgets import QApplication, QMainWindow, QTabWidget, QWidget, QFrame, QGridLayout, QVBoxLayout, QHBoxLayout, QLabel, QComboBox, QCheckBox, QLineEdit, QPushButton, QRadioButton, QButtonGroup
from logic.ats_sync import ats_sync
from tool.logger import logger
from tool.pather import pather
from tool.jsoner import jsoner
from gui.gui_template import message_dialog, open_file_dialog
from logic.rd_report_core import rd_report_core

aim_type = ["nova", "gelato_hoya"]

class rd_report_worker(QThread):
    
    @property
    def test_item_func_map(self):
        return self._test_item_func_map

    def __init__(self, rr_core):
        super().__init__()
        self._logger = logger
        self._sync = ats_sync()
        self._rr_core = rr_core
        self._stop_thread = False
        self._test_item_func_map = {
            "temperature sweep":
            {
                "exec": partial(
                    self._rr_core.run_temperature_sweep, 
                    callback_info=self.update_info
                ),
                "report": self.generate_temperature_sweep_report
            },
            "gain calibration":
            {
                "exec": partial(
                    self._rr_core.run_gain_calibration, 
                    callback_info=self.update_info
                ),
                "report": self.generate_gain_calibration_report
            },
            "tx performance":
            {
                "exec": partial(
                    self._rr_core.run_tx, 
                    callback_info=self.update_info
                ),
                "report": self.generate_tx_report
            },
            "rx performance":
            {
                "exec": partial(
                    self._rr_core.run_rx, 
                    callback_info=self.update_info
                ),
                "report": self.generate_rx_report
            },
        }
    

    update_signal_info = pyqtSignal(str)
    update_signal_ui_behavior = pyqtSignal(str)
    
    def set_gui_params(self, gui_params):
        self._gui_params = gui_params

    def write_aim_sn(self, sn):
        self._rr_core.write_aim_sn(sn)

    def abort_check(self):
        return self._sync.rr_abort

    def run(self):
        self._stop_thread = False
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
        direction = self._gui_params["direction_list"][0]

        xlsx_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
        title = "{}_temperature_sweep_{}".format(self._gui_params["aim_sn"], direction)
        writing_list = []
        row = []
        row.append("time")
        if direction == "tx":
            row.extend([
            "EIRP_P45", "EVM_P45", "GAIN_P45", 
            "EIRP_N45", "EVM_N45", "GAIN_N45",
            ])
        else:
            row.extend([
            "NF_P45", "EVM_P45", "GAIN_P45", 
            "NF_N45", "EVM_N45", "GAIN_N45",
            ])
        row.extend(["BFMer1 temp.", "BFMer2 temp.", "BFMer3 temp.", "BFMer4 temp."
            "BFMer temp. avg", "UDC1 temp.", "UDC2 temp.", "UDC temp. avg", "FPGA temp."])
        writing_list.append(row)
        for line in data:
            row = []
            row.append(data["time"])
            if direction == "tx":
                row.append(data["p45"]["eirp"])
            else:
                row.append(data["n45"]["nf"])
            row.append(data["p45"]["evm"])
            row.append(data["p45"]["gain"])
            row.append(data["n45"]["evm"])
            row.append(data["n45"]["gain"])
            row.append(data["temp"]["chip1"])
            row.append(data["temp"]["chip2"])
            row.append(data["temp"]["chip3"])
            row.append(data["temp"]["chip4"])
            row.append(data["temp"]["chip_avg"])
            row.append(data["temp"]["udc1"])
            row.append(data["temp"]["udc2"])
            row.append(data["temp"]["udc_avg"])
            row.append(data["temp"]["fpga"])
                
            writing_list.append(row)

        xlsx_data = pd.DataFrame(writing_list)
        self._logger.xlsx(title, xlsx_time, xlsx_data, "sheet1", "temperature_sweep")

    def generate_gain_calibration_report(self, data):
        if data is None:
            return
        xlsx_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")

        directions = [self._gui_params["gc_direction"]]
        for direction in directions:
            title = "{}_gain_calibration_{}".format(self._gui_params["aim_sn"], direction)
            writing_list = []
            row = ["Slot", "N45 Gain", "P45 Gain", "N45 Atten", "P45 Atten"]
            writing_list.append(row)
            for slot in range(7):
                row = [
                    slot, 
                    data[direction][slot]["n45"]["gain"], 
                    data[direction][slot]["p45"]["gain"], 
                    data[direction][slot]["n45"]["atten"], 
                    data[direction][slot]["p45"]["atten"]
                ]
                writing_list.append(row)
            xlsx_data = pd.DataFrame(writing_list)
            self._logger.xlsx(title, xlsx_time, xlsx_data, "sheet1", "GC")

    def generate_tx_report(self, data):
        if data is None:
            return
        xlsx_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
        for freq in self._gui_params["freq_list"]:
            i = freq["index"]
            rf_freq = freq["rf"]
            for pol in self._gui_params["tx_pol"]:
                title = "{}_TX_{}_{}".format(self._gui_params["aim_sn"], rf_freq, pol)
                writing_list = []
                row = []
                row2 = []
                for atten in self._gui_params["atten_list"]:
                    row.extend(["Atten={}".format(atten), None, None, None])
                    row2.extend(["Input Pwr", "EIRP", "Gain", "EVM"])
                writing_list.append(row)
                writing_list.append(row2)
                
                for power_index, power_value in enumerate(self._gui_params["sg_power_list"]):
                    row = []
                    for atten in self._gui_params["atten_list"]:
                        row.append(power_value)
                        row.append(data[i][pol][atten][power_index]["eirp"])
                        row.append(data[i][pol][atten][power_index]["gain"])
                        row.append(data[i][pol][atten][power_index]["evm"])
                    writing_list.append(row)
                xlsx_data = pd.DataFrame(writing_list)
                self._logger.xlsx(title, xlsx_time, xlsx_data, "sheet1", "TX")

    def generate_rx_report(self, data):
        if data is None:
            self.update_info("\nerrors occurred, code grr1\n")
        if self._gui_params["aim_type"] == "nova":
            self.generate_rx_report_nova(data)
        elif self._gui_params["aim_type"] == "gelato_hoya":
            self.generate_rx_report_gelato_hoya(data)
        else:
            self.update_info("\nerrors occurred, code grr2\n")

    def generate_rx_report_nova(self, data):
        xlsx_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
        for freq in self._gui_params["freq_list"]:
            i = freq["index"]
            rf_freq = freq["rf"]
            for pol in [self._gui_params["rx_pol"]]:
                title = "{}_RX_{}_{}".format(self._gui_params["aim_sn"], rf_freq, pol)
                writing_list = []
                row = ["EIS", None]
                for count in range(18):
                    row.append("Atten_ID 0{}".format(count))
                writing_list.append(row)
                for eis in self._gui_params["eis_list"]:
                    row = []
                    row.append(eis)
                    row.append("EVM")
                    for atten in self._gui_params["atten_list"]:
                        row.append(data[i][pol][atten][eis]["evm"])
                    writing_list.append(row)
                    row = []
                    row.append(None)
                    row.append("Rx_Gain")
                    for atten in self._gui_params["atten_list"]:
                        row.append(data[i][pol][atten][eis]["gain"])
                    writing_list.append(row)
                    row = []
                    row.append(None)
                    row.append("Module Output Power")
                    for atten in self._gui_params["atten_list"]:
                        row.append(data[i][pol][atten][eis]["mop"])
                    writing_list.append(row)
                    row = []
                    row.append(None)
                    row.append("NF")
                    for atten in self._gui_params["atten_list"]:
                        row.append(data[i][pol][atten]["nf_max"])
                        # row.append(None)
                    writing_list.append(row)
                xlsx_data = pd.DataFrame(writing_list)
                self._logger.xlsx(title, xlsx_time, xlsx_data, "sheet1", "r")

    def generate_rx_report_gelato_hoya(self, data):
        bw = "400M"
        xlsx_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
        for freq in self._gui_params["freq_list"]:
            i = freq["index"]
            rf_freq = freq["rf"]
            lo = freq["lo"]
            lo4 = lo * 4
            if_ = freq["if"]
            title = "{}_{}_rx_power_evm".format(self._gui_params["aim_sn"], rf_freq)
            writing_list = []

            row = ["Frequency", None]
            for atten in self._gui_params["atten_list"]:
                row.extend(["U1-U16 Rx_att", "LO Mode", "LO GHz", "IF (GHz)", None, None, None])
            writing_list.append(row)

            row = ["{}GHz".format(rf_freq), None]
            for atten in self._gui_params["atten_list"]:
                row.extend(["{} dB".format(atten), "LS", "{} ({}x4)".format(lo4, lo), if_, None, None, None])
            writing_list.append(row)

            row = ["TM1.1", "DUT"]
            for atten in self._gui_params["atten_list"]:
                row.extend(["SG input power", "EIS", "SA measure power", "Recieve power(MCU SMA)", "EVM (%)", "SNR", "RX Gain"])
            writing_list.append(row)
            
            for pol in [self._gui_params["rx_pol"]]:
                for eis in self._gui_params["eis_list"]:
                    row = [bw, "DUT_{}".format(pol.upper())]
                    for atten in self._gui_params["atten_list"]:
                        row.append(data[i][pol][atten][eis]["sg_power"])
                        row.append(eis)
                        row.append(data[i][pol][atten][eis]["sa_measured_power"])
                        row.append(data[i][pol][atten][eis]["mop"])
                        row.append(data[i][pol][atten][eis]["evm"])
                        row.append(data[i][pol][atten][eis]["snr"])
                        row.append(data[i][pol][atten][eis]["gain"])
                    writing_list.append(row)
            print(writing_list)
            xlsx_data = pd.DataFrame(writing_list)
            self._logger.xlsx(title, xlsx_time, xlsx_data, "rx power vs evm", "r")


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
        for freq in self._json_config["frequency"]:
            freq["lo"] = float(freq["lo"])
            freq["rf"] = float(freq["rf"])
            freq["if"] = round(freq["rf"] - freq["lo"]*4, 3)
        print(self._json_config)
        self._rr_core = rd_report_core()
        self.aim_connected = False
        self.sg_connected = False
        self.sa_connected = False
        self.switch_connected = False


        self._thread_rr_worker = rd_report_worker(self._rr_core)
        self._thread_rr_worker.update_signal_info.connect(self.append_info)
        self._thread_rr_worker.update_signal_ui_behavior.connect(self.ui_behavior)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.timer_update)
        
        self.font = QtGui.QFont("Century Gothic", 14, QtGui.QFont.Bold)
        self.status_font = QtGui.QFont("Century Gothic", 48, QtGui.QFont.Bold)

        self.setup_ui()
        self.setup_control()
        self.ui_behavior("init")
        self.show()



    def setup_ui(self):
        self.setWindowTitle("RD Report")
        self.resize(1600, 1100)
    
        icon_path = pather.gen_base_path("aethertek_icon.png")
        self.setWindowIcon(QtGui.QIcon(icon_path))
    
        self.central_widget = QtWidgets.QWidget(self)
        self.setCentralWidget(self.central_widget)
    
        main_v_layout = QtWidgets.QVBoxLayout(self.central_widget)
        main_v_layout.setContentsMargins(20, 20, 20, 20)
        main_v_layout.setSpacing(10)
    
        top_frame = QFrame()
        top_frame.setFixedHeight(80)
        top_layout = QHBoxLayout(top_frame)
        top_layout.setSpacing(30)
        main_v_layout.addWidget(top_frame)
    
        logo_path = pather.gen_base_path("Aethertek.png")
        self.label_logo = QLabel()
        self.label_logo.setPixmap(QtGui.QPixmap(logo_path))
        self.label_logo.setScaledContents(True)
        self.label_logo.setFixedSize(150, 50)
        self.label_logo.setSizePolicy(QtWidgets.QSizePolicy.Fixed, QtWidgets.QSizePolicy.Fixed)
        top_layout.addWidget(self.label_logo, stretch=2)
    
        self.label_status = QLabel("")
        self.label_status.setFont(self.status_font)
        self.label_status.setAlignment(Qt.AlignCenter)
        self.label_status.setStyleSheet("border: none; background-color: transparent; color: #6D6E71;")
        top_layout.addWidget(self.label_status, stretch=2)
    
        self.label_timer = QLabel("0:0")
        self.label_timer.setFont(self.font)
        self.label_timer.setStyleSheet("border: none; background-color: transparent; color: #6D6E71;")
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

        self.btn_ts_stop = QPushButton("TS Stop")
        self.btn_ts_stop.setFont(self.font)
        self.btn_ts_stop.setEnabled(False)
        self.btn_ts_stop.setFixedSize(150, 40)
        self.btn_ts_stop.setStyleSheet(btn_style)
        top_layout.addWidget(self.btn_ts_stop, stretch=1)
    
        bottom_layout = QHBoxLayout()
        bottom_layout.setSpacing(10)
        main_v_layout.addLayout(bottom_layout)
    
        left_layout = QVBoxLayout()
        left_layout.setSpacing(10)
        left_frame = QFrame()
        left_frame.setLayout(left_layout)
        bottom_layout.addWidget(left_frame, stretch=6)
    
        group_settings = QtWidgets.QGroupBox("Configurations")
        group_settings.setFont(self.font)
        group_settings.setStyleSheet(
            "border: 1px solid grey; background-color: transparent; border-radius: 15px;"
        )
        left_layout.addWidget(group_settings, stretch=4)
    
        config_layout = QGridLayout(group_settings)
        config_layout.setContentsMargins(10, 30, 10, 10)
        config_layout.setSpacing(10)
    
        label_style = "border: none; background-color: transparent;"
    
        rf_label = QLabel("RF/LO (GHz):")
        rf_label.setFont(self.font)
        rf_label.setStyleSheet(label_style)
        config_layout.addWidget(rf_label, 2, 0)

        freq_list = self._json_config["frequency"]
        self.freq_checkboxes = []
        for i, freq in enumerate(freq_list):
            cb = QCheckBox("{}/{}".format(freq["rf"], freq["lo"]))
            cb.setFont(self.font)
            cb.setStyleSheet("QCheckBox { background-color: transparent; border: none; }")
            self.freq_checkboxes.append(cb)
            config_layout.addWidget(cb, 2, i + 1)
            cb.setChecked(True)

        for col in range(len(freq_list) + 1):
            config_layout.setColumnStretch(col, 1)
    
    
        rx_label = QLabel("Attenuation: (Start/End/Step)")
        rx_label.setFont(self.font)
        rx_label.setStyleSheet(label_style)
        config_layout.addWidget(rx_label, 3, 0)
    
        self.line_atten_start = QLineEdit("")
        self.line_atten_start.setValidator(QIntValidator())
        self.line_atten_start.setFixedHeight(40)
        self.line_atten_start.setText("0")
        self.line_atten_start.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_atten_start, 3, 1)
    
        self.line_atten_end = QLineEdit("")
        self.line_atten_end.setValidator(QIntValidator())
        self.line_atten_end.setFixedHeight(40)
        self.line_atten_end.setText("10")
        self.line_atten_end.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_atten_end, 3, 2)
    
        self.line_atten_step = QLineEdit("")
        self.line_atten_step.setValidator(QIntValidator())
        self.line_atten_step.setFixedHeight(40)
        self.line_atten_step.setText("5")
        self.line_atten_step.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_atten_step, 3, 3)


        sg_power_label = QLabel("Input Power: (Start/End/Step)")
        sg_power_label.setFont(self.font)
        sg_power_label.setStyleSheet(label_style)
        config_layout.addWidget(sg_power_label, 4, 0)

        self.line_sg_power_start = QLineEdit("")
        self.line_sg_power_start.setValidator(QIntValidator())
        self.line_sg_power_start.setFixedHeight(40)
        self.line_sg_power_start.setText("-35")
        self.line_sg_power_start.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_sg_power_start, 4, 1)
    
        self.line_sg_power_end = QLineEdit("")
        self.line_sg_power_end.setValidator(QIntValidator())
        self.line_sg_power_end.setFixedHeight(40)
        self.line_sg_power_end.setText("-15")
        self.line_sg_power_end.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_sg_power_end, 4, 2)
    
        self.line_sg_power_step = QLineEdit("")
        self.line_sg_power_step.setValidator(QIntValidator())
        self.line_sg_power_step.setFixedHeight(40)
        self.line_sg_power_step.setText("5")
        self.line_sg_power_step.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_sg_power_step, 4, 3)

        eis_label = QLabel("EIS: (Start/End/Step)")
        eis_label.setFont(self.font)
        eis_label.setStyleSheet(label_style)
        config_layout.addWidget(eis_label, 5, 0)

        self.line_eis_start = QLineEdit("")
        self.line_eis_start.setValidator(QIntValidator())
        self.line_eis_start.setFixedHeight(40)
        self.line_eis_start.setText("-87")
        # self.line_eis_start.setEnabled(False)
        self.line_eis_start.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_eis_start, 5, 1)
    
        self.line_eis_end = QLineEdit("")
        self.line_eis_end.setValidator(QIntValidator())
        self.line_eis_end.setFixedHeight(40)
        self.line_eis_end.setText("-7")
        self.line_eis_end.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_eis_end, 5, 2)
    
        self.line_eis_step = QLineEdit("")
        self.line_eis_step.setValidator(QIntValidator())
        self.line_eis_step.setFixedHeight(40)
        self.line_eis_step.setText("40")
        self.line_eis_step.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_eis_step, 5, 3)

        tt_label = QLabel("Target Temperature: (Warmup/Cooldown)")
        tt_label.setFont(self.font)
        tt_label.setStyleSheet(label_style)
        config_layout.addWidget(tt_label, 6, 0)

        self.line_tt_warmup = QLineEdit("")
        self.line_tt_warmup.setValidator(QIntValidator())
        self.line_tt_warmup.setFixedHeight(40)
        self.line_tt_warmup.setText("55")
        self.line_tt_warmup.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_tt_warmup, 6, 1)
    
        self.line_tt_cooldown = QLineEdit("")
        self.line_tt_cooldown.setValidator(QIntValidator())
        self.line_tt_cooldown.setFixedHeight(40)
        self.line_tt_cooldown.setText("41")
        self.line_tt_cooldown.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_tt_cooldown, 6, 2)
    
        self.checkbox_logseq = QCheckBox("Enable Log")
        self.checkbox_logseq.setFont(self.font)
        self.checkbox_logseq.setStyleSheet("QCheckBox { background-color: transparent; border: none; }")
        config_layout.addWidget(self.checkbox_logseq, 7, 0)
        self.checkbox_logseq.setChecked(True)
        self.checkbox_logseq_checked()
    
        self.groupbox_device = QtWidgets.QGroupBox("Device")
        self.groupbox_device.setFont(self.font)
        self.groupbox_device.setStyleSheet(
            "border: 1px solid grey; background-color: transparent; border-radius: 15px;"
        )
        left_layout.addWidget(self.groupbox_device, stretch=4)
    
        device_layout = QGridLayout(self.groupbox_device)
        device_layout.setContentsMargins(10, 30, 10, 10)
        device_layout.setSpacing(10)

        device_layout.setColumnStretch(0, 1)  
        device_layout.setColumnStretch(1, 2)  
        device_layout.setColumnStretch(2, 2)  

        aim_type = ["nova", "gelato_hoya"]
        label_aim_type = QLabel("AiM Type:")
        label_aim_type.setFont(self.font)
        label_aim_type.setFixedHeight(40)
        label_aim_type.setStyleSheet(label_style)
        self.combobox_aim_type = QComboBox()
        for type in aim_type:
            self.combobox_aim_type.addItem(type)
        self.combobox_aim_type.setFont(self.font)
        self.combobox_aim_type.setFixedHeight(40)
        self.combobox_aim_type.setCurrentText("gelato_hoya")
        device_layout.addWidget(label_aim_type, 0, 0)
        device_layout.addWidget(self.combobox_aim_type, 0, 1)

        label_aim_sn = QLabel("SN:")
        label_aim_sn.setFont(self.font)
        label_aim_sn.setFixedHeight(40)
        label_aim_sn.setStyleSheet(label_style)
        device_layout.addWidget(label_aim_sn, 1, 0)
    
        self.line_aim_sn = QLineEdit()
        self.line_aim_sn.setValidator(QIntValidator())
        self.line_aim_sn.setFixedHeight(40)
        self.line_aim_sn.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        device_layout.addWidget(self.line_aim_sn, 1, 1)
    
        self.label_aim_com = QLabel("AiM:")
        self.label_aim_com.setFont(self.font)
        self.label_aim_com.setFixedHeight(40)
        self.label_aim_com.setStyleSheet(label_style)
        device_layout.addWidget(self.label_aim_com, 2, 0)
    
        self.line_aim_com = QLineEdit("15")
        self.line_aim_com.setValidator(QIntValidator())
        self.line_aim_com.setFixedHeight(40)
        self.line_aim_com.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        device_layout.addWidget(self.line_aim_com, 2, 1)

        self.btn_aim_connect = QPushButton("Connect")
        self.btn_aim_connect.setFont(self.font)
        self.btn_aim_connect.setFixedHeight(40)
        self.btn_aim_connect.setStyleSheet(btn_style_blue)
        device_layout.addWidget(self.btn_aim_connect, 2, 2)

        self.label_sg_ip = QLabel("SG IP:")
        self.label_sg_ip.setFont(self.font)
        self.label_sg_ip.setFixedHeight(40)
        self.label_sg_ip.setStyleSheet(label_style)
        device_layout.addWidget(self.label_sg_ip, 3, 0)
    
        self.line_sg_ip = QLineEdit("192.168.17.43")
        # self.line_sg_ip.setValidator(QIntValidator())
        self.line_sg_ip.setFixedHeight(40)
        self.line_sg_ip.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        device_layout.addWidget(self.line_sg_ip, 3, 1)

        self.btn_sg_connect = QPushButton("Connect")
        self.btn_sg_connect.setFont(self.font)
        self.btn_sg_connect.setFixedHeight(40)
        self.btn_sg_connect.setStyleSheet(btn_style_blue)
        device_layout.addWidget(self.btn_sg_connect, 3, 2)

        self.label_sa_ip = QLabel("SA IP:")
        self.label_sa_ip.setFont(self.font)
        self.label_sa_ip.setFixedHeight(40)
        self.label_sa_ip.setStyleSheet(label_style)
        device_layout.addWidget(self.label_sa_ip, 4, 0)
    
        self.line_sa_ip = QLineEdit("192.168.17.68")
        self.line_sa_ip.setFixedHeight(40)
        self.line_sa_ip.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        device_layout.addWidget(self.line_sa_ip, 4, 1)

        self.btn_sa_connect = QPushButton("Connect")
        self.btn_sa_connect.setFont(self.font)
        self.btn_sa_connect.setFixedHeight(40)
        self.btn_sa_connect.setStyleSheet(btn_style_blue)
        device_layout.addWidget(self.btn_sa_connect, 4, 2)

        self.label_switch_comport = QLabel("Switch Comport:")
        self.label_switch_comport.setFont(self.font)
        self.label_switch_comport.setFixedHeight(40)
        self.label_switch_comport.setStyleSheet(label_style)
        device_layout.addWidget(self.label_switch_comport, 5, 0)
    
        self.line_switch_comport = QLineEdit("12")
        self.line_switch_comport.setValidator(QIntValidator())
        self.line_switch_comport.setFixedHeight(40)
        self.line_switch_comport.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        device_layout.addWidget(self.line_switch_comport, 5, 1)

        self.btn_switch_connect = QPushButton("Connect")
        self.btn_switch_connect.setFont(self.font)
        self.btn_switch_connect.setFixedHeight(40)
        self.btn_switch_connect.setStyleSheet(btn_style_blue)
        device_layout.addWidget(self.btn_switch_connect, 5, 2)
    
        
    
        self.groupbox_test_item = QtWidgets.QGroupBox("Test Items")
        self.groupbox_test_item.setFont(self.font)
        self.groupbox_test_item.setStyleSheet(
            "border: 1px solid grey; background-color: transparent; border-radius: 15px;"
        )
        left_layout.addWidget(self.groupbox_test_item, stretch=3)
    
        test_layout = QGridLayout(self.groupbox_test_item)
        test_layout.setContentsMargins(10, 30, 10, 10)
        test_layout.setSpacing(10)

        self.test_checkboxes = []
        for item in self._thread_rr_worker.test_item_func_map.keys():
            cb = QCheckBox(item)
            cb.setFont(self.font)
            cb.setStyleSheet("QCheckBox { background-color: transparent; border: none; }")
            self.test_checkboxes.append(cb)
        
        test_layout.addWidget(self.test_checkboxes[0], 0, 0)
        test_layout.addWidget(self.test_checkboxes[1], 1, 0)
        group_button_gc_directions = QtWidgets.QButtonGroup(self)
        self.gc_directions_rb = []
        for i, direction in enumerate(["TX", "RX"]):
            rb = QRadioButton(direction)
            rb.setFont(self.font)
            rb.setStyleSheet("QRadioButton { background-color: transparent; border: none; }")
            self.gc_directions_rb.append(rb)
            test_layout.addWidget(rb, 1, i + 1)
            group_button_gc_directions.addButton(rb)
        self.gc_directions_rb[0].setChecked(True)

        test_layout.addWidget(self.test_checkboxes[2], 2, 0)
        self.tx_pols_cb = []
        for i, pol in enumerate(["P45", "N45"]):
            cb = QCheckBox(pol)
            cb.setFont(self.font)
            cb.setStyleSheet("QCheckBox { background-color: transparent; border: none; }")
            self.tx_pols_cb.append(cb)
            test_layout.addWidget(cb, 2, i + 1)
        self.tx_pols_cb[0].setChecked(True)

        test_layout.addWidget(self.test_checkboxes[3], 3, 0)
        group_button_rx_pols = QtWidgets.QButtonGroup(self)
        self.rx_pols_rb = []
        for i, pol in enumerate(["V", "H"]):
            rb = QRadioButton(pol)
            rb.setFont(self.font)
            rb.setStyleSheet("QRadioButton { background-color: transparent; border: none; }")
            self.rx_pols_rb.append(rb)
            test_layout.addWidget(rb, 3, i + 1)
            group_button_rx_pols.addButton(rb)
        self.rx_pols_rb[1].setChecked(True)

        self.test_checkboxes[0].setEnabled(False)
        self.test_checkboxes[1].setEnabled(False)
        self.test_checkboxes[2].setEnabled(False)
        self.test_checkboxes[3].setChecked(True)
    
        right_layout = QVBoxLayout()
        right_frame = QFrame()
        right_frame.setLayout(right_layout)
        bottom_layout.addWidget(right_frame, stretch=4)
    
        self.text_info = QtWidgets.QTextEdit()
        self.text_info.setFont(self.font)
        self.text_info.setReadOnly(True)
        self.text_info.setStyleSheet("background-color: white; border-radius: 15px;")
        right_layout.addWidget(self.text_info)





    def setup_control(self):
        self.btn_aim_connect.clicked.connect(self.btn_aim_connect_clicked)
        self.btn_sg_connect.clicked.connect(self.btn_sg_connect_clicked)
        self.btn_sa_connect.clicked.connect(self.btn_sa_connect_clicked)
        self.btn_switch_connect.clicked.connect(self.btn_switch_connect_clicked)
        self.btn_run.clicked.connect(self.btn_run_clicked)
        self.btn_abort.clicked.connect(self.btn_abort_clicked)
        self.btn_ts_stop.clicked.connect(self.btn_ts_stop_clicked)
        self.checkbox_logseq.clicked.connect(self.checkbox_logseq_checked)
        self.combobox_aim_type.currentIndexChanged.connect(self.combobox_aim_type_changed)
        
    def combobox_aim_type_changed(self):
        if self.combobox_aim_type.currentText() == "nova":
            self.test_checkboxes[0].setEnabled(True)
            self.test_checkboxes[1].setEnabled(True)
            self.test_checkboxes[2].setEnabled(True)
        elif self.combobox_aim_type.currentText() == "gelato_hoya":
            self.test_checkboxes[0].setChecked(False)
            self.test_checkboxes[1].setChecked(False)
            self.test_checkboxes[2].setChecked(False)
            self.test_checkboxes[0].setEnabled(False)
            self.test_checkboxes[1].setEnabled(False)
            self.test_checkboxes[2].setEnabled(False)
            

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

    def _list_from_gui(self, start, end, step):
        start = float(start.text())
        end = float(end.text())
        step = float(step.text())
        if start == end:
            return [start]
        return np.arange(start, end + step/2, step).tolist()

    def read_csv_es(self):
        return
        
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

        sg_power_start = -31
        sg_power_end = 5
        sg_power_step = 1
        sg_power_list = list(np.arange(sg_power_start, sg_power_end + 0.001, sg_power_step))


        self._gui_params["es_table"] = {}

        for freq in self._gui_params["freq_list"]:
            rf_freq = freq["rf"]
            self._gui_params["es_table"][rf_freq] = {}
        
        row = 1
        for sg_power in sg_power_list:
            for freq in self._gui_params["freq_list"]:
                freq_index = freq["index"]
                rf_freq = freq["rf"]
                self._gui_params["es_table"][rf_freq][sg_power] = round((float)(csv_rows[row][freq_index]), 2)
            row = row + 1


        csv_file.close()


        self._logger.print("evm sacn table={}".format(self._gui_params["es_table"]))

    def setup_gui_params(self):
        self._gui_params = {}

        sn = self._gui_params["aim_sn"] = self.line_aim_sn.text()
        if len(sn) > 0:
            self._thread_rr_worker.write_aim_sn(sn)
            self.append_info("Wrote AiM SN: {}".format(sn))
        else:
            self.append_info("Invalid SN")

        self._gui_params["freq_list"] = []
        for cb, freq in zip(self.freq_checkboxes, self._json_config["frequency"]):
            if cb.isChecked():
                self._gui_params["freq_list"].append(freq)

        if len(self._gui_params["freq_list"]) == 0:
            self.append_info("No Frequency is selected")
            return False

        self.read_csv_es()

        for rb in self.gc_directions_rb:
            if rb.isChecked():
                self._gui_params["gc_direction"] = rb.text().lower()
                break

        for rb in self.rx_pols_rb:
            if rb.isChecked():
                self._gui_params["rx_pol"] = rb.text().lower()
                break

        self._gui_params["tx_pol"] = []
        for cb in self.tx_pols_cb:
            if cb.isChecked():
                self._gui_params["tx_pol"].append(cb.text().lower())

        self._gui_params["test_list"] = []
        for cb in self.test_checkboxes:
            if cb.isChecked():
                self._gui_params["test_list"].append(cb.text())
        if len(self._gui_params["test_list"]) == 0:
            self.append_info("No test item is selected")
            return False


        self._gui_params["atten_list"] = self._list_from_gui(self.line_atten_start, self.line_atten_end, self.line_atten_step)
        self._gui_params["sg_power_list"] = self._list_from_gui(self.line_sg_power_start, self.line_sg_power_end, self.line_sg_power_step)
        self._gui_params["eis_list"] = self._list_from_gui(self.line_eis_start, self.line_eis_end, self.line_eis_step)

        self._gui_params["cable_loss_tx"] = self._json_config["cable_loss_tx"]
        self._gui_params["cable_loss_rx"] = self._json_config["cable_loss_rx"]

        self._gui_params["es_table"] = self._json_config["es"]

        self._gui_params["tt_warmup"] = int(self.line_tt_warmup.text())
        self._gui_params["tt_cooldown"] = int(self.line_tt_cooldown.text())

        self._gui_params["aim_type"] = self.combobox_aim_type.currentText().lower()

        self._thread_rr_worker.set_gui_params(self._gui_params)

        return True

    def btn_run_clicked(self):
        self.text_info.clear()
        self.label_timer.setText("0:0")
        
        if self.setup_gui_params() is False:
            return
        
        
        self._sync.rr_abort = False
        self._sync.rr_ts_stop = False
        self._sync.rr_pass = True

        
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
        self._sync.rr_abort = False

    def btn_ts_stop_clicked(self):
        self._sync.rr_ts_stop = True
        if self._thread_rr_worker.isRunning():
            dialog = message_dialog("Stop", "Processing...", "blue", self)
            self._thread_rr_worker.stop()
            self._thread_rr_worker.wait()
            dialog.close()
        self.ui_behavior("run_done")
        self._sync.rr_ts_stop = False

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
                self.aim_connected = self._rr_core.aim_connect(self.line_aim_com.text(), self.combobox_aim_type.currentText().lower())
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

    def btn_sg_connect_clicked(self):
        if self.btn_sg_connect.text().lower() == "connect":
            dialog = message_dialog("COM port", "Connecting...", "#056FE2", self)
            self.update_widget(self.btn_sg_connect, enable=False, text="Connecting...")
            self.update_widget(self.line_sg_ip, enable=False)
            exception_occurred = False
            exception_info = ""
            try:
                self.sg_connected = self._rr_core.sg_connect(self.line_sg_ip.text())
            except Exception as e:
                exception_occurred = True
                exception_info = e
            if self.sg_connected is False or exception_occurred is True:
                self.popup_message_box("Error", "SG connecting error {}".format(exception_info))
                self.update_widget(self.btn_sg_connect, enable=True, text="Connect", style=style_button_enable)
                self.update_widget(self.line_sg_ip, enable=True)
            else:
                self.update_widget(self.btn_sg_connect, enable=True, text="Disconnect", style=style_button_enable)
                self.update_widget(self.line_sg_ip, enable=False)
            dialog.close()
        else:
            self._rr_core.sg_disconnect()
            self.sg_connected = False
            self.update_widget(self.btn_sg_connect, enable=True, text="Connect", style=style_button_enable)

        self.device_check()

    def btn_sa_connect_clicked(self):
        if self.btn_sa_connect.text().lower() == "connect":
            dialog = message_dialog("COM port", "Connecting...", "#056FE2", self)
            self.update_widget(self.btn_sa_connect, enable=False, text="Connecting...")
            self.update_widget(self.line_sa_ip, enable=False)
            exception_occurred = False
            exception_info = ""
            try:
                self.sa_connected = self._rr_core.sa_connect(self.line_sa_ip.text())
            except Exception as e:
                exception_occurred = True
                exception_info = e
            if self.sa_connected is False or exception_occurred is True:
                self.popup_message_box("Error", "SA connecting error {}".format(exception_info))
                self.update_widget(self.btn_sa_connect, enable=True, text="Connect", style=style_button_enable)
                self.update_widget(self.line_sa_ip, enable=True)
            else:
                self.update_widget(self.btn_sa_connect, enable=True, text="Disconnect", style=style_button_enable)
                self.update_widget(self.line_sa_ip, enable=False)
            dialog.close()
        else:
            self._rr_core.sa_disconnect()
            self.sa_connected = False
            self.update_widget(self.btn_sa_connect, enable=True, text="Connect", style=style_button_enable)

        self.device_check()

    def btn_switch_connect_clicked(self):
        if self.btn_switch_connect.text().lower() == "connect":
            dialog = message_dialog("COM port", "Connecting...", "#056FE2", self)
            self.update_widget(self.btn_switch_connect, enable=False, text="Connecting...")
            self.update_widget(self.line_switch_comport, enable=False)
            exception_occurred = False
            exception_info = ""
            try:
                self.switch_connected = self._rr_core.switch_connect(self.line_switch_comport.text())
            except Exception as e:
                exception_occurred = True
                exception_info = e
            if self.switch_connected is False or exception_occurred is True:
                self.popup_message_box("Error", "Switch connecting error {}".format(exception_info))
                self.update_widget(self.btn_switch_connect, enable=True, text="Connect", style=style_button_enable)
                self.update_widget(self.line_switch_comport, enable=True)
            else:
                self.update_widget(self.btn_switch_connect, enable=True, text="Disconnect", style=style_button_enable)
                self.update_widget(self.line_switch_comport, enable=False)
            dialog.close()
        else:
            self._rr_core.switch_disconnect()
            self.switch_connected = False
            self.update_widget(self.btn_switch_connect, enable=True, text="Connect", style=style_button_enable)

        # self.device_check()

    def device_check(self):
        if self.aim_connected is True and self.sg_connected is True and self.sa_connected is True:
            self.ui_behavior("ready")
        else:
            self.ui_behavior("init")

    def ui_behavior(self, scenario):
        if scenario == "run":
            self.update_widget(self.btn_run, enable=False, style=style_button_disable)
            self.update_widget(self.btn_abort, enable=True, style=style_button_enable)
            self.update_widget(self.btn_ts_stop, enable=True, style=style_button_enable)
            self.update_widget(self.label_status, style=style_status_blue, text="Running")
            self.update_widget(self.btn_aim_connect, enable=False, style=style_button_disable)
            self.update_widget(self.btn_sg_connect, enable=False, style=style_button_disable)
            self.update_widget(self.btn_sa_connect, enable=False, style=style_button_disable)
            self.update_widget(self.btn_switch_connect, enable=False, style=style_button_disable)
        elif scenario == "run_done":
            self.update_widget(self.btn_run, enable=True, style=style_button_enable)
            self.update_widget(self.btn_abort, enable=False, style=style_button_disable)
            self.update_widget(self.btn_ts_stop, enable=False, style=style_button_disable)
            if self._sync.rr_abort is True:
                pass
            else:
                self.update_widget(self.label_status, style=style_status_lightgreen, text="Finished")
            self.update_widget(self.btn_aim_connect, enable=True, style=style_button_enable)
            self.update_widget(self.btn_sg_connect, enable=True, style=style_button_enable)
            self.update_widget(self.btn_sa_connect, enable=True, style=style_button_enable)
            self.update_widget(self.btn_switch_connect, enable=True, style=style_button_enable)
            self.timer_stop()
        elif scenario == "ready":
            self.update_widget(self.btn_run, enable=True, style=style_button_enable)
            self.update_widget(self.btn_abort, enable=False, style=style_button_disable)
            self.update_widget(self.btn_ts_stop, enable=False, style=style_button_disable)
            self.update_widget(self.label_status, style=style_status_lightblue, text="Ready")
            self.update_widget(self.btn_aim_connect, enable=True, style=style_button_enable)
            self.update_widget(self.btn_sg_connect, enable=True, style=style_button_enable)
            self.update_widget(self.btn_sa_connect, enable=True, style=style_button_enable)
            self.update_widget(self.btn_switch_connect, enable=True, style=style_button_enable)
        elif scenario == "init":
            self.update_widget(self.btn_run, enable=False, style=style_button_disable)
            self.update_widget(self.btn_abort, enable=False, style=style_button_disable)
            self.update_widget(self.btn_ts_stop, enable=False, style=style_button_disable)
            self.update_widget(self.label_status, style=style_status_lightgrey, text="Offline")
            self.update_widget(self.btn_aim_connect, enable=True, style=style_button_enable)
            self.update_widget(self.btn_sg_connect, enable=True, style=style_button_enable)
            self.update_widget(self.btn_sa_connect, enable=True, style=style_button_enable)
            self.update_widget(self.btn_switch_connect, enable=True, style=style_button_enable)
        elif scenario == "abort":
            self.update_widget(self.btn_run, enable=False, style=style_button_disable)
            self.update_widget(self.btn_abort, enable=False, style=style_button_disable)
            self.update_widget(self.btn_ts_stop, enable=False, style=style_button_disable)
            self.update_widget(self.label_status, style=style_status_orange, text="Aborting")
            self.timer_stop()
        elif scenario == "abort_done":
            self.update_widget(self.btn_run, enable=True, style=style_button_enable)
            self.update_widget(self.btn_abort, enable=False, style=style_button_disable)
            self.update_widget(self.btn_ts_stop, enable=False, style=style_button_disable)
            self.update_widget(self.label_status, style=style_status_orange, text="Abort")
            self.update_widget(self.btn_aim_connect, enable=True, style=style_button_enable)
            self.update_widget(self.btn_sg_connect, enable=True, style=style_button_enable)
            self.update_widget(self.btn_sa_connect, enable=True, style=style_button_enable)
            self.update_widget(self.btn_switch_connect, enable=True, style=style_button_enable)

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




