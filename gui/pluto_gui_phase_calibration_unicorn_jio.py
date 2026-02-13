import os
import sys
import time
import datetime
from PyQt5 import QtWidgets, QtGui, QtCore
from PyQt5.QtCore import QTimer, QThread, pyqtSignal, Qt
from PyQt5.QtGui import QIntValidator, QDoubleValidator
from PyQt5.QtWidgets import QApplication, QMainWindow, QTabWidget, QWidget, QFrame, QGridLayout, QLabel
from gui.pluto_gui_phase_calibration_unicorn import pluto_gui_phase_calibration_unicorn, pluto_pc_worker, element
from logic.aim_phase_calibration_core_unicorn_jio import aim_phase_calibration_core_unicorn_jio
from logic.ats_sync import ats_sync
from tool.pather import pather
from tool.logger import logger

element_layout_mapping = [[8, 4], [8, 3], [8, 2], [8, 1], [4, 5], [4, 6], [4, 7], [4, 8], 
                               [8, 8], [8, 7], [8, 6], [8, 5], [4, 1], [4, 2], [4, 3], [4, 4], 
                               [7, 4], [7, 3], [7, 2], [7, 1], [3, 5], [3, 6], [3, 7], [3, 8],
                               [7, 8], [7, 7], [7, 6], [7, 5], [3, 1], [3, 2], [3, 3], [3, 4],
                               [6, 4], [6, 3], [6, 2], [6, 1], [2, 5], [2, 6], [2, 7], [2, 8], 
                               [6, 8], [6, 7], [6, 6], [6, 5], [2, 1], [2, 2], [2, 3], [2, 4], 
                               [5, 4], [5, 3], [5, 2], [5, 1], [1, 5], [1, 6], [1, 7], [1, 8], 
                               [5, 8], [5, 7], [5, 6], [5, 5], [1, 1], [1, 2], [1, 3], [1, 4], 
                    ]
unit_num = 8
element_num = 8
row_num = 8
col_num = 8
aim_num = 1

list_direction = ["tx", "rx"]
list_pol = ["v", "h"]

operation_mode = ["full"]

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
style_element_pending = "border : 2px solid green; border-radius : 15px; background-color : lightgrey; color: black"
style_element_pass = "border : 2px solid green; border-radius : 15px; background-color : lightgreen; color: black"
style_element_fail = "border : 2px solid green; border-radius : 15px; background-color : red; color: black"


