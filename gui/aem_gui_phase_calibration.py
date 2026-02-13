import os
import sys
from PyQt5 import QtWidgets, QtGui, QtCore
from PyQt5.QtCore import QTimer, QThread, pyqtSignal, Qt
from PyQt5.QtGui import QIntValidator, QDoubleValidator
from PyQt5.QtWidgets import QApplication, QMainWindow, QTabWidget, QWidget, QFrame, QGridLayout, QLabel
from logic.aim_phase_calibration_core_aem import aim_phase_calibration_core_aem
from logic.ats_sync import ats_sync
from tool.logger import logger
from tool.pather import pather
from gui.gui_template import message_dialog, open_file_dialog
from gui.pluto_gui_phase_calibration import pluto_gui_phase_calibration
from gui.pluto_gui_phase_calibration import pluto_pc_worker

element_layout_mapping = [[1, 3], [1, 2], [2, 3], [2, 2], [3, 3], [3, 2], [4, 3], [4, 2], 
                    [1, 4], [1, 1], [2, 4], [2, 1], [3, 4], [3, 1], [4, 4], [4, 1], 
                    [8, 1], [8, 4], [7, 1], [7, 4], [6, 1], [6, 4], [5, 1], [5, 4],
                    [8, 2], [8, 3], [7, 2], [7, 3], [6, 2], [6, 3], [5, 2], [5, 3],
                    [9, 3], [9, 2], [10, 3], [10, 2], [11, 3], [11, 2], [12, 3], [12, 2], 
                    [9, 4], [9, 1], [10, 4], [10, 1], [11, 4], [11, 1], [12, 4], [12, 1], 
                    [16, 1], [16, 4], [15, 1], [15, 4], [14, 1], [14, 4], [13, 1], [13, 4],
                    [16, 2], [16, 3], [15, 2], [15, 3], [14, 2], [14, 3], [13, 2], [13, 3]
                    ]

operation_mode = ["full", 
                  "calibrate only", 
                  "write only",
                  "amplitude scan",
                  "control check"]

operation_pattern = ["cal with element", 
                     "cal with array"]

operation_aim = ["UNICORN (JIO)", 
                 "GELATO", 
                 "IRIS"]

operation_method = ["Full phase swing",
                    "Single phase state"]

