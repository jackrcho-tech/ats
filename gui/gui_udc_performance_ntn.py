import os
import sys
import time
import datetime
import pandas as pd
import numpy as np
import csv
from decimal import Decimal, getcontext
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
from logic.ats_sequencer_udc_performance_ntn import ats_sequencer_udc_performance_ntn


class up_worker(QThread):

    @property
    def test_item_func_map(self):
        return self._test_item_func_map
    
    def __init__(self, up_core):
        super().__init__()
        self._logger = logger
        self._sync = ats_sync()
        self._up_core = up_core
        self._stop_thread = False
        self._test_item_func_map = {
            "tx performance":
            {
                "exec": partial(
                    self._up_core.run_tx, 
                    callback_info=self.update_info
                ),
                "report": self.generate_tx_report
            },
            "rx performance":
            {
                "exec": partial(
                    self._up_core.run_rx, 
                    callback_info=self.update_info
                ),
                "report": self.generate_rx_report
            },
        }
    

    update_signal_info = pyqtSignal(str)
    update_signal_ui_behavior = pyqtSignal(str)
    
    def set_gui_params(self, gui_params):
        self._gui_params = gui_params

    def abort_check(self):
        return self._sync.udc_abort

    def run(self):
        self._stop_thread = False
        rtn = self._up_core.setup(self._gui_params)
        if rtn is False:
            self.update_signal_ui_behavior.emit("abort_done")
            self._logger.print("setup error")
            return
        
        info = "Start"
        self.update_signal_info.emit(info)

        for test_item in [self._gui_params["test_item"]]:
            if self._stop_thread:
                break
            self.update_info("\n===={} execution started====\n".format(test_item))
            rtn = self._test_item_func_map[test_item]["exec"]()
            self.update_info("\n===={} execution ended====\n".format(test_item))
            self.update_info("\n===={} report generation started====\n".format(test_item))
            self._test_item_func_map[test_item]["report"](rtn)
            self.update_info("\n===={} report generation ended====\n".format(test_item))
        self.update_signal_ui_behavior.emit("run_done")
        self._up_core.finish()

    def update_info(self, msg):
        self.update_signal_info.emit(msg)
        self._logger.seq(msg)

    def stop(self):
        self._stop_thread = True

    def generate_tx_report(self, data):
        if data is None:
            return
        xlsx_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
        title = "UDC_NTN_Report_TX"
        for channel in self._gui_params["channel"]:
            if channel == "1":
                band = "(1)ka"
            elif channel == "2":
                band = "(2)k"
            writing_list = []
            row = ["TX"]
            writing_list.append(row)
            row = ["IF", "LO", "VOUT", "RF", "SG Power", "Power", "EVM"]
            writing_list.append(row)
            for freq in self._gui_params["if_freq"][channel]:
                for lo in self._gui_params["lo"][channel]:
                    for vout in self._gui_params["vout"]:
                        for sg_power in self._gui_params["sg_power"][channel]:
                            the_data = data[channel][freq][sg_power][lo][vout]
                            if the_data["eirp"] is not None and the_data["evm"] is not None:
                                row = [freq, lo, vout, freq+lo, sg_power, the_data["eirp"], the_data["evm"]]
                                writing_list.append(row)    
            xlsx_data = pd.DataFrame(writing_list)
            self._logger.xlsx_general(title, xlsx_time, xlsx_data, band)

    def generate_rx_report(self, data):
        if data is None:
            return
        xlsx_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
        title = "UDC_NTN_Report_RX"
        for channel in self._gui_params["channel"]:
            if channel == "1":
                band = "(1)ka"
            elif channel == "2":
                band = "(2)k"
            writing_list = []
            row = ["RX"]
            writing_list.append(row)
            row = ["RF", "SG Power", "LO", "IF", "Power", "EVM"]
            writing_list.append(row)
            for freq in self._gui_params["rf_freq"][channel]:
                for sg_power in self._gui_params["sg_power"][channel]:
                    for lo in self._gui_params["lo"][channel]:
                        the_data = data[channel][freq][sg_power][lo]
                        if the_data["eirp"] is not None and the_data["evm"] is not None:
                            row = [freq, sg_power, lo, freq-lo, the_data["eirp"], the_data["evm"]]
                            writing_list.append(row)
            xlsx_data = pd.DataFrame(writing_list)
            self._logger.xlsx_general(title, xlsx_time, xlsx_data, band)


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


