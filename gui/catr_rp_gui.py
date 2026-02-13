from PyQt5 import QtWidgets, QtGui, QtCore
from PyQt5.QtCore import QTimer, QThread, pyqtSignal, Qt
from PyQt5.QtGui import QIntValidator, QDoubleValidator, QPainter
from PyQt5.QtWidgets import QApplication, QMainWindow, QTabWidget, QWidget, QFileDialog

from logic.ats_sync import ats_sync
from logic.catr_rp import catr_rp

from tool.logger import logger
from tool.pather import pather

from gui.gui_template import message_dialog, open_file_dialog, popup_message_box

from config.ats_params_catr_rp import ats_params_catr_rp

import os
import sys
import csv
import datetime
import time
import numpy as np


class rp_worker(QThread):
    def __init__(self, rp_core):
        super().__init__()
        self._logger = logger
        self._sync = ats_sync()
        self._params = ats_params_catr_rp()
        self._rp = rp_core

    update_signal_info = pyqtSignal(str)
    update_signal_finish = pyqtSignal(str)

    def abort_check(self):
        return self._sync.catr_rp_abort

    def run(self):
        self.update_signal_info.emit("Testing Start")
        self._rp.preset()
        rtn = self._rp.run()
        print("rtn={}".format(rtn))
        self._rp.teardown()
        self.update_signal_info.emit("Generating Output Data")
        self.generate_data(rtn)
        self.update_signal_finish.emit("run_done")

    def generate_data_single(self, rtn_data):
        csv_params = self._params
        freq_list = csv_params["freq_list"]
        csv_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
        for cut in csv_params["cut"]:
            csv_title = "{}_{}_{}_{}".format(csv_params["testing_type"], csv_params["direction"][0], csv_params["type"], cut)
            csv_lists = []
            csv_lists.append(["type", csv_params["type"]])
            csv_lists.append(["cut", cut])
            csv_lists.append(["freq list"].extend(freq_list))
            freq_index = -1
            for freq in freq_list:
                freq_index += 1
                csv_lists.append("{}GHz".format(freq))
                data_lists = []
                for phi in rtn_data.keys():
                    data_list = []
                    data_list.append(["phi{}".format(phi), "V-Probe", "", "H-Probe", "", "total", ""])
                    data_list.append(["theta", "mag(dB)", "phase(deg)", "mag(dB)", "phase(deg)", "mag(dB)", "phase(deg)"])
                    for theta in rtn_data[phi].keys():
                        data_list.append(
                            theta,
                            rtn_data[cut][phi][theta][freq]["osp_v"]["mlog"][freq_index],
                            rtn_data[cut][phi][theta][freq]["osp_v"]["phase"][freq_index],
                            rtn_data[cut][phi][theta][freq]["osp_h"]["mlog"][freq_index],
                            rtn_data[cut][phi][theta][freq]["osp_h"]["phase"][freq_index],
                            "", 
                            ""
                            )
                    data_lists.append(data_list)
                freq_all_data = [sum(rows, []) for rows in zip(*data_lists)]
                csv_lists.extend(freq_all_data)
            self._logger.csv(csv_title, csv_time, csv_list)

    def generate_data_sequential_beam(self, rtn_data):
        csv_params = self._params
        freq_list = csv_params["freq_list"]
        csv_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
        for cut in csv_params["cut"]:
            if cut == "az":
                beam_list = csv_params["list_az"]
            elif cut == "el":
                beam_list = csv_params["list_el"]
            for beam in beam_list:
                for dp in csv_params["dp"]
                    csv_title = "{}_{}_{}_{}_{}".format(csv_params["testing_type"], csv_params["dp"], csv_params["type"], cut, beam)
                    csv_lists = []
                    csv_lists.append(["type", csv_params["type"]])
                    csv_lists.append(["cut", cut])
                    csv_lists.append(["freq list"].extend(freq_list))
                    freq_index = -1
                    for freq in freq_list:
                        freq_index += 1
                        csv_lists.append("{}GHz".format(freq))
                        data_lists = []
                        for phi in rtn_data.keys():
                            data_list = []
                            data_list.append(["phi{}".format(phi), "V-Probe", "", "H-Probe", "", "total", ""])
                            data_list.append(["theta", "mag(dB)", "phase(deg)", "mag(dB)", "phase(deg)", "mag(dB)", "phase(deg)"])
                            for theta in rtn_data[phi].keys():
                                data_list.append(
                                    theta,
                                    rtn_data[cut][phi][theta][beam][freq]["osp_v"]["mlog"][freq_index],
                                    rtn_data[cut][phi][theta][beam][freq]["osp_v"]["phase"][freq_index],
                                    rtn_data[cut][phi][theta][beam][freq]["osp_h"]["mlog"][freq_index],
                                    rtn_data[cut][phi][theta][beam][freq]["osp_h"]["phase"][freq_index],
                                    "", 
                                    ""
                                    )
                            data_lists.append(data_list)
                        freq_all_data = [sum(rows, []) for rows in zip(*data_lists)]
                        csv_lists.extend(freq_all_data)
                    self._logger.csv(csv_title, csv_time, csv_list)

    def generate_data(self, rtn_data):
        if self._params["testing_type"] == "single":
            self.generate_data_single(rtn_data)
        elif self._params["testing_type"] == "sequential_beam":
            self.generate_data_sequential_beam(rtn_data)

    # def generate_data_single(self, rtn_data):
    #     csv_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
    #     for cut in self._params["cut"]:
    #         csv_title = "single_test_{}_{}_{}".format(self._params["direction"], cut, self._params["type"])
    #         csv_list = []
    #         csv_list.append(["phi", "theta", "mlog_v", "phase_v", "mlog_h", "phase_h"])
    #         phi = 0
    #         for theta in range(-90, 90+1, 30):
    #             csv_list.append([phi, theta, rtn_data[cut][phi][theta]["osp_v"]["mlog"], rtn_data[cut][phi][theta]["osp_v"]["phase"], rtn_data[cut][phi][theta]["osp_h"]["mlog"], rtn_data[cut][phi][theta]["osp_h"]["phase"]])
    #         self._logger.csv(csv_title, csv_time, csv_list)

    def stop(self):
        pass