class aem_pc_worker(pluto_pc_worker):
    def __init__(self, aim_pc_core):
        super().__init__(aim_pc_core)

    update_signal_info = pyqtSignal(str)
    update_signal_calibration_data = pyqtSignal(dict)
    update_signal_control_check = pyqtSignal(dict)
    update_signal_calibration_indicator = pyqtSignal(dict)
    update_signal_finish = pyqtSignal(str)

    def run(self):
        dict_cb = {}

        rtn = self._aim_pc_core.setup(self._gui_params)
        apo_enabled = self._gui_params["apo"]
        mode = self._gui_params["mode"]
        pattern = self._gui_params["pattern"]
        pol = self._gui_params["pol"]
        self._logger.seq("operation mode = {}".format(mode))
        
        if mode in [operation_mode[0], operation_mode[2]] and self.abort_check() == False:
            info = "Write EEPROM information: start"
            self.update_signal_info.emit(info)
            rtn = self._aim_pc_core.write_eeporm_information()
            info = "Write EEPROM information: done"
            self.update_signal_info.emit(info)

        if mode in [operation_mode[0], operation_mode[1], operation_mode[3]] and self.abort_check() == False:
            if mode == operation_mode[3]:
                info = "Amplitude Scan: start"
            else:
                info = "Calibration: start"
            self.update_signal_info.emit(info)
            for running_index in range(len(self._aim_pc_core.element_running_sequence)):
                if self.abort_check() is True:
                    break
                element = self._aim_pc_core.element_running_sequence[running_index]
                layout_index = element_layout_mapping.index(element)
                self.update_signal_calibration_indicator.emit({"index": layout_index})
                rtn = self._aim_pc_core.calibrate_1(running_index, pattern, pol)
                self.update_signal_calibration_data.emit(rtn)
            if self.abort_check() is False:
                if mode == operation_mode[3]:
                    info = "Amplitude Scan: done"
                else:
                    info = "Calibration: done"
                self.update_signal_info.emit(info)

        if mode in [operation_mode[0], operation_mode[1]] and self.abort_check() == False:
            info = "Output phase/amplitude data: start"
            self.update_signal_info.emit(info)
            rtn = self._aim_pc_core.generate_data(pol)
            info = "Output phase/amplitude data: done"
            self.update_signal_info.emit(info)

        if mode in [operation_mode[0], operation_mode[2]] and self.abort_check() == False and self._sync.pluto_pc_pass is True:
            info = "Write EEPROM calibration data: start"
            self.update_signal_info.emit(info)
            # try:
            if apo_enabled is True:
                rtn = self._aim_pc_core.write_eeporm_calibration_data_apo()
            else:
                rtn = self._aim_pc_core.write_eeporm_calibration_data()
            # except Exception as e:
            #     info = "Write EEPROM calibration data: {}".format(e)
            # else:
            #     info = "Write EEPROM calibration data: done"
            info = "Write EEPROM calibration data: done"
            self.update_signal_info.emit(info)

        if mode in [operation_mode[0], operation_mode[2]] and apo_enabled is False and self.abort_check() == False and self._sync.pluto_pc_pass is True:
            info = "Perform checksum: start"
            self.update_signal_info.emit(info)
            rtn = self._aim_pc_core.perform_checksum()
            info = "Perform checksum: done"
            self.update_signal_info.emit(info)

        if mode in [operation_mode[4]] and apo_enabled is False and self.abort_check() == False:
            info = "Aim control check: start"
            self.update_signal_info.emit(info)
            for running_index in range(len(self._aim_pc_core.element_running_sequence)):
                if self.abort_check() is True:
                    break
                element = self._aim_pc_core.element_running_sequence[running_index]
                layout_index = element_layout_mapping.index(element)
                self.update_signal_calibration_indicator.emit({"index": layout_index})
                rtn = self._aim_pc_core.control_check_1(running_index)
                self.update_signal_control_check.emit(rtn)
            if self.abort_check() is False:
                info = "Aim control check: done"
                self.update_signal_info.emit(info)
        
        self.update_signal_finish.emit("run_done")
        self._aim_pc_core.finish()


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