class gui_udc_performance_ntn(QMainWindow):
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
            self._up_core.teardown() 
            dialog.close()
            event.accept()
        else:
            event.ignore()

    def __init__(self):
        super().__init__()
        self._sync = ats_sync()
        self._logger = logger
        _jsoner = jsoner
        try:
            config_path = pather.gen_config_path("config_udc_performance.json")
            self._json_config = _jsoner.read_json_file(config_path)
        except:
            pass
        # for freq in self._json_config["frequency"]:
        #     freq["lo"] = float(freq["lo"])
        #     freq["rf"] = float(freq["rf"])
        #     freq["if"] = round(freq["rf"] - freq["lo"]*4, 3)
        # print(self._json_config)
        self._up_core = ats_sequencer_udc_performance_ntn()
        self.sg_connected = False
        self.sa_connected = False
        self.udc_connected = False

        self._thread_up_worker = up_worker(self._up_core)
        self._thread_up_worker.update_signal_info.connect(self.append_info)
        self._thread_up_worker.update_signal_ui_behavior.connect(self.ui_behavior)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.timer_update)
        
        self.font = QtGui.QFont("Century Gothic", 14, QtGui.QFont.Bold)
        self.status_font = QtGui.QFont("Century Gothic", 48, QtGui.QFont.Bold)

        self.setup_ui()
        self.setup_control()
        self.ui_behavior("init")
        self.show()

    def setup_ui(self):
        self.setWindowTitle("UDC Performance NTN")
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
    
        if_freq_label = QLabel("(ka) IF Freq. (for TX) (GHz) (Start/End/Step)")
        if_freq_label.setFont(self.font)
        if_freq_label.setStyleSheet(label_style)
        config_layout.addWidget(if_freq_label, 0, 0)
    
        self.line_if_freq_start_ka = QLineEdit("")
        self.line_if_freq_start_ka.setValidator(QDoubleValidator())
        self.line_if_freq_start_ka.setFixedHeight(40)
        self.line_if_freq_start_ka.setText("2")
        self.line_if_freq_start_ka.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_if_freq_start_ka, 0, 1)
    
        self.line_if_freq_end_ka = QLineEdit("")
        self.line_if_freq_end_ka.setValidator(QDoubleValidator())
        self.line_if_freq_end_ka.setFixedHeight(40)
        self.line_if_freq_end_ka.setText("6")
        self.line_if_freq_end_ka.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_if_freq_end_ka, 0, 2)
    
        self.line_if_freq_step_ka = QLineEdit("")
        self.line_if_freq_step_ka.setValidator(QDoubleValidator())
        self.line_if_freq_step_ka.setFixedHeight(40)
        self.line_if_freq_step_ka.setText("0.1")
        self.line_if_freq_step_ka.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_if_freq_step_ka, 0, 3)

        if_freq_label = QLabel("(k) IF Freq. (for TX) (GHz) (Start/End/Step)")
        if_freq_label.setFont(self.font)
        if_freq_label.setStyleSheet(label_style)
        config_layout.addWidget(if_freq_label, 1, 0)
    
        self.line_if_freq_start_k = QLineEdit("")
        self.line_if_freq_start_k.setValidator(QDoubleValidator())
        self.line_if_freq_start_k.setFixedHeight(40)
        self.line_if_freq_start_k.setText("0.8")
        self.line_if_freq_start_k.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_if_freq_start_k, 1, 1)
    
        self.line_if_freq_end_k = QLineEdit("")
        self.line_if_freq_end_k.setValidator(QDoubleValidator())
        self.line_if_freq_end_k.setFixedHeight(40)
        self.line_if_freq_end_k.setText("3.5")
        self.line_if_freq_end_k.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_if_freq_end_k, 1, 2)
    
        self.line_if_freq_step_k = QLineEdit("")
        self.line_if_freq_step_k.setValidator(QDoubleValidator())
        self.line_if_freq_step_k.setFixedHeight(40)
        self.line_if_freq_step_k.setText("0.1")
        self.line_if_freq_step_k.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_if_freq_step_k, 1, 3)

        rf_freq_label = QLabel("(ka) RF Freq. (for RX) (GHz) (Start/End/Step)")
        rf_freq_label.setFont(self.font)
        rf_freq_label.setStyleSheet(label_style)
        config_layout.addWidget(rf_freq_label, 2, 0)
    
        self.line_rf_freq_start_ka = QLineEdit("")
        self.line_rf_freq_start_ka.setValidator(QDoubleValidator())
        self.line_rf_freq_start_ka.setFixedHeight(40)
        self.line_rf_freq_start_ka.setText("27")
        self.line_rf_freq_start_ka.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_rf_freq_start_ka, 2, 1)
    
        self.line_rf_freq_end_ka = QLineEdit("")
        self.line_rf_freq_end_ka.setValidator(QDoubleValidator())
        self.line_rf_freq_end_ka.setFixedHeight(40)
        self.line_rf_freq_end_ka.setText("30")
        self.line_rf_freq_end_ka.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_rf_freq_end_ka, 2, 2)
    
        self.line_rf_freq_step_ka = QLineEdit("")
        self.line_rf_freq_step_ka.setValidator(QDoubleValidator())
        self.line_rf_freq_step_ka.setFixedHeight(40)
        self.line_rf_freq_step_ka.setText("0.1")
        self.line_rf_freq_step_ka.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_rf_freq_step_ka, 2, 3)


        rf_freq_label = QLabel("(k) RF Freq. (for RX) (GHz) (Start/End/Step)")
        rf_freq_label.setFont(self.font)
        rf_freq_label.setStyleSheet(label_style)
        config_layout.addWidget(rf_freq_label, 3, 0)
    
        self.line_rf_freq_start_k = QLineEdit("")
        self.line_rf_freq_start_k.setValidator(QDoubleValidator())
        self.line_rf_freq_start_k.setFixedHeight(40)
        self.line_rf_freq_start_k.setText("17.3")
        self.line_rf_freq_start_k.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_rf_freq_start_k, 3, 1)
    
        self.line_rf_freq_end_k = QLineEdit("")
        self.line_rf_freq_end_k.setValidator(QDoubleValidator())
        self.line_rf_freq_end_k.setFixedHeight(40)
        self.line_rf_freq_end_k.setText("20.2")
        self.line_rf_freq_end_k.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_rf_freq_end_k, 3, 2)
    
        self.line_rf_freq_step_k = QLineEdit("")
        self.line_rf_freq_step_k.setValidator(QDoubleValidator())
        self.line_rf_freq_step_k.setFixedHeight(40)
        self.line_rf_freq_step_k.setText("0.1")
        self.line_rf_freq_step_k.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_rf_freq_step_k, 3, 3)

        sg_power_label = QLabel("(ka) SG Power (Start/End/Step)")
        sg_power_label.setFont(self.font)
        sg_power_label.setStyleSheet(label_style)
        config_layout.addWidget(sg_power_label, 4, 0)

        self.line_sg_power_start_ka = QLineEdit("")
        self.line_sg_power_start_ka.setValidator(QDoubleValidator())
        self.line_sg_power_start_ka.setFixedHeight(40)
        self.line_sg_power_start_ka.setText("-40")
        self.line_sg_power_start_ka.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_sg_power_start_ka, 4, 1)
    
        self.line_sg_power_end_ka = QLineEdit("")
        self.line_sg_power_end_ka.setValidator(QDoubleValidator())
        self.line_sg_power_end_ka.setFixedHeight(40)
        self.line_sg_power_end_ka.setText("-25")
        self.line_sg_power_end_ka.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_sg_power_end_ka, 4, 2)
    
        self.line_sg_power_step_ka = QLineEdit("")
        self.line_sg_power_step_ka.setValidator(QDoubleValidator())
        self.line_sg_power_step_ka.setFixedHeight(40)
        self.line_sg_power_step_ka.setText("5")
        self.line_sg_power_step_ka.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_sg_power_step_ka, 4, 3)



        sg_power_label = QLabel("(k) SG Power (Start/End/Step)")
        sg_power_label.setFont(self.font)
        sg_power_label.setStyleSheet(label_style)
        config_layout.addWidget(sg_power_label, 5, 0)

        self.line_sg_power_start_k = QLineEdit("")
        self.line_sg_power_start_k.setValidator(QDoubleValidator())
        self.line_sg_power_start_k.setFixedHeight(40)
        self.line_sg_power_start_k.setText("-40")
        self.line_sg_power_start_k.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_sg_power_start_k, 5, 1)
    
        self.line_sg_power_end_k = QLineEdit("")
        self.line_sg_power_end_k.setValidator(QDoubleValidator())
        self.line_sg_power_end_k.setFixedHeight(40)
        self.line_sg_power_end_k.setText("-25")
        self.line_sg_power_end_k.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_sg_power_end_k, 5, 2)
    
        self.line_sg_power_step_k = QLineEdit("")
        self.line_sg_power_step_k.setValidator(QDoubleValidator())
        self.line_sg_power_step_k.setFixedHeight(40)
        self.line_sg_power_step_k.setText("5")
        self.line_sg_power_step_k.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_sg_power_step_k, 5, 3)


        lo_label = QLabel("(ka) LO: (Start/End/Step)")
        lo_label.setFont(self.font)
        lo_label.setStyleSheet(label_style)
        config_layout.addWidget(lo_label, 6, 0)

        self.line_lo_start_ka = QLineEdit("")
        self.line_lo_start_ka.setValidator(QDoubleValidator())
        self.line_lo_start_ka.setFixedHeight(40)
        self.line_lo_start_ka.setText("25")
        self.line_lo_start_ka.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_lo_start_ka, 6, 1)
    
        self.line_lo_end_ka = QLineEdit("")
        self.line_lo_end_ka.setValidator(QDoubleValidator())
        self.line_lo_end_ka.setFixedHeight(40)
        self.line_lo_end_ka.setText("27.5")
        self.line_lo_end_ka.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_lo_end_ka, 6, 2)
    
        self.line_lo_step_ka = QLineEdit("")
        self.line_lo_step_ka.setValidator(QDoubleValidator())
        self.line_lo_step_ka.setFixedHeight(40)
        self.line_lo_step_ka.setText("0.5")
        self.line_lo_step_ka.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_lo_step_ka, 6, 3)


        lo_label = QLabel("(k) LO: (Start/End/Step)")
        lo_label.setFont(self.font)
        lo_label.setStyleSheet(label_style)
        config_layout.addWidget(lo_label, 7, 0)

        self.line_lo_start_k = QLineEdit("")
        self.line_lo_start_k.setValidator(QDoubleValidator())
        self.line_lo_start_k.setFixedHeight(40)
        self.line_lo_start_k.setText("16.35")
        self.line_lo_start_k.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_lo_start_k, 7, 1)
    
        self.line_lo_end_k = QLineEdit("")
        self.line_lo_end_k.setValidator(QDoubleValidator())
        self.line_lo_end_k.setFixedHeight(40)
        self.line_lo_end_k.setText("20.85")
        self.line_lo_end_k.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_lo_end_k, 7, 2)
    
        self.line_lo_step_k = QLineEdit("")
        self.line_lo_step_k.setValidator(QDoubleValidator())
        self.line_lo_step_k.setFixedHeight(40)
        self.line_lo_step_k.setText("0.5")
        self.line_lo_step_k.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_lo_step_k, 7, 3)

        vout_label = QLabel("VOUT: (for TX) (Start/End/Step)")
        vout_label.setFont(self.font)
        vout_label.setStyleSheet(label_style)
        config_layout.addWidget(vout_label, 8, 0)

        self.line_vout_start = QLineEdit("")
        self.line_vout_start.setValidator(QDoubleValidator())
        self.line_vout_start.setFixedHeight(40)
        self.line_vout_start.setText("0")
        self.line_vout_start.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_vout_start, 8, 1)
    
        self.line_vout_end = QLineEdit("")
        self.line_vout_end.setValidator(QDoubleValidator())
        self.line_vout_end.setFixedHeight(40)
        self.line_vout_end.setText("2.6")
        self.line_vout_end.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_vout_end, 8, 2)
    
        self.line_vout_step = QLineEdit("")
        self.line_vout_step.setValidator(QDoubleValidator())
        self.line_vout_step.setFixedHeight(40)
        self.line_vout_step.setText("0.2")
        self.line_vout_step.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        config_layout.addWidget(self.line_vout_step, 8, 3)
    
        self.checkbox_logseq = QCheckBox("Enable Log")
        self.checkbox_logseq.setFont(self.font)
        self.checkbox_logseq.setStyleSheet("QCheckBox { background-color: transparent; border: none; }")
        config_layout.addWidget(self.checkbox_logseq, 9, 0)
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

        self.label_udc_com = QLabel("UDC COM:")
        self.label_udc_com.setFont(self.font)
        self.label_udc_com.setFixedHeight(40)
        self.label_udc_com.setStyleSheet(label_style)
        device_layout.addWidget(self.label_udc_com, 2, 0)
    
        self.line_udc_com = QLineEdit("10")
        self.line_udc_com.setValidator(QIntValidator())
        self.line_udc_com.setFixedHeight(40)
        self.line_udc_com.setStyleSheet(
            "border: 1px solid #056FE2; border-radius: 20px; padding: 5px;"
        )
        device_layout.addWidget(self.line_udc_com, 2, 1)

        self.btn_udc_connect = QPushButton("Connect")
        self.btn_udc_connect.setFont(self.font)
        self.btn_udc_connect.setFixedHeight(40)
        self.btn_udc_connect.setStyleSheet(btn_style_blue)
        device_layout.addWidget(self.btn_udc_connect, 2, 2)

        self.label_sg_ip = QLabel("SG IP:")
        self.label_sg_ip.setFont(self.font)
        self.label_sg_ip.setFixedHeight(40)
        self.label_sg_ip.setStyleSheet(label_style)
        device_layout.addWidget(self.label_sg_ip, 3, 0)
    
        self.line_sg_ip = QLineEdit("192.168.17.6")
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
    
        self.groupbox_test_item = QtWidgets.QGroupBox("Test Items")
        self.groupbox_test_item.setFont(self.font)
        self.groupbox_test_item.setStyleSheet(
            "border: 1px solid grey; background-color: transparent; border-radius: 15px;"
        )
        left_layout.addWidget(self.groupbox_test_item, stretch=3)
    
        test_layout = QGridLayout(self.groupbox_test_item)
        test_layout.setContentsMargins(10, 30, 10, 10)
        test_layout.setSpacing(10)

        group_button_test_item = QtWidgets.QButtonGroup(self)
        self.test_item_rb = []
        for i, item in enumerate(self._thread_up_worker.test_item_func_map.keys()):
            rb = QRadioButton(item)
            rb.setFont(self.font)
            rb.setStyleSheet("QRadioButton { background-color: transparent; border: none; }")
            self.test_item_rb.append(rb)
            test_layout.addWidget(rb, 0, i)
            group_button_test_item.addButton(rb)
        self.test_item_rb[0].setChecked(True)

        self.channel_checkboxes = []
        for i, channel in enumerate(["1(ka)", "2(k)"]):
            cb = QCheckBox(channel)
            cb.setFont(self.font)
            cb.setStyleSheet("QCheckBox { background-color: transparent; border: none; }")
            self.channel_checkboxes.append(cb)
            test_layout.addWidget(cb, 1, i)
        self.channel_checkboxes[1].setChecked(True)
        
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
        self.btn_udc_connect.clicked.connect(self.btn_udc_connect_clicked)
        self.btn_sg_connect.clicked.connect(self.btn_sg_connect_clicked)
        self.btn_sa_connect.clicked.connect(self.btn_sa_connect_clicked)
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

    def _list_from_gui(self, start, end, step):
        getcontext().prec = 28
        start = Decimal(start.text())
        end = Decimal(end.text())
        step = Decimal(step.text())
        rtn_list = []
        while start <= end:
            rtn_list.append(float(start))
            start += step
        return rtn_list

    def setup_gui_params(self):
        self._gui_params = {}

        for rb in self.test_item_rb:
            if rb.isChecked():
                self._gui_params["test_item"] = rb.text().lower()
                break

        self._gui_params["channel"] = []
        for cb in self.channel_checkboxes:
            if cb.isChecked():
                self._gui_params["channel"].append(cb.text()[0])
        if len(self._gui_params["channel"]) == 0:
            self.append_info("No testing channel(band) is selected")
            return False

        self._gui_params["if_freq"] = {}
        self._gui_params["if_freq"]["1"] = self._list_from_gui(self.line_if_freq_start_ka, self.line_if_freq_end_ka, self.line_if_freq_step_ka)
        self._gui_params["if_freq"]["2"] = self._list_from_gui(self.line_if_freq_start_k, self.line_if_freq_end_k, self.line_if_freq_step_k)
        self._gui_params["rf_freq"] = {}
        self._gui_params["rf_freq"]["1"] = self._list_from_gui(self.line_rf_freq_start_ka, self.line_rf_freq_end_ka, self.line_rf_freq_step_ka)
        self._gui_params["rf_freq"]["2"] = self._list_from_gui(self.line_rf_freq_start_k, self.line_rf_freq_end_k, self.line_rf_freq_step_k)
        self._gui_params["lo"] = {}
        self._gui_params["lo"]["1"] = self._list_from_gui(self.line_lo_start_ka, self.line_lo_end_ka, self.line_lo_step_ka)
        self._gui_params["lo"]["2"] = self._list_from_gui(self.line_lo_start_k, self.line_lo_end_k, self.line_lo_step_k)
        self._gui_params["sg_power"] = {}
        self._gui_params["sg_power"]["1"] = self._list_from_gui(self.line_sg_power_start_ka, self.line_sg_power_end_ka, self.line_sg_power_step_ka)
        self._gui_params["sg_power"]["2"] = self._list_from_gui(self.line_sg_power_start_k, self.line_sg_power_end_k, self.line_sg_power_step_k)
        self._gui_params["vout"] = self._list_from_gui(self.line_vout_start, self.line_vout_end, self.line_vout_step)

        # self._gui_params["cable_loss_tx"] = self._json_config["cable_loss_tx"]
        # self._gui_params["cable_loss_rx"] = self._json_config["cable_loss_rx"]


        self._thread_up_worker.set_gui_params(self._gui_params)

        return True

    def btn_run_clicked(self):
        
        if self.setup_gui_params() is False:
            return
        self.text_info.clear()
        self.label_timer.setText("0:0")
        self._sync.udc_abort = False
        self._sync.udc_pass = True
        self.ui_behavior("run")
        self.timer_start()
        self._thread_up_worker.start()

    def btn_abort_clicked(self):
        self.ui_behavior("abort")
        self._sync.udc_abort = True
        if self._thread_up_worker.isRunning():
            dialog = message_dialog("Abort", "Aborting...", "blue", self)
            self._thread_up_worker.stop()
            self._thread_up_worker.wait()
            dialog.close()
        self.ui_behavior("abort_done")
        self._sync.udc_abort = False

    def popup_message_box(self, title, message):
        msg = QtWidgets.QMessageBox()
        msg.setWindowTitle(title)
        msg.setText(message)
        msg.exec_()

    def btn_udc_connect_clicked(self):
        if self.btn_udc_connect.text().lower() == "connect":
            dialog = message_dialog("COM port", "Connecting...", "#056FE2", self)
            self.update_widget(self.btn_udc_connect, enable=False, text="Connecting...")
            self.update_widget(self.line_udc_com, enable=False)
            exception_occurred = False
            exception_info = ""
            try:
                self.udc_connected = self._up_core.udc_connect(self.line_udc_com.text())
            except Exception as e:
                exception_occurred = True
                exception_info = e
            if self.udc_connected is False or exception_occurred is True:
                self.popup_message_box("Error", "comport connecting error {}".format(exception_info))
                self.update_widget(self.btn_udc_connect, enable=True, text="Connect", style=style_button_enable)
                self.update_widget(self.line_udc_com, enable=True)
            else:
                self.update_widget(self.btn_udc_connect, enable=True, text="Disconnect", style=style_button_enable)
                self.update_widget(self.line_udc_com, enable=False)
            dialog.close()
        else:
            self._up_core.udc_disconnect()
            self.udc_connected = False
            self.update_widget(self.btn_udc_connect, enable=True, text="Connect", style=style_button_enable)

        self.device_check()

    def btn_sg_connect_clicked(self):
        if self.btn_sg_connect.text().lower() == "connect":
            dialog = message_dialog("COM port", "Connecting...", "#056FE2", self)
            self.update_widget(self.btn_sg_connect, enable=False, text="Connecting...")
            self.update_widget(self.line_sg_ip, enable=False)
            exception_occurred = False
            exception_info = ""
            try:
                self.sg_connected = self._up_core.sg_connect(self.line_sg_ip.text())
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
                self.sa_connected = self._up_core.sa_connect(self.line_sa_ip.text())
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


    def device_check(self):
        if self.udc_connected is True and self.sg_connected is True and self.sa_connected is True:
            self.ui_behavior("ready")
        else:
            self.ui_behavior("init")

    def ui_behavior(self, scenario):
        if scenario == "run":
            self.update_widget(self.btn_run, enable=False, style=style_button_disable)
            self.update_widget(self.btn_abort, enable=True, style=style_button_enable)
            self.update_widget(self.label_status, style=style_status_blue, text="Running")
            self.update_widget(self.btn_udc_connect, enable=False, style=style_button_disable)
            self.update_widget(self.btn_sg_connect, enable=False, style=style_button_disable)
            self.update_widget(self.btn_sa_connect, enable=False, style=style_button_disable)
        elif scenario == "run_done":
            self.update_widget(self.btn_run, enable=True, style=style_button_enable)
            self.update_widget(self.btn_abort, enable=False, style=style_button_disable)
            if self._sync.udc_abort is True:
                pass
            else:
                self.update_widget(self.label_status, style=style_status_lightgreen, text="Finished")
            self.update_widget(self.btn_udc_connect, enable=True, style=style_button_enable)
            self.update_widget(self.btn_sg_connect, enable=True, style=style_button_enable)
            self.update_widget(self.btn_sa_connect, enable=True, style=style_button_enable)
            self.timer_stop()
        elif scenario == "ready":
            self.update_widget(self.btn_run, enable=True, style=style_button_enable)
            self.update_widget(self.btn_abort, enable=False, style=style_button_disable)
            self.update_widget(self.label_status, style=style_status_lightblue, text="Ready")
            self.update_widget(self.btn_udc_connect, enable=True, style=style_button_enable)
            self.update_widget(self.btn_sg_connect, enable=True, style=style_button_enable)
            self.update_widget(self.btn_sa_connect, enable=True, style=style_button_enable)
        elif scenario == "init":
            self.update_widget(self.btn_run, enable=False, style=style_button_disable)
            self.update_widget(self.btn_run, enable=True, style=style_button_enable)
            self.update_widget(self.btn_abort, enable=False, style=style_button_disable)
            self.update_widget(self.label_status, style=style_status_lightgrey, text="Offline")
            self.update_widget(self.btn_udc_connect, enable=True, style=style_button_enable)
            self.update_widget(self.btn_sg_connect, enable=True, style=style_button_enable)
            self.update_widget(self.btn_sa_connect, enable=True, style=style_button_enable)
        elif scenario == "abort":
            self.update_widget(self.btn_run, enable=False, style=style_button_disable)
            self.update_widget(self.btn_abort, enable=False, style=style_button_disable)
            self.update_widget(self.label_status, style=style_status_orange, text="Aborting")
            self.timer_stop()
        elif scenario == "abort_done":
            self.update_widget(self.btn_run, enable=True, style=style_button_enable)
            self.update_widget(self.btn_abort, enable=False, style=style_button_disable)
            self.update_widget(self.label_status, style=style_status_orange, text="Abort")
            self.update_widget(self.btn_udc_connect, enable=True, style=style_button_enable)
            self.update_widget(self.btn_sg_connect, enable=True, style=style_button_enable)
            self.update_widget(self.btn_sa_connect, enable=True, style=style_button_enable)

    def append_info(self, info):
        assert isinstance(info, str)
        self.text_info.append(info)

    def update_widget(self, ui, enable=True, text=None, style=None):
        assert ui is not None
        if text is not None:
            assert isinstance(text, str)
            ui.setText(text)
        if enable is not None:
            ui.setEnabled(enable)
        if style is not None:
            ui.setStyleSheet(style)