style_button_enable = "border: 2px; border-radius: 20px; background-color: #056FE2; color: white"
style_button_disable = "border: 1px solid; border-color: #056FE2; border-radius: 20px; background-color: #D7F0FF; color: #056FE2"
style_status_blue = "background-color : transparent; color : blue"
style_status_orange = "background-color : transparent; color : orange"
style_status_lightgreen = "background-color : transparent; color : lightgreen"
style_status_lightblue = "background-color : transparent; color : lightblue"
style_status_red = "background-color : transparent; color : red"
style_status_lightgrey = "background-color : transparent; color : lightgrey"


class catr_rp_gui(QMainWindow):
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
            self._rp.teardown()
            dialog.close()
            event.accept()
        else:
            event.ignore()

    def __init__(self):
        super().__init__()
        self._logger = logger
        self._sync = ats_sync()
        self._params = ats_params_catr_rp()
        self._rp = catr_rp()

        self.product_list = ["IRIS", "GELATO", "UNICORN", "IRIS (HOYA)", "GELATO (HOYA)"]

        self._thread_rp_worker = rp_worker(self._rp)
        self._thread_rp_worker.update_signal_info.connect(self.append_info)
        self._thread_rp_worker.update_signal_finish.connect(self.ui_behavior)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.timer_update)
        
        self.aim_connected = False
        self.zna_connected = False
        self.udc_connected = False

        self._sync.catr_abort = False

        self.setup_ui()
        self.ui_behavior("init")
        self.show()

        self._logger.enable_seq = True

    def setup_ui(self):
        self.central_widget = QWidget(self)
        self.setCentralWidget(self.central_widget)
        self.setWindowTitle("CATR")

        self.width = 1600
        self.height = 1000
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
        label_logo = QtWidgets.QLabel(self.central_widget)
        label_logo.setGeometry(QtCore.QRect(40, 10, 150, 50))
        label_logo.setScaledContents(True)
        label_logo.setPixmap(QtGui.QPixmap(logo_path))

        self.group_settings = QtWidgets.QGroupBox("Common Settings", self.central_widget)
        self.group_settings.setGeometry(30, 100, 450, 850)
        self.group_settings.setFont(self.font)
        self.group_settings.lower()

        label_freq_start = QtWidgets.QLabel("Frequency Start:", self.group_settings)
        label_freq_start.setGeometry(10, 50, 110, 40)
        label_freq_start.setFont(self.font)
        self.line_freq_start = QtWidgets.QLineEdit('', self.group_settings)
        self.line_freq_start.setGeometry(130, 50, 60, 40)
        self.line_freq_start.setFont(self.font)
        self.line_freq_start.setText("26")
        label_freq_end = QtWidgets.QLabel("Frequency End:", self.group_settings)
        label_freq_end.setGeometry(10, 100, 110, 40)
        label_freq_end.setFont(self.font)
        self.line_freq_end = QtWidgets.QLineEdit('', self.group_settings)
        self.line_freq_end.setGeometry(130, 100, 60, 40)
        self.line_freq_end.setFont(self.font)
        self.line_freq_end.setText("27")
        label_freq_step = QtWidgets.QLabel("Frequency Step:", self.group_settings)
        label_freq_step.setGeometry(10, 150, 110, 40)
        label_freq_step.setFont(self.font)
        self.line_freq_step = QtWidgets.QLineEdit('', self.group_settings)
        self.line_freq_step.setGeometry(130, 150, 60, 40)
        self.line_freq_step.setFont(self.font)
        self.line_freq_step.setText("0.5")
        label_freq_lo = QtWidgets.QLabel("Frequency LO:", self.group_settings)
        label_freq_lo.setGeometry(10, 200, 110, 40)
        label_freq_lo.setFont(self.font)
        self.line_freq_lo = QtWidgets.QLineEdit('', self.group_settings)
        self.line_freq_lo.setGeometry(130, 200, 60, 40)
        self.line_freq_lo.setFont(self.font)
        self.line_freq_lo.setText("20.5")
        
        label_az_start = QtWidgets.QLabel("AZ Start:", self.group_settings)
        label_az_start.setGeometry(10, 250, 110, 40)
        label_az_start.setFont(self.font)
        self.line_az_start = QtWidgets.QLineEdit('', self.group_settings)
        self.line_az_start.setGeometry(130, 250, 60, 40)
        self.line_az_start.setFont(self.font)
        label_az_end = QtWidgets.QLabel("AZ End:", self.group_settings)
        label_az_end.setGeometry(10, 300, 110, 40)
        label_az_end.setFont(self.font)
        self.line_az_end = QtWidgets.QLineEdit('', self.group_settings)
        self.line_az_end.setGeometry(130, 300, 60, 40)
        self.line_az_end.setFont(self.font)
        label_el_start = QtWidgets.QLabel("EL Start:", self.group_settings)
        label_el_start.setGeometry(10, 350, 110, 40)
        label_el_start.setFont(self.font)
        self.line_el_start = QtWidgets.QLineEdit('', self.group_settings)
        self.line_el_start.setGeometry(130, 350, 60, 40)
        self.line_el_start.setFont(self.font)
        label_el_end = QtWidgets.QLabel("EL End:", self.group_settings)
        label_el_end.setGeometry(10, 400, 110, 40)
        label_el_end.setFont(self.font)
        self.line_el_end = QtWidgets.QLineEdit('', self.group_settings)
        self.line_el_end.setGeometry(130, 400, 60, 40)
        self.line_el_end.setFont(self.font)

        label_sn = QtWidgets.QLabel("SN:", self.group_settings)
        label_sn.setGeometry(10, 450, 110, 40)
        label_sn.setFont(self.font)
        self.line_sn = QtWidgets.QLineEdit('', self.group_settings)
        self.line_sn.setGeometry(130, 450, 60, 40)
        self.line_sn.setFont(self.font)
        
        label_product = QtWidgets.QLabel("Product:", self.group_settings)
        label_product.setGeometry(10, 500, 110, 40)
        label_product.setFont(self.font)
        self.combobox_product = QtWidgets.QComboBox(self.group_settings)
        for product in self.product_list:
            self.combobox_product.addItem(product)
        self.combobox_product.setGeometry(130, 500, 160, 40)  
        self.combobox_product.setFont(self.font)
        self.combobox_product.setCurrentText("UNICORN")

        label_zna_ip = QtWidgets.QLabel('ZNA IP:', self.group_settings)
        label_zna_ip.setGeometry(10, 550, 110, 40)
        label_zna_ip.setFont(self.font)
        self.line_zna_ip = QtWidgets.QLineEdit('', self.group_settings)
        self.line_zna_ip.setGeometry(130, 550, 200, 40)
        self.line_zna_ip.setFont(self.font)
        self.line_zna_ip.setText("169.254.2.50")
        self.btn_zna_connect = QtWidgets.QPushButton('Connect', self.group_settings)
        self.btn_zna_connect.setGeometry(340, 550, 80, 40)
        self.btn_zna_connect.setFont(self.font)   

        label_aim_com = QtWidgets.QLabel('AiM Comport:', self.group_settings)
        label_aim_com.setGeometry(10, 600, 110, 40)
        label_aim_com.setFont(self.font)
        self.line_aim_com = QtWidgets.QLineEdit('', self.group_settings)
        self.line_aim_com.setGeometry(130, 600, 60, 40)
        self.line_aim_com.setValidator(QIntValidator())
        self.line_aim_com.setFont(self.font)
        self.line_aim_com.setText("5")
        self.btn_aim_connect = QtWidgets.QPushButton('Connect', self.group_settings)
        self.btn_aim_connect.setGeometry(200, 600, 80, 40)
        self.btn_aim_connect.setFont(self.font)

        label_udc_com = QtWidgets.QLabel('UDC Comport:', self.group_settings)
        label_udc_com.setGeometry(10, 650, 110, 40)
        label_udc_com.setFont(self.font)
        self.line_udc_com = QtWidgets.QLineEdit('', self.group_settings)
        self.line_udc_com.setGeometry(130, 650, 60, 40)
        self.line_udc_com.setValidator(QIntValidator())
        self.line_udc_com.setFont(self.font)
        self.line_udc_com.setText("11")
        self.btn_udc_connect = QtWidgets.QPushButton('Connect', self.group_settings)
        self.btn_udc_connect.setGeometry(200, 650, 80, 40)
        self.btn_udc_connect.setFont(self.font)

        self.btn_gain_comp = QtWidgets.QPushButton("Load Gain Compensation", self.group_settings)
        self.btn_gain_comp.setGeometry(10, 700, 200, 40)
        self.btn_gain_comp.setFont(self.font)

        self.label_gain_comp = QtWidgets.QLabel('', self.group_settings)
        self.label_gain_comp.setGeometry(220, 700, 200, 40)
        self.label_gain_comp.setFont(self.font)

        self.btn_3d_samp = QtWidgets.QPushButton("Load 3D Sampling", self.group_settings)
        self.btn_3d_samp.setGeometry(10, 750, 200, 40)
        self.btn_3d_samp.setFont(self.font)

        self.label_3d_samp = QtWidgets.QLabel('', self.group_settings)
        self.label_3d_samp.setGeometry(220, 750, 200, 40)
        self.label_3d_samp.setFont(self.font)

        self.checkbox_logseq = QtWidgets.QCheckBox(self.group_settings)
        self.checkbox_logseq.setGeometry(QtCore.QRect(10, 800, 100, 40))
        self.checkbox_logseq.setFont(self.font)
        self.checkbox_logseq.setChecked(False)
        self.checkbox_logseq.setText("Enable Log")

        self.group_button_test_type = QtWidgets.QButtonGroup(self)
        self.radio_button_single = QtWidgets.QRadioButton("Single Test", self.central_widget)
        self.radio_button_sequential_beam = QtWidgets.QRadioButton("Sequential Test (Beam)", self.central_widget)
        self.radio_button_sequential_element = QtWidgets.QRadioButton("Sequential Test (Element)", self.central_widget)
        self.radio_button_single.setGeometry(500, 100, 200, 40)
        self.radio_button_sequential_beam.setGeometry(500, 370, 200, 40)
        self.radio_button_sequential_element.setGeometry(500, 650, 200, 40)
        self.radio_button_single.setFont(self.font)
        self.radio_button_sequential_beam.setFont(self.font)
        self.radio_button_sequential_element.setFont(self.font)
        self.group_button_test_type.addButton(self.radio_button_single)
        self.group_button_test_type.addButton(self.radio_button_sequential_beam)
        self.group_button_test_type.addButton(self.radio_button_sequential_element)        

        self.group_single = QtWidgets.QGroupBox("Single Test Config", self.central_widget)
        self.group_single.setGeometry(720, 100, 450, 250)
        self.group_single.setFont(self.font)
        self.group_single.lower()

        self.group_button_single_direction = QtWidgets.QButtonGroup(self)
        self.radio_button_single_tx = QtWidgets.QRadioButton("TX", self.group_single)
        self.radio_button_single_rx = QtWidgets.QRadioButton("RX", self.group_single)
        self.radio_button_single_tx.setGeometry(10, 50, 60, 40)
        self.radio_button_single_rx.setGeometry(110, 50, 60, 40)
        self.group_button_single_direction.addButton(self.radio_button_single_tx)
        self.group_button_single_direction.addButton(self.radio_button_single_rx)
        self.radio_button_single_tx.setChecked(True)

        # self.checkbox_single_tx = QtWidgets.QCheckBox(self.group_single)
        # self.checkbox_single_rx = QtWidgets.QCheckBox(self.group_single)
        # self.checkbox_single_tx.setGeometry(10, 50, 60, 40)
        # self.checkbox_single_rx.setGeometry(110, 50, 60, 40)
        # self.checkbox_single_tx.setFont(self.font)
        # self.checkbox_single_rx.setFont(self.font)
        # self.checkbox_single_tx.setText("TX")
        # self.checkbox_single_rx.setText("RX")

        # self.group_button_single_cut = QtWidgets.QButtonGroup(self)
        # self.radio_button_single_az = QtWidgets.QRadioButton("AZ", self.group_single)
        # self.radio_button_single_el = QtWidgets.QRadioButton("EL", self.group_single)
        # self.radio_button_single_az.setGeometry(10, 100, 60, 40)
        # self.radio_button_single_el.setGeometry(110, 100, 60, 40)
        # self.group_button_single_cut.addButton(self.radio_button_single_az)
        # self.group_button_single_cut.addButton(self.radio_button_single_el)
        # self.radio_button_single_az.setChecked(True)

        self.checkbox_single_az = QtWidgets.QCheckBox(self.group_single)
        self.checkbox_single_az.setGeometry(QtCore.QRect(10, 100, 100, 40))
        self.checkbox_single_az.setFont(self.font)
        self.checkbox_single_az.setText("AZ")
        self.checkbox_single_az.setChecked(True)
        self.checkbox_single_el = QtWidgets.QCheckBox(self.group_single)
        self.checkbox_single_el.setGeometry(QtCore.QRect(110, 100, 100, 40))
        self.checkbox_single_el.setFont(self.font)
        self.checkbox_single_el.setText("EL")

        self.checkbox_single_3d = QtWidgets.QCheckBox(self.group_single)
        self.checkbox_single_3d.setGeometry(QtCore.QRect(10, 150, 100, 40))
        self.checkbox_single_3d.setFont(self.font)
        self.checkbox_single_3d.setText("3D")
        self.line_single_3d = QtWidgets.QLineEdit('', self.group_single)
        self.line_single_3d.setGeometry(120, 150, 300, 40)
        self.line_single_3d.setFont(self.font)

        self.group_button_single_type = QtWidgets.QButtonGroup(self)
        self.radio_button_single_full = QtWidgets.QRadioButton("FULL", self.group_single)
        self.radio_button_single_half = QtWidgets.QRadioButton("HALF", self.group_single)
        self.radio_button_single_full.setGeometry(10, 200, 60, 40)
        self.radio_button_single_half.setGeometry(110, 200, 60, 40)
        self.group_button_single_type.addButton(self.radio_button_single_full)
        self.group_button_single_type.addButton(self.radio_button_single_half)
        self.radio_button_single_half.setChecked(True)

        self.group_sequential_beam = QtWidgets.QGroupBox("Sequential Test (Beam) Config", self.central_widget)
        self.group_sequential_beam.setGeometry(720, 370, 450, 250)
        self.group_sequential_beam.setFont(self.font)
        self.group_sequential_beam.lower()

        self.checkbox_sequential_beam_txv = QtWidgets.QCheckBox(self.group_sequential_beam)
        self.checkbox_sequential_beam_txv.setGeometry(QtCore.QRect(10, 50, 100, 40))
        self.checkbox_sequential_beam_txv.setFont(self.font)
        self.checkbox_sequential_beam_txv.setText("TX_V")

        self.checkbox_sequential_beam_txh = QtWidgets.QCheckBox(self.group_sequential_beam)
        self.checkbox_sequential_beam_txh.setGeometry(QtCore.QRect(120, 50, 100, 40))
        self.checkbox_sequential_beam_txh.setFont(self.font)
        self.checkbox_sequential_beam_txh.setText("TX_H")

        self.checkbox_sequential_beam_rxv = QtWidgets.QCheckBox(self.group_sequential_beam)
        self.checkbox_sequential_beam_rxv.setGeometry(QtCore.QRect(230, 50, 100, 40))
        self.checkbox_sequential_beam_rxv.setFont(self.font)
        self.checkbox_sequential_beam_rxv.setText("RX_V")

        self.checkbox_sequential_beam_rxh = QtWidgets.QCheckBox(self.group_sequential_beam)
        self.checkbox_sequential_beam_rxh.setGeometry(QtCore.QRect(340, 50, 100, 40))
        self.checkbox_sequential_beam_rxh.setFont(self.font)
        self.checkbox_sequential_beam_rxh.setText("RX_H")

        self.checkbox_sequential_beam_az = QtWidgets.QCheckBox(self.group_sequential_beam)
        self.checkbox_sequential_beam_az.setGeometry(QtCore.QRect(10, 100, 100, 40))
        self.checkbox_sequential_beam_az.setFont(self.font)
        self.checkbox_sequential_beam_az.setText("AZ")

        self.line_sequential_beam_az = QtWidgets.QLineEdit('', self.group_sequential_beam)
        self.line_sequential_beam_az.setGeometry(120, 100, 300, 40)
        self.line_sequential_beam_az.setFont(self.font)

        self.checkbox_sequential_beam_el = QtWidgets.QCheckBox(self.group_sequential_beam)
        self.checkbox_sequential_beam_el.setGeometry(QtCore.QRect(10, 150, 100, 40))
        self.checkbox_sequential_beam_el.setFont(self.font)
        self.checkbox_sequential_beam_el.setText("EL")

        self.line_sequential_beam_el = QtWidgets.QLineEdit('', self.group_sequential_beam)
        self.line_sequential_beam_el.setGeometry(120, 150, 300, 40)
        self.line_sequential_beam_el.setFont(self.font)

        self.group_button_seqb_type = QtWidgets.QButtonGroup(self)
        self.radio_button_seqb_full = QtWidgets.QRadioButton("FULL", self.group_sequential_beam)
        self.radio_button_seqb_half = QtWidgets.QRadioButton("HALF", self.group_sequential_beam)
        self.radio_button_seqb_full.setGeometry(10, 200, 60, 40)
        self.radio_button_seqb_half.setGeometry(110, 200, 60, 40)
        self.group_button_seqb_type.addButton(self.radio_button_seqb_full)
        self.group_button_seqb_type.addButton(self.radio_button_seqb_half)
        self.radio_button_seqb_full.setChecked(True)        

        self.group_sequential_element = QtWidgets.QGroupBox("Sequential Test (Element) Config", self.central_widget)
        self.group_sequential_element.setGeometry(720, 650, 450, 300)
        self.group_sequential_element.setFont(self.font)
        self.group_sequential_element.lower()

        self.checkbox_sequential_element_txv = QtWidgets.QCheckBox(self.group_sequential_element)
        self.checkbox_sequential_element_txv.setGeometry(QtCore.QRect(10, 50, 100, 40))
        self.checkbox_sequential_element_txv.setFont(self.font)
        self.checkbox_sequential_element_txv.setText("TX_V")

        self.checkbox_sequential_element_txh = QtWidgets.QCheckBox(self.group_sequential_element)
        self.checkbox_sequential_element_txh.setGeometry(QtCore.QRect(120, 50, 100, 40))
        self.checkbox_sequential_element_txh.setFont(self.font)
        self.checkbox_sequential_element_txh.setText("TX_H")

        self.checkbox_sequential_element_rxv = QtWidgets.QCheckBox(self.group_sequential_element)
        self.checkbox_sequential_element_rxv.setGeometry(QtCore.QRect(230, 50, 100, 40))
        self.checkbox_sequential_element_rxv.setFont(self.font)
        self.checkbox_sequential_element_rxv.setText("RX_V")

        self.checkbox_sequential_element_rxh = QtWidgets.QCheckBox(self.group_sequential_element)
        self.checkbox_sequential_element_rxh.setGeometry(QtCore.QRect(340, 50, 100, 40))
        self.checkbox_sequential_element_rxh.setFont(self.font)
        self.checkbox_sequential_element_rxh.setText("RX_H")

        self.checkbox_sequential_element_az = QtWidgets.QCheckBox(self.group_sequential_element)
        self.checkbox_sequential_element_az.setGeometry(QtCore.QRect(10, 100, 100, 40))
        self.checkbox_sequential_element_az.setFont(self.font)
        self.checkbox_sequential_element_az.setText("AZ")

        self.line_sequential_element_az = QtWidgets.QLineEdit('', self.group_sequential_element)
        self.line_sequential_element_az.setGeometry(120, 100, 300, 40)
        self.line_sequential_element_az.setFont(self.font)

        self.checkbox_sequential_element_el = QtWidgets.QCheckBox(self.group_sequential_element)
        self.checkbox_sequential_element_el.setGeometry(QtCore.QRect(10, 150, 100, 40))
        self.checkbox_sequential_element_el.setFont(self.font)
        self.checkbox_sequential_element_el.setText("EL")

        self.line_sequential_element_el = QtWidgets.QLineEdit('', self.group_sequential_element)
        self.line_sequential_element_el.setGeometry(120, 150, 300, 40)
        self.line_sequential_element_el.setFont(self.font)

        self.checkbox_sequential_element_3d = QtWidgets.QCheckBox(self.group_sequential_element)
        self.checkbox_sequential_element_3d.setGeometry(QtCore.QRect(10, 200, 100, 40))
        self.checkbox_sequential_element_3d.setFont(self.font)
        self.checkbox_sequential_element_3d.setText("3D")

        self.line_sequential_element_3d = QtWidgets.QLineEdit('', self.group_sequential_element)
        self.line_sequential_element_3d.setGeometry(120, 200, 300, 40)
        self.line_sequential_element_3d.setFont(self.font)

        self.group_button_seqe_type = QtWidgets.QButtonGroup(self)
        self.radio_button_seqe_full = QtWidgets.QRadioButton("FULL", self.group_sequential_element)
        self.radio_button_seqe_half = QtWidgets.QRadioButton("HALF", self.group_sequential_element)
        self.radio_button_seqe_full.setGeometry(10, 250, 60, 40)
        self.radio_button_seqe_half.setGeometry(110, 250, 60, 40)
        self.group_button_seqe_type.addButton(self.radio_button_seqb_full)
        self.group_button_seqe_type.addButton(self.radio_button_seqb_half)
        self.radio_button_seqe_full.setChecked(True)        




        group_info = QtWidgets.QGroupBox("Running Log", self.central_widget)
        group_info.setGeometry(1250,100,300,850)
        group_info.setFont(self.font)
        group_info.lower()
        layout_info = QtWidgets.QVBoxLayout(group_info)
        self.text_info = QtWidgets.QTextEdit(self.central_widget)
        self.text_info.setFont(self.font)
        self.text_info.setReadOnly(True)
        layout_info.addWidget(self.text_info)
        self.setLayout(layout_info)







        self.label_status = QtWidgets.QLabel("", self)
        self.label_status.setGeometry(800, 10, 300, 80)
        self.label_status.setFont(self.status_font)
        self.label_status.setAlignment(Qt.AlignCenter)
        
        self.btn_run = QtWidgets.QPushButton("Start", self.central_widget)
        self.btn_run.setGeometry(1150, 40, 100, 40)
        self.btn_run.setFont(self.font)
        self.btn_run.setEnabled(False)
        
        self.btn_abort = QtWidgets.QPushButton("Abort", self.central_widget)
        self.btn_abort.setGeometry(1300, 40, 100, 40)
        self.btn_abort.setFont(self.font)
        self.btn_abort.setEnabled(False)

        self.label_timer = QtWidgets.QLabel("0:0", self)
        self.label_timer.setGeometry(1450, 40, 50, 40)
        self.label_timer.setFont(self.font)

        

        

        

        

        

        


        

        self.btn_run.setStyleSheet(style_button_disable)
        self.btn_abort.setStyleSheet(style_button_disable)
        self.btn_aim_connect.setStyleSheet(style_button_enable)
        self.btn_zna_connect.setStyleSheet(style_button_enable)
        self.btn_udc_connect.setStyleSheet(style_button_enable)
        self.btn_gain_comp.setStyleSheet(style_button_enable)
        self.btn_3d_samp.setStyleSheet(style_button_enable)

        self.btn_run.clicked.connect(self.action_btn_run)
        self.btn_abort.clicked.connect(self.action_btn_abort)
        self.btn_aim_connect.clicked.connect(self.action_btn_aim_connect)
        self.btn_zna_connect.clicked.connect(self.action_btn_zna_connect)
        self.btn_udc_connect.clicked.connect(self.action_btn_udc_connect)
        self.radio_button_single.clicked.connect(self.test_type_select)
        self.radio_button_sequential_beam.clicked.connect(self.test_type_select)
        self.radio_button_sequential_element.clicked.connect(self.test_type_select)
        self.radio_button_single.setChecked(True)
        self.test_type_select()

    def set_params(self):
        self._params = {}
        self._params["freq_start"] = (float)(self.line_freq_start.text())
        self._params["freq_end"] = (float)(self.line_freq_end.text())
        self._params["freq_step"] = (float)(self.line_freq_step.text())
        
        # to do: to handle cases are not divisible, and VNA logic
        self._params["freq_list"] = np.arange(self._params["freq_start"], self._params["freq_end"] + 0.001, self._params["freq_step"])

        self._params["freq_lo"] = (float)(self.line_freq_lo.text())
        self._params["az_start"] = self.line_az_start.text()
        self._params["az_end"] = self.line_az_end.text()
        self._params["el_start"] = self.line_el_start.text()
        self._params["el_end"] = self.line_el_end.text()
        self._params["sn"] = self.line_sn.text()
        self._params["product"] = self.combobox_product.currentText()

        self._params["direction"] = []
        self._params["dp"] = []
        self._params["cut"] = []

        if self._params["testing_type"] == "single":
            if self.radio_button_single_tx.isChecked() is True:
                self._params["direction"].append("tx")
            elif self.radio_button_single_rx.isChecked() is True:
                self._params["direction"].append("rx")
            if self.checkbox_single_az.isChecked() is True:
                self._params["cut"].append("az")
            if self.checkbox_single_el.isChecked() is True:
                self._params["cut"].append("el")
            if self.checkbox_single_3d.isChecked() is True:
                self._params["cut"].append("3d")
            self._params["list_3d"] = self.line_single_3d.text()
            if self.radio_button_single_full.isChecked() is True:
                self._params["type"] = "full"
            elif self.radio_button_single_half.isChecked() is True:
                self._params["type"] = "half"
        elif self._params["testing_type"] == "sequential_beam":
            if self.checkbox_sequential_beam_txv.isChecked() is True:
                self._params["dp"].append("txv")
            if self.checkbox_sequential_beam_txh.isChecked() is True:
                self._params["dp"].append("txh")
            if self.checkbox_sequential_beam_rxv.isChecked() is True:
                self._params["dp"].append("rxv")
            if self.checkbox_sequential_beam_rxh.isChecked() is True:
                self._params["dp"].append("rxh")
            if self.checkbox_sequential_beam_az.isChecked() is True:
                self._params["cut"].append("az")
            if self.checkbox_sequential_beam_el.isChecked() is True:
                self._params["cut"].append("el")
            self._params["list_az"] = self.line_sequential_beam_az.text()
            self._params["list_el"] = self.line_sequential_beam_el.text()
            if self.radio_button_seqb_full.isChecked() is True:
                self._params["type"] = "full"
            elif self.radio_button_seqb_half.isChecked() is True:
                self._params["type"] = "half"
        elif self._params["testing_type"] == "sequential_element":
            if self.checkbox_sequential_element_txv.isChecked() is True:
                self._params["dp"].append("txv")
            if self.checkbox_sequential_element_txh.isChecked() is True:
                self._params["dp"].append("txh")
            if self.checkbox_sequential_element_rxv.isChecked() is True:
                self._params["dp"].append("rxv")
            if self.checkbox_sequential_element_rxh.isChecked() is True:
                self._params["dp"].append("rxh")
            if self.checkbox_sequential_element_az.isChecked() is True:
                self._params["cut"].append("az")
            if self.checkbox_sequential_element_el.isChecked() is True:
                self._params["cut"].append("el")
            if self.checkbox_sequential_element_3d.isChecked() is True:
                self._params["cut"].append("3d")
            self._params["list_az"] = self.line_sequential_element_az.text()
            self._params["list_el"] = self.line_sequential_element_el.text()
            self._params["list_3d"] = self.line_sequential_element_3d.text()
            if self.radio_button_seqe_full.isChecked() is True:
                self._params["type"] = "full"
            elif self.radio_button_seqe_half.isChecked() is True:
                self._params["type"] = "half"

    def test_type_select(self):
        if self.radio_button_single.isChecked() is True:
            self.group_single.setEnabled(True)
            self.group_sequential_beam.setEnabled(False)
            self.group_sequential_element.setEnabled(False)
            self._params["testing_type"] = "single"
        elif self.radio_button_sequential_beam.isChecked() is True:
            self.group_single.setEnabled(False)
            self.group_sequential_beam.setEnabled(True)
            self.group_sequential_element.setEnabled(False)
            self._params["testing_type"] = "sequential_beam"
        elif self.radio_button_sequential_element.isChecked() is True:
            self.group_single.setEnabled(False)
            self.group_sequential_beam.setEnabled(False)
            self.group_sequential_element.setEnabled(True)
            self._params["testing_type"] = "sequential_element"

    def checkbox_logseq(self):
        self._logger.enable_seq = self.CHECKBOX_LOGSEQ.isChecked()

    def timer_start(self):
        self.timer.start(1000)

    def timer_update(self):
        current_time = self.label_timer.text()
        current_minute, current_second = map(int, current_time.split(":"))
        # print("current_time={}, current_minute={}, current_second={}".format(current_time, current_minute, current_second))
        if current_second < 59:
            current_second = current_second + 1
        else:
            current_second = 0
            current_minute = current_minute + 1
        self.label_timer.setText("{}:{}".format(current_minute, current_second))

    def timer_stop(self):
        self.timer.stop()

    def action_btn_run(self):
        self.label_timer.setText("0:0")
        self._sync.catr_rp_abort = False
        self.set_params()
        self.text_info.clear()
        self.ui_behavior("run")
        self.timer_start()
        self._thread_rp_worker.start()

    def action_btn_abort(self):
        self.ui_behavior("abort")
        self._sync.catr_abort = True
        if self._thread_rp_worker.isRunning():
            dialog = message_dialog("Abort", "Aborting...", "blue", self)
            self._thread_rp_worker.stop()
            self.processevent_until_thread_finish()
            dialog.close()
        self.ui_behavior("abort_done")

    def action_btn_aim_connect(self):
        com = self.line_aim_com.text()
        self._params.product = self.combobox_product.currentText()
        product = self._params.product.lower()
        dialog = message_dialog("COM port", "Connecting...", "#056FE2", self)
        self.update_widget(self.btn_aim_connect, enable=False, text="Connecting...")
        self.update_widget(self.line_aim_com, enable=False)
        exception_occurred = False
        exception_info = ""

        self.aim_connected = self._rp.aim_connect(com, product)

        if self.aim_connected is False:
            popup_message_box("Error", "comport connecting error {}".format(exception_info))
            self.update_widget(self.btn_aim_connect, enable=True, text="Connect", style=style_button_enable)
            self.update_widget(self.line_aim_com, enable=True)
        else:
            self.update_widget(self.btn_aim_connect, enable=False, text="Connected", style=style_button_disable)
            self.update_widget(self.line_aim_com, enable=False)
            self.device_check()
        dialog.close()

    def action_btn_zna_connect(self):
        zna_ip = self.line_zna_ip.text()
        dialog = message_dialog("ZNA", "Connecting...", "#056FE2", self)
        self.update_widget(self.btn_zna_connect, enable=False, text="Connecting...")
        self.update_widget(self.line_zna_ip, enable=False)
        exception_occurred = False
        exception_info = ""
        try: 
            self.zna_connected = self._rp.zna_connect(zna_ip)
        except Exception as e:
            exception_occurred = True
            exception_info = e
        if self.zna_connected is False or exception_occurred is True:
            popup_message_box("Error", "ZNA connecting error {}".format(exception_info))
            self.update_widget(self.btn_zna_connect, enable=True, text="Connect", style=style_button_enable)
            self.update_widget(self.line_zna_ip, enable=True)
        else:
            self.update_widget(self.btn_zna_connect, enable=False, text="Connected", style=style_button_disable)
            self.update_widget(self.line_zna_ip, enable=False)
            self.device_check()
        dialog.close()

    def action_btn_udc_connect(self):
        com = self.line_udc_com.text()
        dialog = message_dialog("COM port", "Connecting...", "#056FE2", self)
        self.update_widget(self.btn_udc_connect, enable=False, text="Connecting...")
        self.update_widget(self.line_udc_com, enable=False)
        exception_occurred = False
        exception_info = ""

        self.udc_connected = self._rp.udc_connect(com)
 

        if self.udc_connected is False:
            popup_message_box("Error", "comport connecting error {}".format(exception_info))
            self.update_widget(self.btn_udc_connect, enable=True, text="Connect", style=style_button_enable)
            self.update_widget(self.line_udc_com, enable=True)
        else:
            self.update_widget(self.btn_udc_connect, enable=False, text="Connected", style=style_button_disable)
            self.update_widget(self.line_udc_com, enable=False)
            self.device_check()
        dialog.close()

    def ui_behavior(self, scenario):
        if scenario == "run":
            self.update_widget(self.radio_button_single, enable=False)
            self.update_widget(self.radio_button_sequential_beam, enable=False)
            self.update_widget(self.radio_button_sequential_element, enable=False)
            self.update_widget(self.group_settings, enable=False)
            self.update_widget(self.group_single, enable=False)
            self.update_widget(self.group_sequential_beam, enable=False)
            self.update_widget(self.group_sequential_element, enable=False)
            self.update_widget(self.btn_run, enable=False, style=style_button_disable)
            self.update_widget(self.btn_abort, enable=True, style=style_button_enable)
            self.update_widget(self.label_status, style=style_status_blue, text="Running")
        elif scenario == "run_done":
            self.update_widget(self.radio_button_single, enable=True)
            self.update_widget(self.radio_button_sequential_beam, enable=True)
            self.update_widget(self.radio_button_sequential_element, enable=True)
            self.update_widget(self.group_settings, enable=True)
            self.test_type_select()
            self.update_widget(self.btn_run, enable=True, style=style_button_enable)
            self.update_widget(self.btn_abort, enable=False, style=style_button_disable)
            self.update_widget(self.label_status, style=style_status_blue, text="Finished")
            self.timer_stop()
        elif scenario == "ready":
            self.update_widget(self.radio_button_single, enable=True)
            self.update_widget(self.radio_button_sequential_beam, enable=True)
            self.update_widget(self.radio_button_sequential_element, enable=True)
            self.update_widget(self.btn_run, enable=True, style=style_button_enable)
            self.update_widget(self.btn_abort, enable=False, style=style_button_disable)
            self.update_widget(self.label_status, style=style_status_lightblue, text="Ready")
        elif scenario == "init":
            self.update_widget(self.radio_button_single, enable=True)
            self.update_widget(self.radio_button_sequential_beam, enable=True)
            self.update_widget(self.radio_button_sequential_element, enable=True)
            self.update_widget(self.btn_run, enable=False, style=style_button_disable)
            self.update_widget(self.btn_abort, enable=False, style=style_button_disable)
            self.update_widget(self.label_status, style=style_status_lightgrey, text="Offline")
        elif scenario == "abort":
            self.update_widget(self.radio_button_single, enable=False)
            self.update_widget(self.radio_button_sequential_beam, enable=False)
            self.update_widget(self.radio_button_sequential_element, enable=False)
            self.update_widget(self.btn_abort, enable=False, style=style_button_disable)
            self.update_widget(self.label_status, style=style_status_orange, text="Aborting")
            self.timer_stop()
        elif scenario == "abort_done":
            self.update_widget(self.radio_button_single, enable=True)
            self.update_widget(self.radio_button_sequential_beam, enable=True)
            self.update_widget(self.radio_button_sequential_element, enable=True)
            self.update_widget(self.group_settings, enable=True)
            self.test_type_select()
            self.update_widget(self.btn_run, enable=True, style=style_button_enable)
            self.update_widget(self.btn_abort, enable=False, style=style_button_disable)
            self.update_widget(self.label_status, style=style_status_orange, text="Abort")

    def device_check(self):
        if self.aim_connected is True and self.zna_connected is True and self.udc_connected is True:
            self.ui_behavior("ready")
        else:
            self.ui_behavior("init")
    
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