class aem_gui_phase_calibration(QMainWindow):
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

    def __init__(self, core="gelato", pol="v"):
        super().__init__()
        
        self._logger = logger
        self.pol = pol
        
        try:
            self._aim_pc_core = aim_phase_calibration_core_aem(core)
        except:
            raise Exception("AiM Init Exception")
        self.aim_connected = False
        self.udc_connected = False
        self._sync = ats_sync()
        
        # worker
        self._thread_pc_worker = aem_pc_worker(self._aim_pc_core)
        self._thread_pc_worker.update_signal_info.connect(self.append_info)
        self._thread_pc_worker.update_signal_calibration_data.connect(self.update_calibration_data)
        self._thread_pc_worker.update_signal_control_check.connect(self.update_control_check)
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

        self.width = 1200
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

        self.FRAME_MATRIX = QtWidgets.QFrame(self.central_widget)
        self.FRAME_MATRIX.setGeometry(570, 150, 600, 600)
        self.FRAME_MATRIX.setFrameShape(QFrame.Box)
        self.FRAME_MATRIX.setObjectName("FRAME_MATRIX")

        icon_path = pather.gen_base_path("aethertek_icon.png")
        self.setWindowIcon(QtGui.QIcon(icon_path))
        logo_path = pather.gen_base_path("Aethertek.png")
        self.LABEL_LOGO = QtWidgets.QLabel(self.central_widget)
        self.LABEL_LOGO.setGeometry(QtCore.QRect(40, 10, 150, 50))
        self.LABEL_LOGO.setScaledContents(True)
        self.LABEL_LOGO.setPixmap(QtGui.QPixmap(logo_path))

        group_settings = QtWidgets.QGroupBox("Settings", self.central_widget)
        group_settings.setGeometry(35,70,530,195)
        group_settings.setFont(self.font)
        group_settings.setStyleSheet("border: 1px solid grey; background-color : transparent; border-radius: 15px;")
        group_settings.lower()

        self.LABEL_EEPROM_SN = QtWidgets.QLabel('SN:', self.central_widget)
        self.LABEL_EEPROM_SN.setGeometry(40, 100, 20, 40)
        self.LABEL_EEPROM_SN.setFont(self.font)
        self.LABEL_EEPROM_SN.setObjectName('LABEL_EEPROM_SN')
        self.LINE_EEPROM_SN = QtWidgets.QLineEdit('', self.central_widget)
        self.LINE_EEPROM_SN.setGeometry(95, 100, 130, 40)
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
        # self.COMBOBOX_MODE.setStyleSheet("border-radius: 15px")

        self.LABEL_PATTERN = QtWidgets.QLabel("Pattern:", self.central_widget)
        self.LABEL_PATTERN.setGeometry(260, 150, 50, 40)
        self.LABEL_PATTERN.setFont(self.font)
        self.LABEL_PATTERN.setObjectName("LABEL_PATTERN")
        self.COMBOBOX_PATTERN = QtWidgets.QComboBox(self.central_widget)
        for pattern in operation_pattern:
            self.COMBOBOX_PATTERN.addItem(pattern)
        self.COMBOBOX_PATTERN.setGeometry(315, 152, 130, 40)
        self.COMBOBOX_PATTERN.setFont(self.font)

        self.CHECKBOX_LOGSEQ = QtWidgets.QCheckBox(self)
        self.CHECKBOX_LOGSEQ.setGeometry(QtCore.QRect(460, 100, 100, 40))
        self.CHECKBOX_LOGSEQ.setFont(self.font)
        self.CHECKBOX_LOGSEQ.setObjectName("CHECKBOX_LOGSEQ")
        self.CHECKBOX_LOGSEQ.setChecked(True)
        self.CHECKBOX_LOGSEQ.setText("Enable Log")

        self.checkbox_apo = QtWidgets.QCheckBox(self)
        self.checkbox_apo.setGeometry(QtCore.QRect(460, 130, 100, 40))
        self.checkbox_apo.setFont(self.font)
        self.checkbox_apo.setChecked(False)
        self.checkbox_apo.setText("APO")

        self.checkbox_tx = QtWidgets.QCheckBox(self)
        self.checkbox_tx.setGeometry(460, 160, 100, 40)
        self.checkbox_tx.setFont(self.font)
        self.checkbox_tx.setChecked(False)
        self.checkbox_tx.setText("TX")

        self.checkbox_rx = QtWidgets.QCheckBox(self)
        self.checkbox_rx.setGeometry(460, 190, 100, 40)
        self.checkbox_rx.setFont(self.font)
        self.checkbox_rx.setChecked(False)
        self.checkbox_rx.setText("RX")

        label_if = QtWidgets.QLabel('IF:', self.central_widget)
        label_if.setGeometry(40, 150, 20, 40)
        label_if.setFont(self.font)
        label_if.setStyleSheet("background-color : transparent; color : #6D6E71")
        self.line_if = QtWidgets.QLineEdit('', self.central_widget)
        self.line_if.setGeometry(95, 150, 40, 40)
        self.line_if.setValidator(QDoubleValidator())
        self.line_if.setText("4")
        self.line_if.setFont(self.font)
        self.line_if.setStyleSheet('border: 1px solid; border-radius: 20px; border-color: #056FE2')

        label_lo = QtWidgets.QLabel('LO:', self.central_widget)
        label_lo.setGeometry(140, 150, 20, 40)
        label_lo.setFont(self.font)
        label_lo.setStyleSheet("background-color : transparent; color : #6D6E71")
        self.line_lo = QtWidgets.QLineEdit('', self.central_widget)
        self.line_lo.setGeometry(195, 150, 40, 40)
        self.line_lo.setValidator(QDoubleValidator())
        self.line_lo.setText("22")
        self.line_lo.setFont(self.font)
        self.line_lo.setStyleSheet('border: 1px solid; border-radius: 20px; border-color: #056FE2')

        label_aim = QtWidgets.QLabel('AiM:',self.central_widget)
        label_aim.setGeometry(40, 200, 500, 40)
        label_aim.setFont(self.font)
        label_aim.setStyleSheet("background-color : transparent; color : #6D6E71")
        self.COMBOBOX_AIM = QtWidgets.QComboBox(self.central_widget)
        for aim in operation_aim:
            self.COMBOBOX_AIM.addItem(aim)
        self.COMBOBOX_AIM.setGeometry(95, 202, 130, 40)
        self.COMBOBOX_AIM.setFont(self.font)

        label_method = QtWidgets.QLabel('Method:', self.central_widget)
        label_method.setGeometry(260, 200, 60, 40)
        label_method.setFont(self.font)
        label_method.setStyleSheet("background-color : transparent; color : #6D6E71")
        self.COMBOBOX_METHOD = QtWidgets.QComboBox(self.central_widget)
        for method in operation_method:
            self.COMBOBOX_METHOD.addItem(method)
        self.COMBOBOX_METHOD.setGeometry(315, 202, 130, 40)
        self.COMBOBOX_METHOD.setFont(self.font)


        self.LABEL_TIMER = QLabel("0:0", self)
        self.LABEL_TIMER.setGeometry(1140, 80, 100, 40)
        self.LABEL_TIMER.setFont(self.font)
        self.LABEL_TIMER.setObjectName('LABEL_TIMER')
        
        self.BTN_RUN = QtWidgets.QPushButton("Start", self.central_widget)
        self.BTN_RUN.setGeometry(900, 80, 90, 40)
        self.BTN_RUN.setFont(self.font)
        self.BTN_RUN.setObjectName("BTN_RUN")
        # self.BTN_RUN.setEnabled(False) #for dev gelato k in catr

        self.BTN_ABORT = QtWidgets.QPushButton("Abort", self.central_widget)
        self.BTN_ABORT.setGeometry(1000, 80, 90, 40)
        self.BTN_ABORT.setFont(self.font)
        self.BTN_ABORT.setObjectName("BTN_ABORT")
        self.BTN_ABORT.setEnabled(False)

        self.LABEL_STATUS = QLabel("", self)
        self.LABEL_STATUS.setGeometry(590, 50, 280, 80)
        self.LABEL_STATUS.setFont(self.status_font)
        self.LABEL_STATUS.setObjectName('LABEL_STATUS')
        self.LABEL_STATUS.setAlignment(Qt.AlignCenter)

        self.TEXT_INFO = QtWidgets.QTextEdit(self.central_widget)
        self.TEXT_INFO.setGeometry(40, 270, 510, 360)
        self.TEXT_INFO.setFont(self.font)
        self.TEXT_INFO.setObjectName("TEXT_INFO")
        self.TEXT_INFO.setReadOnly(True)

        self.LABEL_EEPROM_SN.setStyleSheet("background-color : transparent; color : #6D6E71")
        self.LABEL_MODE.setStyleSheet("background-color : transparent; color : #6D6E71")
        self.LABEL_PATTERN.setStyleSheet("background-color : transparent; color : #6D6E71")
        self.LINE_EEPROM_SN.setStyleSheet('border: 1px solid; border-radius: 20px; border-color: #056FE2')
        self.BTN_RUN.setStyleSheet("border: 1px solid; border-color: #056FE2; border-radius: 20px; background-color: #D7F0FF; color: #056FE2")
        self.BTN_ABORT.setStyleSheet("border: 1px solid; border-color: #056FE2; border-radius: 20px; background-color: #D7F0FF; color: #056FE2")
        self.TEXT_INFO.setStyleSheet("background-color: white; border-radius: 15px")
        self.FRAME_MATRIX.setStyleSheet("border: 2px solid transparent")
        
        self.LABEL_AIM_COM = QtWidgets.QLabel('AiM:', self.central_widget)
        self.LABEL_AIM_COM.setGeometry(40, 675, 100, 40)
        self.LABEL_AIM_COM.setFont(self.font)
        self.LABEL_AIM_COM.setObjectName('LABEL_AIM_COM')
        self.LINE_AIM_COM = QtWidgets.QLineEdit('', self.central_widget)
        self.LINE_AIM_COM.setGeometry(140, 675, 100, 40)
        self.LINE_AIM_COM.setObjectName("LINE_AIM_COM")
        self.LINE_AIM_COM.setValidator(QIntValidator())
        self.BTN_AIM_CONNECT = QtWidgets.QPushButton('Connect', self.central_widget)
        self.BTN_AIM_CONNECT.setGeometry(250, 675, 90, 40)
        self.BTN_AIM_CONNECT.setFont(self.font)
        self.BTN_AIM_CONNECT.setObjectName("BTN_AIM_CONNECT")

        self.LABEL_UDC_COM = QtWidgets.QLabel('UDC:', self.central_widget)
        self.LABEL_UDC_COM.setGeometry(40, 725, 100, 40) 
        self.LABEL_UDC_COM.setFont(self.font)     
        self.LABEL_UDC_COM.setObjectName('LABEL_UDC_COM')
        self.LINE_UDC_COM = QtWidgets.QLineEdit('', self.central_widget)
        self.LINE_UDC_COM.setGeometry(140, 725, 100, 40)
        self.LINE_UDC_COM.setObjectName('LINE_UDC_COM')
        self.LINE_UDC_COM.setValidator(QIntValidator())
        self.BTN_UDC_CONNECT = QtWidgets.QPushButton('Connect', self.central_widget)
        self.BTN_UDC_CONNECT.setGeometry(250, 725, 90, 40)
        self.BTN_UDC_CONNECT.setFont(self.font)
        self.BTN_UDC_CONNECT.setObjectName('BTN_UDC_COM')

        self.LABEL_EEPROM_COMPANY = QtWidgets.QLabel('Company:', self.central_widget)
        self.LABEL_EEPROM_COMPANY.setGeometry(365, 675, 80, 40)
        self.LABEL_EEPROM_COMPANY.setFont(self.font)
        self.LABEL_EEPROM_COMPANY.setObjectName('LABEL_EEPROM_COMPANY')
        self.LINE_EEPROM_COMPANY = QtWidgets.QLineEdit('', self.central_widget)
        self.LINE_EEPROM_COMPANY.setGeometry(450, 675, 100, 40)
        self.LINE_EEPROM_COMPANY.setObjectName("LINE_EEPROM_COMPANY")
        self.LINE_EEPROM_COMPANY.setText("Aethertek")

        self.LABEL_EEPROM_HW_VER = QtWidgets.QLabel('HW Version:', self.central_widget)
        self.LABEL_EEPROM_HW_VER.setGeometry(365, 725, 80, 40)
        self.LABEL_EEPROM_HW_VER.setFont(self.font)
        self.LABEL_EEPROM_HW_VER.setObjectName('LABEL_EEPROM_HW_VER')
        self.LINE_EEPROM_HW_VER = QtWidgets.QLineEdit('', self.central_widget)
        self.LINE_EEPROM_HW_VER.setGeometry(450, 725, 100, 40)
        self.LINE_EEPROM_HW_VER.setObjectName("LINE_EEPROM_HW_VER")
        self.LINE_EEPROM_HW_VER.setText("V2.0")

        self.GROUPBOX_DEVICE = QtWidgets.QGroupBox("Device", self.central_widget)
        self.GROUPBOX_DEVICE.setGeometry(35,645,320,150)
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
        GROUPBOX_EEPROM_INFO.setGeometry(360,645,200,150)
        GROUPBOX_EEPROM_INFO.setFont(self.font)
        GROUPBOX_EEPROM_INFO.setStyleSheet("border: 1px solid grey; background-color : transparent; border-radius: 15px;")
        GROUPBOX_EEPROM_INFO.lower()

        self.LABEL_AIM_COM.setStyleSheet("background-color : transparent; color : #6D6E71")
        self.LABEL_UDC_COM.setStyleSheet("background-color : transparent; color : #6D6E71")
        self.LINE_AIM_COM.setStyleSheet('border: 1px solid; border-radius: 20px; border-color: #056FE2')
        self.LINE_UDC_COM.setStyleSheet('border: 1px solid; border-radius: 20px; border-color: #056FE2')
        self.BTN_AIM_CONNECT.setStyleSheet('border: 2px; border-radius: 20px; background-color: #056FE2; color: white')
        self.BTN_UDC_CONNECT.setStyleSheet('border: 2px; border-radius: 20px; background-color: #056FE2; color: white')
        self.LABEL_TIMER.setStyleSheet("background-color : transparent; color : #6D6E71")
        self.LABEL_STATUS.setStyleSheet("background-color : transparent; color : #6D6E71")

    def setup_ui_element(self):
        unit_num = 16
        element_num = 4
        self.elements = {}
        for unit in range(unit_num):
            self.elements[unit] = {}
            for element_index in range(element_num):
                self.elements[unit] = {}

        row_num = 8
        col_num = 8
        grid_layout = QGridLayout(self.FRAME_MATRIX)
        grid_layout.setSpacing(35)
                
        
        for row in range(row_num):
            for col in range(col_num):
                index = (row * col_num) + col
                self.ELEMENT_UI = QtWidgets.QPushButton(self.FRAME_MATRIX)
                self.ELEMENT_UI.setFont(self.font)
                self.ELEMENT_UI.setEnabled(False)
                self.ELEMENT_UI.setText("QQ")
                grid_layout.addWidget(self.ELEMENT_UI, row, col)
                unit = element_layout_mapping[index][0]-1
                element_index = element_layout_mapping[index][1]-1
                self.elements[unit][element_index] = element(self.ELEMENT_UI, index, unit, element_index)

    def set_ui_element_style(self, unit, element_index, style):
        unit_num = 16
        element_num = 4
        assert unit in range(unit_num)
        assert element_index in range(element_num)
        self.list_elements[unit][element_index].set_style(style)
    
    def setup_control(self):
        self.BTN_AIM_CONNECT.clicked.connect(self.btn_aim_connect)
        self.BTN_UDC_CONNECT.clicked.connect(self.btn_udc_connect)
        self.BTN_RUN.clicked.connect(self.btn_run)
        self.BTN_ABORT.clicked.connect(self.btn_abort)
        self.COMBOBOX_MODE.currentIndexChanged.connect(self.combobox_mode)
        self.CHECKBOX_LOGSEQ.clicked.connect(self.checkbox_logseq)

    def combobox_mode(self):
        self.device_check()

    def device_check(self):
        if self.COMBOBOX_MODE.currentText() == "write only" and self.aim_connected is True:
            self.ui_behavior("ready")
        elif self.COMBOBOX_MODE.currentText() == "control check" and self.aim_connected is True:
            self.ui_behavior("ready")
        elif self.aim_connected is True and self.udc_connected is True:
            self.ui_behavior("ready")
        else:
            self.ui_behavior("init")
    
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
        self.LABEL_TIMER.setText("0:0")
        self._sync.pluto_pc_abort = False
        self._sync.pluto_pc_pass = True
        gui_params = {}
        gui_params["sn"] = self.LINE_EEPROM_SN.text()
        gui_params["company"] = self.LINE_EEPROM_COMPANY.text()
        gui_params["hw_ver"] = self.LINE_EEPROM_HW_VER.text()
        gui_params["mode"] = self.COMBOBOX_MODE.currentText()
        gui_params["pattern"] = self.COMBOBOX_PATTERN.currentText()
        gui_params["if"] = float(self.line_if.text())
        gui_params["lo"] = float(self.line_lo.text())
        gui_params["apo"] = self.checkbox_apo.isChecked()
        gui_params["pol"] = self.pol
        if gui_params["mode"] == operation_mode[3]:
            self._sync.pluto_pc_amp_scan = True
        else:
            self._sync.pluto_pc_amp_scan = False

        self._thread_pc_worker.set_gui_params(gui_params)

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

    def update_calibration_data(self, dict_data):
        if self._sync.pluto_pc_abort is True:
            return
        unit = dict_data["unit"]
        element = dict_data["element"]
        amp_tx = dict_data["amplitude"]["tx"]['amp']
        # amp_rx = dict_data["amplitude"]["rx"]['amp']

        # amp_tx_v = dict_data["amplitude"]["tx"]["v"]
        # amp_tx_h = dict_data["amplitude"]["tx"]["h"]
        # amp_rx_v = dict_data["amplitude"]["rx"]["v"]
        # amp_rx_h = dict_data["amplitude"]["rx"]["h"]
        
        result = "PASS"
        # if (amp_tx_v < amplitude_spec or
        #    amp_tx_h < amplitude_spec or
        #    amp_rx_v < amplitude_spec 
        #    amp_rx_h < amplitude_spec
        # ):
        #     result = "FAIL"
        #     self._sync.pluto_pc_pass = False
        # if (amp_tx < amplitude_spec or
        #     amp_rx < amplitude_spec
        #     ):
        if (amp_tx < amplitude_spec 
            ):
            result = "FAIL"
            self._sync.pluto_pc_pass = False

        self.append_info("unit{}-{} amplitude data [{}]:".format(unit+1, element+1, result))
        self.append_info("tx: {}\n".format(amp_tx))
        # self.append_info("tx: {}, rx: {}\n".format(amp_tx, amp_rx))
        # self.append_info("tx_v: {}, rx_v: {}\n".format(amp_tx_v, amp_rx_v))
        # self.append_info("tx_v: {}, tx_h: {}, rx_v: {}, rx_h: {}\n".format(amp_tx_v, amp_tx_h, amp_rx_v, amp_rx_h))

        style = style_element_fail if result == "FAIL" else style_element_pass
        self.elements[unit][element].set_style(style)

    def update_control_check(self, dict_data):
        if self._sync.pluto_pc_abort is True:
            return
        unit = dict_data["unit"]
        element = dict_data["element"]
        check_result = dict_data["check_result"]
        
        failed_phase = []
        result = "PASS"
        control_check_num = 10
        for step in range(control_check_num):
            if check_result[step] is False:
                result = "FAIL"
                failed_phase.append(step)
                self._sync.pluto_pc_pass = False

        self.append_info("unit{}-{} control check: [{}]:".format(unit+1, element+1, result))
        if result == "FAIL":
            self.append_info("failed phase: [{}]\n".format(failed_phase))

        style = style_element_fail if result == "FAIL" else style_element_pass
        self.elements[unit][element].set_style(style)

    def update_calibration_indicator(self, dict_data):
        index = dict_data["index"]
        unit = element_layout_mapping[index][0]-1
        element = element_layout_mapping[index][1]-1
        self.elements[unit][element].set_style(style_element_running)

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

    def reset_element_color(self):
        unit_num = 16
        element_num = 4
        for unit in range(unit_num):
            for element in range(element_num):
                self.elements[unit][element].set_style(style_element_init)

class element(object):
    def __init__(self, ui, ui_index, unit, element_index):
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