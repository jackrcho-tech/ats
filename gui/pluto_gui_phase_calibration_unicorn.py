import os
import sys
import time
import datetime
from PyQt5 import QtWidgets, QtGui, QtCore
from PyQt5.QtCore import QTimer, QThread, pyqtSignal, Qt
from PyQt5.QtGui import QIntValidator, QDoubleValidator
from PyQt5.QtWidgets import QApplication, QMainWindow, QTabWidget, QWidget, QFrame, QGridLayout, QLabel
from logic.aim_phase_calibration_core_unicorn import aim_phase_calibration_core_unicorn
from logic.ats_sync import ats_sync
from tool.logger import logger
from tool.pather import pather
from gui.gui_template import message_dialog, open_file_dialog

# element_layout_mapping = [[4, 3], [4, 2], [3, 3], [3, 2], [2, 3], [2, 2], [1, 3], [1, 2],
#                     [4, 4], [4, 1], [3, 4], [3, 1], [2, 4], [2, 1], [1, 4], [1, 1],
#                     [8, 1], [8, 4], [7, 1], [7, 4], [6, 1], [6, 4], [5, 1], [5, 4],
#                     [8, 2], [8, 3], [7, 2], [7, 3], [6, 2], [6, 3], [5, 2], [5, 3],
#                     [12, 3], [12, 2], [11, 3], [11, 2], [10, 3], [10, 2], [9, 3], [9, 2],
#                     [12, 4], [12, 1], [11, 4], [11, 1], [10, 4], [10, 1], [9, 4], [9, 1],
#                     [16, 1], [16, 4], [15, 1], [15, 4], [14, 1], [14, 4], [13, 1], [13, 4],
#                     [16, 2], [16, 3], [15, 2], [15, 3], [14, 2], [14, 3], [13, 2], [13, 3]
#                     ]

element_layout_mapping_left = [[8, 4], [8, 3], [8, 2], [8, 1], [4, 5], [4, 6], [4, 7], [4, 8], 
                               [8, 8], [8, 7], [8, 6], [8, 5], [4, 1], [4, 2], [4, 3], [4, 4], 
                               [7, 4], [7, 3], [7, 2], [7, 1], [3, 5], [3, 6], [3, 7], [3, 8],
                               [7, 8], [7, 7], [7, 6], [7, 5], [3, 1], [3, 2], [3, 3], [3, 4],
                               [6, 4], [6, 3], [6, 2], [6, 1], [2, 5], [2, 6], [2, 7], [2, 8], 
                               [6, 8], [6, 7], [6, 6], [6, 5], [2, 1], [2, 2], [2, 3], [2, 4], 
                               [5, 4], [5, 3], [5, 2], [5, 1], [1, 5], [1, 6], [1, 7], [1, 8], 
                               [5, 8], [5, 7], [5, 6], [5, 5], [1, 1], [1, 2], [1, 3], [1, 4], 
                    ]

element_layout_mapping_right = [[1, 4], [1, 3], [1, 2], [1, 1], [5, 5], [5, 6], [5, 7], [5, 8], 
                                [1, 8], [1, 7], [1, 6], [1, 5], [5, 1], [5, 2], [5, 3], [5, 4], 
                                [2, 4], [2, 3], [2, 2], [2, 1], [6, 5], [6, 6], [6, 7], [6, 8],
                                [2, 8], [2, 7], [2, 6], [2, 5], [6, 1], [6, 2], [6, 3], [6, 4],
                                [3, 4], [3, 3], [3, 2], [3, 1], [7, 5], [7, 6], [7, 7], [7, 8], 
                                [3, 8], [3, 7], [3, 6], [3, 5], [7, 1], [7, 2], [7, 3], [7, 4], 
                                [4, 4], [4, 3], [4, 2], [4, 1], [8, 5], [8, 6], [8, 7], [8, 8], 
                                [4, 8], [4, 7], [4, 6], [4, 5], [8, 1], [8, 2], [8, 3], [8, 4], 
                    ]