class pluto_gui_phase_calibration_unicorn_jio(pluto_gui_phase_calibration_unicorn):
    def __init__(self, core = "unicorn"):
        super().__init__(core)
        if core == "unicorn":
            self._aim_pc_core = aim_phase_calibration_core_unicorn_jio()
        else:
            raise Exception("AiM Type Exception")
        
        #worker
        self._thread_pc_worker = pluto_pc_worker(self._aim_pc_core)
        self._thread_pc_worker.update_signal_info.connect(self.append_info)
        self._thread_pc_worker.update_signal_calibration_data.connect(self.update_calibration_data)
        self._thread_pc_worker.update_signal_calibration_indicator.connect(self.update_calibration_indicator)
        self._thread_pc_worker.update_signal_finish.connect(self.ui_behavior)


    def setup_ui(self):
        self.central_widget = QWidget(self)
        self.setCentralWidget(self.central_widget)
        self.setWindowTitle("Phase Calibration")

        self.width = 1400
        self.height = 960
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

        self.frame_matrix = []
        self.label_frame = []
        for index_dir, direction in enumerate(list_direction):
            for index_pol, pol in enumerate(list_pol):
                index = index_dir*len(list_pol)+index_pol
                self.frame_matrix.append(QtWidgets.QFrame(self.central_widget))
                self.frame_matrix[index].setFrameShape(QFrame.Box)
                self.frame_matrix[index].setStyleSheet("border: 2px solid transparent")
                self.label_frame.append(QtWidgets.QLabel(f'{direction}-{pol}',self.central_widget))
                self.label_frame[index].setFont(self.font)
                
        self.frame_matrix[0].setGeometry(570, 150, 400, 400)
        self.frame_matrix[1].setGeometry(570, 560, 400, 400)
        self.frame_matrix[2].setGeometry(980, 150, 400, 400)
        self.frame_matrix[3].setGeometry(980, 560, 400, 400)
        
        self.label_frame[0].setGeometry(570, 130, 100, 40)
        self.label_frame[1].setGeometry(570, 540, 100, 40)
        self.label_frame[2].setGeometry(980, 130, 100, 40)
        self.label_frame[3].setGeometry(980, 540, 100, 40)

        icon_path = pather.gen_base_path("aethertek_icon.png")
        self.setWindowIcon(QtGui.QIcon(icon_path))
        logo_path = pather.gen_base_path("Aethertek.png")
        self.LABEL_LOGO = QtWidgets.QLabel(self.central_widget)
        self.LABEL_LOGO.setGeometry(QtCore.QRect(40, 10, 150, 50))
        self.LABEL_LOGO.setScaledContents(True)
        self.LABEL_LOGO.setPixmap(QtGui.QPixmap(logo_path))

        group_settings = QtWidgets.QGroupBox("Settings", self.central_widget)
        group_settings.setGeometry(35,70,530,125)
        group_settings.setFont(self.font)
        group_settings.setStyleSheet("border: 1px solid grey; background-color : transparent; border-radius: 15px;")
        group_settings.lower()

        self.LABEL_EEPROM_SN = QtWidgets.QLabel('SN:', self.central_widget)
        self.LABEL_EEPROM_SN.setGeometry(40, 100, 20, 40)
        self.LABEL_EEPROM_SN.setFont(self.font)
        self.LABEL_EEPROM_SN.setObjectName('LABEL_EEPROM_SN')
        self.LINE_EEPROM_SN = QtWidgets.QLineEdit('', self.central_widget)
        self.LINE_EEPROM_SN.setGeometry(70, 100, 180, 40)
        self.LINE_EEPROM_SN.setObjectName("LINE_EEPROM_SN")
        self.LINE_EEPROM_SN.setText("000")
        self.LINE_EEPROM_SN.setFont(self.font)

        self.LABEL_MODE = QtWidgets.QLabel('Mode:', self.central_widget)
        self.LABEL_MODE.setGeometry(260, 100, 50, 40)
        self.LABEL_MODE.setFont(self.font)
        self.LABEL_MODE.setObjectName('LABEL_MODE')
        self.COMBOBOX_MODE = QtWidgets.QComboBox(self.central_widget)
        for mode in operation_mode:
            self.COMBOBOX_MODE.addItem(mode)
        self.COMBOBOX_MODE.setGeometry(315, 102, 130, 40)
        self.COMBOBOX_MODE.setFont(self.font)
        self.COMBOBOX_MODE.setObjectName('COMBOBOX_MODE')

        self.CHECKBOX_LOGSEQ = QtWidgets.QCheckBox(self)
        self.CHECKBOX_LOGSEQ.setGeometry(QtCore.QRect(450, 100, 100, 40))
        self.CHECKBOX_LOGSEQ.setFont(self.font)
        self.CHECKBOX_LOGSEQ.setObjectName("CHECKBOX_LOGSEQ")
        self.CHECKBOX_LOGSEQ.setChecked(False)
        self.CHECKBOX_LOGSEQ.setText("Enable Log")

        label_if_start = QtWidgets.QLabel('IF Start:', self.central_widget)
        label_if_start.setGeometry(40, 150, 50, 40)
        label_if_start.setFont(self.font)
        self.line_if_start = QtWidgets.QLineEdit('', self.central_widget)
        self.line_if_start.setGeometry(100, 150, 50, 40)
        self.line_if_start.setValidator(QDoubleValidator())
        self.line_if_start.setText("6.105")
        self.line_if_start.setFont(self.font)
        self.line_if_start.setStyleSheet('border: 1px solid; border-radius: 20px; border-color: #056FE2')

        label_if_end = QtWidgets.QLabel('IF End:', self.central_widget)
        label_if_end.setGeometry(160, 150, 50, 40)
        label_if_end.setFont(self.font)
        self.line_if_end = QtWidgets.QLineEdit('', self.central_widget)
        self.line_if_end.setGeometry(220, 150, 50, 40)
        self.line_if_end.setValidator(QDoubleValidator())
        self.line_if_end.setText("6.745")
        self.line_if_end.setFont(self.font)
        self.line_if_end.setStyleSheet('border: 1px solid; border-radius: 20px; border-color: #056FE2')

        label_if_step = QtWidgets.QLabel('IF Step:', self.central_widget)
        label_if_step.setGeometry(290, 150, 50, 40)
        label_if_step.setFont(self.font)
        self.line_if_step = QtWidgets.QLineEdit('', self.central_widget)
        self.line_if_step.setGeometry(350, 150, 50, 40)
        self.line_if_step.setValidator(QDoubleValidator())
        self.line_if_step.setText("0.32")
        self.line_if_step.setFont(self.font)
        self.line_if_step.setStyleSheet('border: 1px solid; border-radius: 20px; border-color: #056FE2')

        label_lo = QtWidgets.QLabel('LO:', self.central_widget)
        label_lo.setGeometry(410, 150, 30, 40)
        label_lo.setFont(self.font)
        self.line_lo = QtWidgets.QLineEdit('', self.central_widget)
        self.line_lo.setGeometry(450, 150, 50, 40)
        self.line_lo.setValidator(QDoubleValidator())
        self.line_lo.setText("20.5")
        self.line_lo.setFont(self.font)
        self.line_lo.setStyleSheet('border: 1px solid; border-radius: 20px; border-color: #056FE2')


        self.LABEL_TIMER = QLabel("0:0", self)
        self.LABEL_TIMER.setGeometry(1140, 80, 100, 40)
        self.LABEL_TIMER.setFont(self.font)
        
        self.BTN_RUN = QtWidgets.QPushButton("Start", self.central_widget)
        self.BTN_RUN.setGeometry(900, 80, 90, 40)
        self.BTN_RUN.setFont(self.font)
        self.BTN_RUN.setEnabled(False)

        self.BTN_ABORT = QtWidgets.QPushButton("Abort", self.central_widget)
        self.BTN_ABORT.setGeometry(1000, 80, 90, 40)
        self.BTN_ABORT.setFont(self.font)
        self.BTN_ABORT.setEnabled(False)

        self.LABEL_STATUS = QLabel("", self)
        self.LABEL_STATUS.setGeometry(590, 50, 280, 80)
        self.LABEL_STATUS.setFont(self.status_font)
        self.LABEL_STATUS.setAlignment(Qt.AlignCenter)

        self.TEXT_INFO = QtWidgets.QTextEdit(self.central_widget)
        self.TEXT_INFO.setGeometry(40, 200, 510, 360)
        self.TEXT_INFO.setFont(self.font)
        self.TEXT_INFO.setObjectName("TEXT_INFO")
        self.TEXT_INFO.setReadOnly(True)

        self.LABEL_EEPROM_SN.setStyleSheet("background-color : transparent; color : #6D6E71")
        self.LABEL_MODE.setStyleSheet("background-color : transparent; color : #6D6E71")
        self.LINE_EEPROM_SN.setStyleSheet('border: 1px solid; border-radius: 20px; border-color: #056FE2')
        self.BTN_RUN.setStyleSheet("border: 1px solid; border-color: #056FE2; border-radius: 20px; background-color: #D7F0FF; color: #056FE2")
        self.BTN_ABORT.setStyleSheet("border: 1px solid; border-color: #056FE2; border-radius: 20px; background-color: #D7F0FF; color: #056FE2")
        self.TEXT_INFO.setStyleSheet("background-color: white; border-radius: 15px")
        
        self.LABEL_AIM_COM = QtWidgets.QLabel('AiM:', self.central_widget)
        self.LABEL_AIM_COM.setGeometry(40, 600, 100, 40)
        self.LABEL_AIM_COM.setFont(self.font)
        self.LABEL_AIM_COM.setObjectName('LABEL_AIM_COM')
        self.LINE_AIM_COM = QtWidgets.QLineEdit('', self.central_widget)
        self.LINE_AIM_COM.setGeometry(140, 600, 100, 40)
        self.LINE_AIM_COM.setObjectName("LINE_AIM_COM")
        self.LINE_AIM_COM.setValidator(QIntValidator())
        self.BTN_AIM_CONNECT = QtWidgets.QPushButton('Connect', self.central_widget)
        self.BTN_AIM_CONNECT.setGeometry(250, 600, 90, 40)
        self.BTN_AIM_CONNECT.setFont(self.font)
        self.BTN_AIM_CONNECT.setObjectName("BTN_AIM_CONNECT")

        self.LABEL_SWITCH_1_COM = QtWidgets.QLabel('Switch 1:', self.central_widget)
        self.LABEL_SWITCH_1_COM.setGeometry(40, 650, 100, 40) 
        self.LABEL_SWITCH_1_COM.setFont(self.font)     
        self.LABEL_SWITCH_1_COM.setObjectName('LABEL_SWITCH_1_COM')
        self.LINE_SWITCH_1_COM = QtWidgets.QLineEdit('', self.central_widget)
        self.LINE_SWITCH_1_COM.setGeometry(140, 650, 100, 40)
        self.LINE_SWITCH_1_COM.setObjectName('LINE_SWITCH_1_COM')
        self.LINE_SWITCH_1_COM.setValidator(QIntValidator())
        self.BTN_SWITCH_1_CONNECT = QtWidgets.QPushButton('Connect', self.central_widget)
        self.BTN_SWITCH_1_CONNECT.setGeometry(250, 650, 90, 40)
        self.BTN_SWITCH_1_CONNECT.setFont(self.font)
        self.BTN_SWITCH_1_CONNECT.setObjectName('BTN_SWITCH_1_COM')

        self.LABEL_SWITCH_2_COM = QtWidgets.QLabel('Switch 2:', self.central_widget)
        self.LABEL_SWITCH_2_COM.setGeometry(40, 700, 100, 40) 
        self.LABEL_SWITCH_2_COM.setFont(self.font)     
        self.LABEL_SWITCH_2_COM.setObjectName('LABEL_SWITCH_2_COM')
        self.LINE_SWITCH_2_COM = QtWidgets.QLineEdit('', self.central_widget)
        self.LINE_SWITCH_2_COM.setGeometry(140, 700, 100, 40)
        self.LINE_SWITCH_2_COM.setObjectName('LINE_SWITCH_2_COM')
        self.LINE_SWITCH_2_COM.setValidator(QIntValidator())
        self.BTN_SWITCH_2_CONNECT = QtWidgets.QPushButton('Connect', self.central_widget)
        self.BTN_SWITCH_2_CONNECT.setGeometry(250, 700, 90, 40)
        self.BTN_SWITCH_2_CONNECT.setFont(self.font)
        self.BTN_SWITCH_2_CONNECT.setObjectName('BTN_SWITCH_2_COM')

        self.LABEL_UDC_COM = QtWidgets.QLabel('UDC:', self.central_widget)
        self.LABEL_UDC_COM.setGeometry(40, 750, 100, 40) 
        self.LABEL_UDC_COM.setFont(self.font)     
        self.LABEL_UDC_COM.setObjectName('LABEL_UDC_COM')
        self.LINE_UDC_COM = QtWidgets.QLineEdit('', self.central_widget)
        self.LINE_UDC_COM.setGeometry(140, 750, 100, 40)
        self.LINE_UDC_COM.setObjectName('LINE_UDC_COM')
        self.LINE_UDC_COM.setValidator(QIntValidator())
        self.BTN_UDC_CONNECT = QtWidgets.QPushButton('Connect', self.central_widget)
        self.BTN_UDC_CONNECT.setGeometry(250, 750, 90, 40)
        self.BTN_UDC_CONNECT.setFont(self.font)
        self.BTN_UDC_CONNECT.setObjectName('BTN_UDC_COM')


        self.LABEL_EEPROM_COMPANY = QtWidgets.QLabel('Company:', self.central_widget)
        self.LABEL_EEPROM_COMPANY.setGeometry(365, 650, 80, 40)
        self.LABEL_EEPROM_COMPANY.setFont(self.font)
        self.LABEL_EEPROM_COMPANY.setObjectName('LABEL_EEPROM_COMPANY')
        self.LINE_EEPROM_COMPANY = QtWidgets.QLineEdit('', self.central_widget)
        self.LINE_EEPROM_COMPANY.setGeometry(450, 650, 100, 40)
        self.LINE_EEPROM_COMPANY.setObjectName("LINE_EEPROM_COMPANY")
        self.LINE_EEPROM_COMPANY.setText("Aethertek")

        self.LABEL_EEPROM_HW_VER = QtWidgets.QLabel('HW Version:', self.central_widget)
        self.LABEL_EEPROM_HW_VER.setGeometry(365, 700, 80, 40)
        self.LABEL_EEPROM_HW_VER.setFont(self.font)
        self.LABEL_EEPROM_HW_VER.setObjectName('LABEL_EEPROM_HW_VER')
        self.LINE_EEPROM_HW_VER = QtWidgets.QLineEdit('', self.central_widget)
        self.LINE_EEPROM_HW_VER.setGeometry(450, 700, 100, 40)
        self.LINE_EEPROM_HW_VER.setObjectName("LINE_EEPROM_HW_VER")
        self.LINE_EEPROM_HW_VER.setText("V2.0")

        self.GROUPBOX_DEVICE = QtWidgets.QGroupBox("Device", self.central_widget)
        self.GROUPBOX_DEVICE.setGeometry(35,575,320,220)
        self.GROUPBOX_DEVICE.setFont(self.font)
        self.GROUPBOX_DEVICE.setStyleSheet("border: 1px solid grey; background-color : transparent; border-radius: 15px;")
        self.GROUPBOX_DEVICE.lower()

        self.LABEL_EEPROM_COMPANY.setStyleSheet("background-color : transparent; color : #6D6E71")
        self.LINE_EEPROM_COMPANY.setFont(self.font)
        self.LINE_EEPROM_COMPANY.setStyleSheet('border: 1px solid; border-radius: 20px; border-color: #056FE2')
        
        self.LABEL_EEPROM_HW_VER.setStyleSheet("background-color : transparent; color : #6D6E71")
        self.LINE_EEPROM_HW_VER.setFont(self.font)
        self.LINE_EEPROM_HW_VER.setStyleSheet('border: 1px solid; border-radius: 20px; border-color: #056FE2')

        GROUPBOX_EEPROM_INFO = QtWidgets.QGroupBox("EEPROM INFO", self.central_widget)
        GROUPBOX_EEPROM_INFO.setGeometry(360,575,200,220)
        GROUPBOX_EEPROM_INFO.setFont(self.font)
        GROUPBOX_EEPROM_INFO.setStyleSheet("border: 1px solid grey; background-color : transparent; border-radius: 15px;")
        GROUPBOX_EEPROM_INFO.lower()

        self.LABEL_AIM_COM.setStyleSheet("background-color : transparent; color : #6D6E71")
        self.LABEL_SWITCH_1_COM.setStyleSheet("background-color : transparent; color : #6D6E71")
        self.LABEL_SWITCH_2_COM.setStyleSheet("background-color : transparent; color : #6D6E71")
        self.LABEL_UDC_COM.setStyleSheet("background-color : transparent; color : #6D6E71")
        self.LINE_AIM_COM.setStyleSheet('border: 1px solid; border-radius: 20px; border-color: #056FE2')
        self.LINE_SWITCH_1_COM.setStyleSheet('border: 1px solid; border-radius: 20px; border-color: #056FE2')
        self.LINE_SWITCH_2_COM.setStyleSheet('border: 1px solid; border-radius: 20px; border-color: #056FE2')
        self.LINE_UDC_COM.setStyleSheet('border: 1px solid; border-radius: 20px; border-color: #056FE2')
        self.BTN_AIM_CONNECT.setStyleSheet('border: 2px; border-radius: 20px; background-color: #056FE2; color: white')
        self.BTN_SWITCH_1_CONNECT.setStyleSheet('border: 2px; border-radius: 20px; background-color: #056FE2; color: white')
        self.BTN_SWITCH_2_CONNECT.setStyleSheet('border: 2px; border-radius: 20px; background-color: #056FE2; color: white')
        self.BTN_UDC_CONNECT.setStyleSheet('border: 2px; border-radius: 20px; background-color: #056FE2; color: white')
        self.LABEL_TIMER.setStyleSheet("background-color : transparent; color : #6D6E71")
        self.LABEL_STATUS.setStyleSheet("background-color : transparent; color : #6D6E71")

    def setup_ui_element(self):
        self.elements = {}
        
        for aim in range(aim_num):
            self.elements[aim] = {}
            for direction in list_direction:
                self.elements[aim][direction] = {}
                for pol in list_pol:
                    self.elements[aim][direction][pol] = {}
                    for unit in range(unit_num):
                        self.elements[aim][direction][pol][unit] = {}
        
        for aim in range(aim_num):
            for index_dir, direction in enumerate(list_direction):
                for index_pol, pol in enumerate(list_pol):
                    grid_layout = QGridLayout(self.frame_matrix[index_dir*len(list_pol)+index_pol])
                    grid_layout.setSpacing(5)
                    for row in range(row_num):
                        for col in range(col_num):
                            index = (row * col_num) + col
                            ui = QtWidgets.QPushButton(self.frame_matrix[index_dir*len(list_pol)+index_pol])
                            ui.setFont(self.font)
                            ui.setEnabled(False)
                            grid_layout.addWidget(ui, row, col)
                            unit = element_layout_mapping[index][0]-1
                            element_index = element_layout_mapping[index][1]-1
                            self.elements[aim][direction][pol][unit][element_index] = element(ui, index, aim, unit, element_index)
        
    def btn_run(self):
        self.checkbox_logseq()
        self.total_results = {}
        for aim in range(aim_num):
            self.total_results[aim] = {}
            for direction in list_direction:
                self.total_results[aim][direction] = {}
                for pol in list_pol:
                    self.total_results[aim][direction][pol] = {}        
                    for unit in range(unit_num):
                        self.total_results[aim][direction][pol][unit] = {}
                        for element in range(element_num):
                            self.total_results[aim][direction][pol][unit][element] = "pass"

        self.LABEL_TIMER.setText("0:0")
        self._sync.pluto_pc_abort = False
        self._sync.pluto_pc_pass = True
        gui_params = {}
        gui_params["sn"] = self.LINE_EEPROM_SN.text()
        gui_params["company"] = self.LINE_EEPROM_COMPANY.text()
        gui_params["hw_ver"] = self.LINE_EEPROM_HW_VER.text()
        gui_params["mode"] = self.COMBOBOX_MODE.currentText()
        gui_params["if_start"] = float(self.line_if_start.text())
        gui_params["if_end"] = float(self.line_if_end.text())
        gui_params["if_step"] = float(self.line_if_step.text())
        gui_params["lo"] = float(self.line_lo.text())
        gui_params["aim_list"] = [0]

        self._thread_pc_worker.set_gui_params(gui_params)

        if self.check_instrument("vna") == False:
            return

        self.TEXT_INFO.clear()
        self.ui_behavior("run")
        self.reset_element_color()
        self.timer_start()
        self._thread_pc_worker.start()
    
    def reset_element_color(self):
        for aim in range(aim_num):
            for direction in list_direction:
                for pol in list_pol:      
                    for unit in range(unit_num):
                        for element in range(element_num):
                            self.elements[aim][direction][pol][unit][element].set_style(style_element_init)

    def update_calibration_data(self, dict_data):
        if self._sync.pluto_pc_abort is True:
            return
        direction = dict_data["direction"]
        pol = dict_data["pol"]
        aim = dict_data["aim"]
        unit = dict_data["unit"]
        element = dict_data["element"]
        # freq = dict_data["freq"]
        # measurement = dict_data["result"][freq]
        determination = dict_data["determination"]

        self.append_info("aim{} unit{}-{} {}{}:\n".format(aim+1, unit+1, element+1, direction, pol))
        if self._sync.pluto_pc_pass is True:
            self._sync.pluto_pc_pass = True if determination == "pass" else False
        if self.total_results[aim][direction][pol][unit][element] == "pass":
            self.total_results[aim][direction][pol][unit][element] = determination
        for freq in dict_data["result"]:
            self.append_info("freq_{} amp={}, phase={}\n".format(freq, round(dict_data["result"][freq]["amp"], 1), round(dict_data["result"][freq]["phase"], 1)))

        style = style_element_fail if self.total_results[aim][direction][pol][unit][element] == "fail" else style_element_pass
        self.elements[aim][direction][pol][unit][element].set_style(style)
    
    def update_calibration_indicator(self, dict_data):
        aim = dict_data["aim"]
        direction = dict_data["direction"]
        pol = dict_data["pol"]
        unit = dict_data["unit"]
        element = dict_data["element"]
        self.elements[aim][direction][pol][unit][element].set_style(style_element_running)

    def check_instrument(self, instrument = "vna"):
        if instrument == "vna":
            _instrument = "_vna"
        if hasattr(self._aim_pc_core, _instrument) is False:
            self.popup_message_box("Error", "znb8 connecting error")
            self.ui_behavior("ready")
            self._aim_pc_core.vna_connect()
            return False
        return True
    