unit_num = 8
element_num = 8
row_num = 8
col_num = 8
aim_num = 4

operation_mode = ["full"]

class pluto_pc_worker(QThread):
    
    def __init__(self, aim_pc_core):
        super().__init__()
        self._logger = logger
        self._aim_pc_core = aim_pc_core
        self._sync = ats_sync()

    update_signal_info = pyqtSignal(str)
    update_signal_calibration_data = pyqtSignal(dict)
    update_signal_control_check = pyqtSignal(dict)
    update_signal_calibration_indicator = pyqtSignal(dict)
    update_signal_finish = pyqtSignal(str)
    
    def set_gui_params(self, gui_params):
        self._gui_params = gui_params

    def abort_check(self):
        return self._sync.pluto_pc_abort

    def run(self):
        dict_cb = {}

        rtn = self._aim_pc_core.setup(self._gui_params)
        
        mode = self._gui_params["mode"]
        self._logger.seq("operation mode = {}".format(mode))

        aim_list = self._gui_params["aim_list"]
        self._aim_pc_core.bin_format_path_checker(aim_list)
        # if mode in [operation_mode[0], operation_mode[2]] and self.abort_check() == False:
        #     info = "Write EEPROM information: start"
        #     self.update_signal_info.emit(info)
        #     rtn = self._aim_pc_core.write_eeporm_information()
        #     info = "Write EEPROM information: done"
        #     self.update_signal_info.emit(info)

        if mode in [operation_mode[0]] and self.abort_check() == False:
            info = "Calibration: start"
            self.update_signal_info.emit(info)

            self.calibration_data = {}
            self.list_output_phase_csv = []
            self.list_output_phase_csv.append(["antenna", "phase", "phase_offset", "amplitude", "status"])

            for direction in ["tx", "rx"]:
                self.calibration_data[direction] = {}
                for pol in ["v", "h"]:
                    self.calibration_data[direction][pol] = {}
                    for aim in aim_list:
                        self.calibration_data[direction][pol][aim] = {}
                        for unit in range(unit_num):
                            self.calibration_data[direction][pol][aim][unit] = {}
                            for element in range(element_num):
                                if self.abort_check() is True:
                                    break
                                self.calibration_data[direction][pol][aim][unit][element] = {}
                                rtn = {}
                                rtn["aim"] = aim
                                rtn["unit"] = unit
                                rtn["element"] = element
                                rtn["direction"] = direction
                                rtn["pol"] = pol
                                self.update_signal_calibration_indicator.emit(rtn)
                                rtn["result"] = self._aim_pc_core.calibrate_1(direction, pol, aim, unit, element)
                                self.update_signal_calibration_data.emit(rtn)

                                for freq in rtn["result"].keys():
                                    rtn["freq"] = freq
                                    p = rtn["result"][freq]["phase"]
                                    p_offset = rtn["p_offset"] = self._aim_pc_core.phase_offset_calculator(p)
                                    a = rtn["result"][freq]["amp"]
                                    a_determination = rtn["determination"] = "pass" if self._aim_pc_core.result_amp_checker(direction, rtn['result'][freq]) == True else "fail"
                                    self._aim_pc_core.write_p_offset_to_bin("data_{}GHz.bin.{}".format(freq, rtn["aim"]+1), rtn)
                                    description = "{}_{}_A{}_U{}_{}_{}GHz".format(direction, pol, aim + 1, unit + 1, element + 1, freq)
                                    self.list_output_phase_csv.append([description, p, p_offset, a, a_determination])
                                
                                    

            if self.abort_check() is False:
                info = "Calibration: done"
                self.update_signal_info.emit(info)

            self.output_calibration_data()

        # if mode in [operation_mode[0], operation_mode[1]] and self.abort_check() == False:
        #     info = "Output phase/amplitude data: start"
        #     self.update_signal_info.emit(info)
        #     rtn = self._aim_pc_core.generate_data()
        #     info = "Output phase/amplitude data: done"
        #     self.update_signal_info.emit(info)

        # if mode in [operation_mode[0], operation_mode[2]] and self.abort_check() == False and self._sync.pluto_pc_pass is True:
        #     info = "Write EEPROM calibration data: start"
        #     self.update_signal_info.emit(info)
        #     try:
        #         rtn = self._aim_pc_core.write_eeporm_calibration_data()
        #     except Exception as e:
        #         info = "Write EEPROM calibration data: {}".format(e)
        #     else:
        #         info = "Write EEPROM calibration data: done"
        #     self.update_signal_info.emit(info)

        # if mode in [operation_mode[0], operation_mode[2]] and self.abort_check() == False and self._sync.pluto_pc_pass is True:
        #     info = "Perform checksum: start"
        #     self.update_signal_info.emit(info)
        #     rtn = self._aim_pc_core.perform_checksum()
        #     info = "Perform checksum: done"
        #     self.update_signal_info.emit(info)

        # if mode in [operation_mode[4]] and self.abort_check() == False:
        #     info = "Aim control check: start"
        #     self.update_signal_info.emit(info)
        #     for running_index in range(len(self._aim_pc_core.element_running_sequence)):
        #         if self.abort_check() is True:
        #             break
        #         element = self._aim_pc_core.element_running_sequence[running_index]
        #         layout_index = element_layout_mapping.index(element)
        #         self.update_signal_calibration_indicator.emit({"index": layout_index})
        #         rtn = self._aim_pc_core.control_check_1(running_index)
        #         self.update_signal_control_check.emit(rtn)
        #     if self.abort_check() is False:
        #         info = "Aim control check: done"
        #         self.update_signal_info.emit(info)
        
        self.update_signal_finish.emit("run_done")

    def output_calibration_data(self):
        title = "unicorn_phase"
        current_time = datetime.datetime.now()
        csv_time = current_time.strftime("%Y_%m_%d_%H_%M_%S")
        self._logger.csv(title, csv_time, self.list_output_phase_csv)

    def stop(self):
        self._stop_thread = True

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


amplitude_spec = -60.0

class pluto_gui_phase_calibration_unicorn(QMainWindow):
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
            self._aim_pc_core.teardown() 
            dialog.close()
            event.accept()
        else:
            event.ignore()

    def __init__(self, core="unicorn"):
        super().__init__()

        # self variables
        self._logger = logger
        if core == "unicorn":
            self._aim_pc_core = aim_phase_calibration_core_unicorn()
        else:
            raise Exception("AiM Type Exception")
        self.aim_connected = False
        self.switch_1_connected = False
        self.switch_2_connected = False
        self.udc_connected = False
        self._sync = ats_sync()

        # worker
        self._thread_pc_worker = pluto_pc_worker(self._aim_pc_core)
        self._thread_pc_worker.update_signal_info.connect(self.append_info)
        self._thread_pc_worker.update_signal_calibration_data.connect(self.update_calibration_data)
        self._thread_pc_worker.update_signal_calibration_indicator.connect(self.update_calibration_indicator)
        self._thread_pc_worker.update_signal_finish.connect(self.ui_behavior)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.timer_update)
        
        # UI
        self.setup_ui()
        self.setup_ui_element()
        self.setup_control()
        self.ui_behavior("init")
        self.show()
    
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

        self.FRAME_MATRIX = []
        for i in range(aim_num):
            self.FRAME_MATRIX.append(QtWidgets.QFrame(self.central_widget))
            self.FRAME_MATRIX[i].setFrameShape(QFrame.Box)
            self.FRAME_MATRIX[i].setStyleSheet("border: 2px solid transparent")

        self.FRAME_MATRIX[0].setGeometry(570, 150, 400, 400)
        self.FRAME_MATRIX[1].setGeometry(570, 560, 400, 400)
        self.FRAME_MATRIX[2].setGeometry(980, 150, 400, 400)
        self.FRAME_MATRIX[3].setGeometry(980, 560, 400, 400)
        
        self.checkbox_aim = []
        for i in range(aim_num):
            self.checkbox_aim.append(QtWidgets.QCheckBox(self))
            self.checkbox_aim[i].setFont(self.font)
            self.checkbox_aim[i].setText(f'AIM{i+1}')

        self.checkbox_aim[1].setChecked(True)
        self.checkbox_aim[0].setGeometry(QtCore.QRect(570, 130, 100, 40))
        self.checkbox_aim[1].setGeometry(QtCore.QRect(570, 540, 100, 40))
        self.checkbox_aim[2].setGeometry(QtCore.QRect(980, 130, 100, 40))
        self.checkbox_aim[3].setGeometry(QtCore.QRect(980, 540, 100, 40))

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
        self.line_if_start.setText("4")
        self.line_if_start.setFont(self.font)
        self.line_if_start.setStyleSheet('border: 1px solid; border-radius: 20px; border-color: #056FE2')

        label_if_end = QtWidgets.QLabel('IF End:', self.central_widget)
        label_if_end.setGeometry(160, 150, 50, 40)
        label_if_end.setFont(self.font)
        self.line_if_end = QtWidgets.QLineEdit('', self.central_widget)
        self.line_if_end.setGeometry(220, 150, 50, 40)
        self.line_if_end.setValidator(QDoubleValidator())
        self.line_if_end.setText("6")
        self.line_if_end.setFont(self.font)
        self.line_if_end.setStyleSheet('border: 1px solid; border-radius: 20px; border-color: #056FE2')

        label_if_step = QtWidgets.QLabel('IF Step:', self.central_widget)
        label_if_step.setGeometry(290, 150, 50, 40)
        label_if_step.setFont(self.font)
        self.line_if_step = QtWidgets.QLineEdit('', self.central_widget)
        self.line_if_step.setGeometry(350, 150, 50, 40)
        self.line_if_step.setValidator(QDoubleValidator())
        self.line_if_step.setText("1")
        self.line_if_step.setFont(self.font)
        self.line_if_step.setStyleSheet('border: 1px solid; border-radius: 20px; border-color: #056FE2')

        label_lo = QtWidgets.QLabel('LO:', self.central_widget)
        label_lo.setGeometry(410, 150, 30, 40)
        label_lo.setFont(self.font)
        self.line_lo = QtWidgets.QLineEdit('', self.central_widget)
        self.line_lo.setGeometry(450, 150, 50, 40)
        self.line_lo.setValidator(QDoubleValidator())
        self.line_lo.setText("23")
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
            for unit in range(unit_num):
                self.elements[aim][unit] = {}

        for aim in range(aim_num):
            if aim <= 1:
                element_layout_mapping = element_layout_mapping_left
            else:
                element_layout_mapping = element_layout_mapping_right
            grid_layout = QGridLayout(self.FRAME_MATRIX[aim])
            grid_layout.setSpacing(5)
            for row in range(row_num):
                for col in range(col_num):
                    index = (row * col_num) + col
                    ui = QtWidgets.QPushButton(self.FRAME_MATRIX[aim])
                    ui.setFont(self.font)
                    ui.setEnabled(False)
                    grid_layout.addWidget(ui, row, col)
                    unit = element_layout_mapping[index][0]-1
                    element_index = element_layout_mapping[index][1]-1
                    self.elements[aim][unit][element_index] = element(ui, index, aim, unit, element_index)

    def set_ui_element_style(self, unit, element_index, style):
        assert unit in range(unit_num)
        assert element_index in range(element_num)
        self.list_elements[unit][element_index].set_style(style)
    
    def setup_control(self):
        self.BTN_AIM_CONNECT.clicked.connect(self.btn_aim_connect)
        self.BTN_SWITCH_1_CONNECT.clicked.connect(self.btn_switch_1_connect)
        self.BTN_SWITCH_2_CONNECT.clicked.connect(self.btn_switch_2_connect)
        self.BTN_UDC_CONNECT.clicked.connect(self.btn_udc_connect)
        self.BTN_RUN.clicked.connect(self.btn_run)
        self.BTN_ABORT.clicked.connect(self.btn_abort)
        self.COMBOBOX_MODE.currentIndexChanged.connect(self.combobox_mode)

    def combobox_mode(self):
        self.device_check()

    def checkbox_logseq(self):
        self._logger.enable_seq = self.CHECKBOX_LOGSEQ.isChecked()

    def timer_start(self):
        self.timer.start(1000)

    def timer_update(self):
        current_time = self.LABEL_TIMER.text()
        current_minute, current_second = map(int, current_time.split(":"))
        # print("current_time={}, current_minute={}, current_second={}".format(current_time, current_minute, current_second))
        if current_second < 59:
            current_second = current_second + 1
        else:
            current_second = 0
            current_minute = current_minute + 1
        self.LABEL_TIMER.setText("{}:{}".format(current_minute, current_second))

    def timer_stop(self):
        self.timer.stop()

    def btn_run(self):
        self.checkbox_logseq()
        self.total_results = {}
        for aim in range(aim_num):
            self.total_results[aim] = {}
            for unit in range(unit_num):
                self.total_results[aim][unit] = {}
                for element in range(element_num):
                    self.total_results[aim][unit][element] = "pass"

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
        gui_params["aim_list"] = [index for index, item in enumerate(self.checkbox_aim) if item.isChecked() is True]

        self._thread_pc_worker.set_gui_params(gui_params)

        if hasattr(self._aim_pc_core, "_vna") is False:
            self.popup_message_box("Error", "znb8 connecting error")
            self.ui_behavior("ready")
            self._aim_pc_core.vna_connect()
            return
        
        self.TEXT_INFO.clear()
        self.ui_behavior("run")
        self.reset_element_color()
        self.timer_start()
        self._thread_pc_worker.start()

    def btn_abort(self):
        self.ui_behavior("abort")
        self._sync.pluto_pc_abort = True
        if self._thread_pc_worker.isRunning():
            dialog = message_dialog("Abort", "Aborting...", "blue", self)
            self._thread_pc_worker.stop()
            self._thread_pc_worker.wait()
            dialog.close()
        self.ui_behavior("abort_done")

    # def device_check(func):
    #     def wrapper(*args, **kwargs):
    #         func(*args, **kwargs)
    #         if self.aim_connected is True and self.switch_connected is True and self.udc_connected is True:
    #             self.ui_behavior("ready")
    #         return ""
    #     return wrapper

    def popup_message_box(self, title, message):
        msg = QtWidgets.QMessageBox()
        msg.setWindowTitle(title)
        msg.setText(message)
        msg.exec_()

    def btn_aim_connect(self):
        dialog = message_dialog("COM port", "Connecting...", "#056FE2", self)
        self.update_widget(self.BTN_AIM_CONNECT, enable=False, text="Connecting...")
        self.update_widget(self.LINE_AIM_COM, enable=False)
        exception_occurred = False
        exception_info = ""
        try:
            self.aim_connected = self._aim_pc_core.aim_connect(self.LINE_AIM_COM.text())
        except Exception as e:
            exception_occurred = True
            exception_info = e
        if self.aim_connected is False or exception_occurred is True:
            self.popup_message_box("Error", "comport connecting error {}".format(exception_info))
            self.update_widget(self.BTN_AIM_CONNECT, enable=True, text="Connect", style=style_button_enable)
            self.update_widget(self.LINE_AIM_COM, enable=True)
        else:
            self.update_widget(self.BTN_AIM_CONNECT, enable=False, text="Connected", style=style_button_disable)
            self.update_widget(self.LINE_AIM_COM, enable=False)
            self.device_check()
        dialog.close()

    # @device_check
    def btn_switch_1_connect(self):
        dialog = message_dialog("COM port", "Connecting...", "#056FE2", self)
        self.update_widget(self.BTN_SWITCH_1_CONNECT, enable=False, text="Connecting...")
        self.update_widget(self.LINE_SWITCH_1_COM, enable=False)
        exception_occurred = False
        exception_info = ""
        try:
            self.switch_1_connected = self._aim_pc_core.switch_1_connect(self.LINE_SWITCH_1_COM.text())
        except Exception as e:
            exception_occurred = True
            exception_info = e
        if self.switch_1_connected is False or exception_occurred is True:
            self.popup_message_box("Error", "comport connecting error {}".format(exception_info))
            self.update_widget(self.BTN_SWITCH_1_CONNECT, enable=True, text="Connect", style=style_button_enable)
            self.update_widget(self.LINE_SWITCH_1_COM, enable=True)
        else:
            self.update_widget(self.BTN_SWITCH_1_CONNECT, enable=False, text="Connected", style=style_button_disable)
            self.update_widget(self.LINE_SWITCH_1_COM, enable=False)
            self.device_check()
        dialog.close()

    # @device_check
    def btn_switch_2_connect(self):
        dialog = message_dialog("COM port", "Connecting...", "#056FE2", self)
        self.update_widget(self.BTN_SWITCH_2_CONNECT, enable=False, text="Connecting...")
        self.update_widget(self.LINE_SWITCH_2_COM, enable=False)
        exception_occurred = False
        exception_info = ""
        try:
            self.switch_2_connected = self._aim_pc_core.switch_2_connect(self.LINE_SWITCH_2_COM.text())
        except Exception as e:
            exception_occurred = True
            exception_info = e
        if self.switch_2_connected is False or exception_occurred is True:
            self.popup_message_box("Error", "comport connecting error {}".format(exception_info))
            self.update_widget(self.BTN_SWITCH_2_CONNECT, enable=True, text="Connect", style=style_button_enable)
            self.update_widget(self.LINE_SWITCH_2_COM, enable=True)
        else:
            self.update_widget(self.BTN_SWITCH_2_CONNECT, enable=False, text="Connected", style=style_button_disable)
            self.update_widget(self.LINE_SWITCH_2_COM, enable=False)
            self.device_check()
        dialog.close()

    # @device_check
    def btn_udc_connect(self):
        dialog = message_dialog("COM port", "Connecting...", "#056FE2", self)
        self.update_widget(self.BTN_UDC_CONNECT, enable=False, text="Connecting...")
        self.update_widget(self.LINE_UDC_COM, enable=False)
        exception_occurred = False
        exception_info = ""
        try:
            self.udc_connected = self._aim_pc_core.udc_connect(self.LINE_UDC_COM.text(), self.line_lo.text())
        except Exception as e:
            exception_occurred = True
            exception_info = e
        if self.udc_connected is False or exception_occurred is True:
            self.popup_message_box("Error", "comport connecting error {}".format(exception_info))
            self.update_widget(self.BTN_UDC_CONNECT, enable=True, text="Connect", style=style_button_enable)
            self.update_widget(self.LINE_UDC_COM, enable=True)
        else:
            self.update_widget(self.BTN_UDC_CONNECT, enable=False, text="Connected", style=style_button_disable)
            self.update_widget(self.LINE_UDC_COM, enable=False)
            self.device_check()
        dialog.close()

    def device_check(self):
        if self.COMBOBOX_MODE.currentText() == "control check" and self.aim_connected is True:
            self.ui_behavior("ready")
        elif self.aim_connected is True and self.switch_1_connected is True and self.switch_2_connected is True and self.udc_connected is True:
            self.ui_behavior("ready")
        else:
            self.ui_behavior("init")

    def ui_behavior(self, scenario):
        if scenario == "run":
            self.update_widget(self.BTN_RUN, enable=False, style=style_button_disable)
            self.update_widget(self.BTN_ABORT, enable=True, style=style_button_enable)
            self.update_widget(self.LABEL_STATUS, style=style_status_blue, text="Running")
        elif scenario == "run_done":
            self.update_widget(self.BTN_RUN, enable=True, style=style_button_enable)
            self.update_widget(self.BTN_ABORT, enable=False, style=style_button_disable)
            if self._sync.pluto_pc_abort is True:
                pass
            elif self._sync.pluto_pc_pass is True:
                self.update_widget(self.LABEL_STATUS, style=style_status_lightgreen, text="PASS")
            elif self._sync.pluto_pc_pass is False:
                self.update_widget(self.LABEL_STATUS, style=style_status_red, text="FAIL")
            self.timer_stop()
        elif scenario == "ready":
            self.update_widget(self.BTN_RUN, enable=True, style=style_button_enable)
            self.update_widget(self.BTN_ABORT, enable=False, style=style_button_disable)
            self.update_widget(self.LABEL_STATUS, style=style_status_lightblue, text="Ready")
        elif scenario == "init":
            self.update_widget(self.BTN_RUN, enable=False, style=style_button_disable)
            self.update_widget(self.BTN_ABORT, enable=False, style=style_button_disable)
            self.update_widget(self.LABEL_STATUS, style=style_status_lightgrey, text="Offline")
        elif scenario == "abort":
            self.update_widget(self.BTN_RUN, enable=False, style=style_button_disable)
            self.update_widget(self.BTN_ABORT, enable=False, style=style_button_disable)
            self.update_widget(self.LABEL_STATUS, style=style_status_orange, text="Aborting")
            self.timer_stop()
        elif scenario == "abort_done":
            self.update_widget(self.BTN_RUN, enable=True, style=style_button_enable)
            self.update_widget(self.BTN_ABORT, enable=False, style=style_button_disable)
            self.update_widget(self.LABEL_STATUS, style=style_status_orange, text="Abort")
        
        # self.update_widget(self.BTN_RUN, enable=True, style=style_button_enable)

    def update_calibration_data(self, dict_data):
        if self._sync.pluto_pc_abort is True:
            return
        direction = dict_data["direction"]
        pol = dict_data["pol"]
        aim = dict_data["aim"]
        unit = dict_data["unit"]
        element = dict_data["element"]
        freq = dict_data["freq"]
        measurement = dict_data["result"][freq]
        determination = dict_data["determination"]

        self.append_info("aim{} unit{}-{} {}{}:\n".format(aim+1, unit+1, element+1, direction, pol))
        if self._sync.pluto_pc_pass is True:
            self._sync.pluto_pc_pass = True if determination == "pass" else False
        if self.total_results[aim][unit][element] == "pass":
            self.total_results[aim][unit][element] = determination
        self.append_info("freq_{} amp={}, phase={}\n".format(freq, measurement["amp"], measurement["phase"]))

        if direction == "rx" and pol == "h":
            style = style_element_fail if self.total_results[aim][unit][element] == "fail" else style_element_pass
            self.elements[aim][unit][element].set_style(style)
        else:
            self.elements[aim][unit][element].set_style(style_element_pending)

    def update_calibration_indicator(self, dict_data):
        aim = dict_data["aim"]
        unit = dict_data["unit"]
        element = dict_data["element"]
        self.elements[aim][unit][element].set_style(style_element_running)

    def append_info(self, info):
        assert isinstance(info, str)
        self.TEXT_INFO.append(info)
        self._logger.seq("[INFO] {}".format(info))

    def update_widget(self, ui, enable=True, text=None, style=None):
        assert ui is not None
        if text is not None:
            assert isinstance(text, str)
            ui.setText(text)
        if enable is not None:
            ui.setEnabled(enable)
        if style is not None:
            ui.setStyleSheet(style)

    def reset_element_color(self):
        for aim in range(aim_num):
            for unit in range(unit_num):
                for element in range(element_num):
                    self.elements[aim][unit][element].set_style(style_element_init)

class element(object):
    def __init__(self, ui, ui_index, aim, unit, element_index):
        self._logger = logger
        self.ui = ui
        self.ui_index = ui_index
        self.unit = unit
        self.element_index = element_index
        self.ui.setFixedSize(40, 40)
        self.set_style(style_element_init)
        self.ui.setText("{}-{}".format(unit + 1, element_index + 1))

    def set_style(self, style):
        self.ui.setStyleSheet(style)







