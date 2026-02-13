# -*- coding: utf-8 -*-
import os
import time
import datetime
import math
import typing
import platform
import csv
from PyQt5 import QtCore, QtGui, QtWidgets
from PyQt5.QtGui import QIntValidator, QDoubleValidator
from PyQt5.QtCore import QObject, QThread, pyqtSignal, QTimer, Qt
from logic.pluto_core_engineer import pluto_core_engineer
from config.ats_config_pluto import ats_config_pluto
from tool.logger import logger
from tool.pather import pather
from gui.gui_template import message_dialog, popup_message_box
from logic.ats_sync import ats_sync


# class subwindow_password(QtWidgets.QDialog):
#     def __init__(self):
#         super().__init__()
#         self.signal_is_engineer_mode = None
#         self.set_ui()
#         self.setup_control()

#     def set_ui(self):
#         self.width = 400
#         self.height = 300
#         self.font = QtGui.QFont()
#         self.font.setFamily("Century Gothic")
#         self.font.setBold(True)
#         self.font.setWeight(75)
#         self.font.setPixelSize(14)

#         self.setWindowTitle('Password Window')
#         self.setGeometry(640, 450, 350, 200)
#         self.LABEL_PASSWORD = QtWidgets.QLabel("Password: ", self)
#         self.LABEL_PASSWORD.setGeometry(70, 25, 70, 40)
#         self.LABEL_PASSWORD.setFont(self.font)
#         self.LINE_PASSWORD = QtWidgets.QLineEdit('', self)
#         self.LINE_PASSWORD.setGeometry(70, 70, 220, 40)
#         self.LINE_PASSWORD.setFont(self.font)
#         self.BTN_ENTER = QtWidgets.QPushButton("Enter", self)
#         self.BTN_ENTER.setGeometry(230, 130, 60, 40)
#         self.BTN_ENTER.setFont(self.font)
#         project_directory = os.path.dirname(os.path.abspath(__file__))
#         icon_path = os.path.join(project_directory, "aethertek_icon.png")
#         self.setWindowIcon(QtGui.QIcon(icon_path))
#         self.LINE_PASSWORD.setStyleSheet("border: 2px solid; border-radius: 10px")
#         self.BTN_ENTER.setStyleSheet("border: 2px solid; border-radius: 10px")

#     def popup_message_box(self, title, message):
#         msg = QtWidgets.QMessageBox()
#         msg.setWindowTitle(title)
#         msg.setText(message)
#         msg.exec_()

#     def setup_control(self):
#         self.BTN_ENTER.clicked.connect(self.btn_enter)
        
#     def btn_enter(self):
#         password = self.LINE_PASSWORD.text()
#         if password == "1111":
#             self._is_engineer_mode = True
#         else:
#             self._is_engineer_mode = False
#             self.popup_message_box("Error", "Wrong password.")
#         self.close()

# LOW_FREQ_RF = "24.3"
# LOW_FREQ_IF = "2700E+6"
# MIDDLE_FREQ_RF = "25.9"
# MIDDLE_FREQ_IF = "4300E+6"
# HIGH_FREQ_RF = "27.4"
# HIGH_FREQ_IF = "5800E+6"

class pluto_worker(QThread):
    
    @property
    def b_loop(self):
        return self._b_loop

    @b_loop.setter
    def b_loop(self, value):
        self._b_loop = value

    def read_compensation(self):
        csv_path = pather.gen_log_path("compensation_{}.csv".format(self._product_type))
        csv_rows = []
        with open(csv_path, 'r') as file:
            csv_reader = csv.reader(file)    
            for row in csv_reader:
                csv_rows.append(row)
        self.freqs_rf = [csv_rows[0][1], csv_rows[0][2], csv_rows[0][3]]
        
        lo_base = 21.6
        if self._product_type == "gelato":
            lo_base = 21.6
        elif self._product_type == "iris":
            lo_base = 24
        lo = lo_base * 1000000000
        
        self._sync.pluto_freqs_rf = self.freqs_rf
        self.freqs_if = []
        for index in range(3):
            self.freqs_if.append(round((float)(self.freqs_rf[index]) * 1000000000 - lo, 1))
        self._sync.pluto_freqs_if = self.freqs_if

        self.freq_config = [
                            {"if": self.freqs_if[0], "rf": self.freqs_rf[0]},
                            {"if": self.freqs_if[1], "rf": self.freqs_rf[1]}, 
                            {"if": self.freqs_if[2], "rf": self.freqs_rf[2]}
                        ]
        # self.freq_config = [
        #                     {"if": freqs_if[0], "rf": self.freqs_rf[0], "lo": "21.6"},
        #                     {"if": freqs_if[1], "rf": self.freqs_rf[1], "lo": "21.6"}, 
        #                     {"if": freqs_if[2], "rf": self.freqs_rf[2], "lo": "21.6"}
        #                 ]

        self.compensation_data = {}
        for row in range(1, len(csv_rows)):
            path, direction = csv_rows[row][0].split("_")
            if direction == "tx":
                self.compensation_data[path] = {}
            self.compensation_data[path][direction] = {}
            self.compensation_data[path][direction][self.freq_config[0]["if"]] = (float)(csv_rows[row][1])
            self.compensation_data[path][direction][self.freq_config[1]["if"]] = (float)(csv_rows[row][2])
            self.compensation_data[path][direction][self.freq_config[2]["if"]] = (float)(csv_rows[row][3])

        self._sync.pluto_eirp_offset = self.compensation_data

    def __init__(self, pluto_engineer, product_type="gelato"):
        super().__init__()
        self._logger = logger
        self._the_pluto_engineer = pluto_engineer

        self._product_type = product_type

        self.b_loop = False
        self._sync = ats_sync()

        try:
            self.read_compensation()
        except Exception as e:
            popup_message_box("error", "read compensation csv error")

        # lo = 21.6 * 1000000
        # self.freq_config = [
        #                     {"if": round((float)(self.freqs[0]) * 1000000 - lo, 1), "rf": self.freqs[0], "lo": "21.6"},
        #                     {"if": round((float)(self.freqs[1]) * 1000000 - lo, 1), "rf": self.freqs[1], "lo": "21.6"}, 
        #                     {"if": round((float)(self.freqs[2]) * 1000000 - lo, 1), "rf": self.freqs[2], "lo": "21.6"}
                            # {"if": "2300E+6", "rf": "24.3", "lo": "22"},
                            # {"if": "3900E+6", "rf": "25.9", "lo": "22"}, 
                            # {"if": "5400E+6", "rf": "27.4", "lo": "22"}
                           # ]
        

        self.eirp_offset = self.compensation_data
        # {
        #     "1v": 
        #     {
        #             "tx":
        #             {
        #                 self.freq_config[0]["if"]: -67.1, 
        #                 self.freq_config[1]["if"]: -67.1,
        #                 self.freq_config[2]["if"]: -70.7
        #             },
        #             "rx":
        #             {
        #                 self.freq_config[0]["if"]: -47.1, 
        #                 self.freq_config[1]["if"]: -49.3,
        #                 self.freq_config[2]["if"]: -52.5
        #             }
        #     },
        #     "1h": 
        #     {
        #             "tx":
        #             {
        #                 self.freq_config[0]["if"]: -62.3, 
        #                 self.freq_config[1]["if"]: -60.0,
        #                 self.freq_config[2]["if"]: -63.1
        #             },
        #             "rx":
        #             {
        #                 self.freq_config[0]["if"]: -39.8, 
        #                 self.freq_config[1]["if"]: -40.6,
        #                 self.freq_config[2]["if"]: -43.0
        #             }
        #     },
        #     "2v": 
        #     {
        #             "tx":
        #             {
        #                 self.freq_config[0]["if"]: -66.9, 
        #                 self.freq_config[1]["if"]: -66.5,
        #                 self.freq_config[2]["if"]: -70.7
        #             },
        #             "rx":
        #             {
        #                 self.freq_config[0]["if"]: -46.9, 
        #                 self.freq_config[1]["if"]: -48.8,
        #                 self.freq_config[2]["if"]: -52.5
        #             }
        #     },
        #     "2h": 
        #     {
        #             "tx":
        #             {
        #                 self.freq_config[0]["if"]: -60.8, 
        #                 self.freq_config[1]["if"]: -59.1,
        #                 self.freq_config[2]["if"]: -62.4
        #             },
        #             "rx":
        #             {
        #                 self.freq_config[0]["if"]: -38.3, 
        #                 self.freq_config[1]["if"]: -39.7,
        #                 self.freq_config[2]["if"]: -42.3
        #             }
        #     },
        #     "3v": 
        #     {
        #             "tx":
        #             {
        #                 self.freq_config[0]["if"]: -67.6, 
        #                 self.freq_config[1]["if"]: -67.6,
        #                 self.freq_config[2]["if"]: -71.9
        #             },
        #             "rx":
        #             {
        #                 self.freq_config[0]["if"]: -47.6, 
        #                 self.freq_config[1]["if"]: -50.0,
        #                 self.freq_config[2]["if"]: -53.7
        #             }
        #     },
        #     "3h": 
        #     {
        #             "tx":
        #             {
        #                 self.freq_config[0]["if"]: -62.4, 
        #                 self.freq_config[1]["if"]: -60.6,
        #                 self.freq_config[2]["if"]: -64.1
        #             },
        #             "rx":
        #             {
        #                 self.freq_config[0]["if"]: -39.9, 
        #                 self.freq_config[1]["if"]: -41.2,
        #                 self.freq_config[2]["if"]: -44.0
        #             }
        #     },
        #     "4v": 
        #     {
        #             "tx":
        #             {
        #                 self.freq_config[0]["if"]: -67.3, 
        #                 self.freq_config[1]["if"]: -67.1,
        #                 self.freq_config[2]["if"]: -70.7
        #             },
        #             "rx":
        #             {
        #                 self.freq_config[0]["if"]: -47.3, 
        #                 self.freq_config[1]["if"]: -49.4,
        #                 self.freq_config[2]["if"]: -52.5
        #             }
        #     },
        #     "4h": 
        #     {
        #             "tx":
        #             {
        #                 self.freq_config[0]["if"]: -62.5, 
        #                 self.freq_config[1]["if"]: -60.5,
        #                 self.freq_config[2]["if"]: -64.0
        #             },
        #             "rx":
        #             {
        #                 self.freq_config[0]["if"]: -40.0,
        #                 self.freq_config[1]["if"]: -41.2,
        #                 self.freq_config[2]["if"]: -43.9
        #             }
        #     },
        #     "5v": 
        #     {
        #             "tx":
        #             {
        #                 self.freq_config[0]["if"]: -67.4, 
        #                 self.freq_config[1]["if"]: -67.0,
        #                 self.freq_config[2]["if"]: -70.6
        #             },
        #             "rx":
        #             {
        #                 self.freq_config[0]["if"]: -47.4, 
        #                 self.freq_config[1]["if"]: -49.3,
        #                 self.freq_config[2]["if"]: -52.4
        #             }
        #     },
        #     "5h": 
        #     {
        #             "tx":
        #             {
        #                 self.freq_config[0]["if"]: -63.2, 
        #                 self.freq_config[1]["if"]: -61.2,
        #                 self.freq_config[2]["if"]: -64.3
        #             },
        #             "rx":
        #             {
        #                 self.freq_config[0]["if"]: -40.7, 
        #                 self.freq_config[1]["if"]: -41.9,
        #                 self.freq_config[2]["if"]: -44.2
        #             }
        #     }
        # }

        self._action_config = [
                               {
                                "instru":{"angle": "0", "eirp_offset": self.eirp_offset["1v"]}, 
                                "aim": {"beam": "1", "pol": "v"}, 
                                "switch": {"index": "1", "port": "1"}, 
                                "slide": {"x": 0, "y": 0}, 
                                "order": 0,
                                "criteria": {"eirp": 47.0, "evm": 6.0, "gain": 50},
                                "freq": self.freq_config
                               },
                               {
                                "instru":{"angle": "0", "eirp_offset": self.eirp_offset["1h"]}, 
                                "aim": {"beam": "1", "pol": "h"}, 
                                "switch": {"index": "2", "port": "1"}, 
                                "slide": {"x": 0, "y": 0}, 
                                "order": 1,
                                "criteria": {"eirp": 47.0, "evm": 6.0, "gain": 50},
                                "freq": self.freq_config
                               },
                               {
                                "instru":{"angle": "30", "eirp_offset": self.eirp_offset["3v"]}, 
                                "aim": {"beam": "10", "pol": "v"}, 
                                "switch": {"index": "1", "port": "3"}, 
                                "slide": {"x": 0, "y": 0}, 
                                "order": 2, 
                                "criteria": {"eirp": 45.0, "evm": 6.0, "gain": 48},
                                "freq": self.freq_config
                               },
                               {
                                "instru":{"angle": "30", "eirp_offset": self.eirp_offset["3h"]}, 
                                "aim": {"beam": "10", "pol": "h"}, 
                                "switch": {"index": "2", "port": "3"}, 
                                "slide": {"x": 0, "y": 0}, 
                                "order": 3,
                                "criteria": {"eirp": 45.0, "evm": 6.0, "gain": 48},
                                "freq": self.freq_config
                               },
                               {
                                "instru":{"angle": "30", "eirp_offset": self.eirp_offset["4v"]}, 
                                "aim": {"beam": "19", "pol": "v"}, 
                                "switch": {"index": "1", "port": "4"}, 
                                "slide": {"x": 0, "y": 0}, 
                                "order": 4,
                                "criteria": {"eirp": 45.0, "evm": 6.0, "gain": 48},
                                "freq": self.freq_config
                               },
                               {
                                "instru":{"angle": "30", "eirp_offset": self.eirp_offset["4h"]}, 
                                "aim": {"beam": "19", "pol": "h"}, 
                                "switch": {"index": "2", "port": "4"}, 
                                "slide": {"x": 0, "y": 0}, 
                                "order": 5,
                                "criteria": {"eirp": 45.0, "evm": 6.0, "gain": 48},
                                "freq": self.freq_config
                               },
                               {
                                "instru":{"angle": "30", "eirp_offset": self.eirp_offset["5v"]}, 
                                "aim": {"beam": "16", "pol": "v"}, 
                                "switch": {"index": "1", "port": "5"}, 
                                "slide": {"x": 0, "y": 0}, 
                                "order": 6,  
                                "criteria": {"eirp": 45.0, "evm": 6.0, "gain": 48},
                                "freq": self.freq_config
                               },
                               {
                                "instru":{"angle": "30", "eirp_offset": self.eirp_offset["5h"]}, 
                                "aim": {"beam": "16", "pol": "h"}, 
                                "switch": {"index": "2", "port": "5"}, 
                                "slide": {"x": 0, "y": 0}, 
                                "order": 7, 
                                "criteria": {"eirp": 45.0, "evm": 6.0, "gain": 48},
                                "freq": self.freq_config
                               },
                               {
                                "instru":{"angle": "30", "eirp_offset": self.eirp_offset["2v"]}, 
                                "aim": {"beam": "13", "pol": "v"}, 
                                "switch": {"index": "1", "port": "2"}, 
                                "slide": {"x": 0, "y": 0}, 
                                "order": 8, 
                                "criteria": {"eirp": 45.0, "evm": 6.0, "gain": 48},
                                "freq": self.freq_config
                               },
                               {
                                "instru":{"angle": "30", "eirp_offset": self.eirp_offset["2h"]}, 
                                "aim": {"beam": "13", "pol": "h"}, 
                                "switch": {"index": "2", "port": "2"}, 
                                "slide": {"x": 0, "y": 0}, 
                                "order": 9,
                                "criteria": {"eirp": 45.0, "evm": 6.0, "gain": 48},
                                "freq": self.freq_config
                               },
                               {
                                "instru":{"angle": "60", "eirp_offset": self.eirp_offset["3v"]}, 
                                "aim": {"beam": "42", "pol": "v"}, 
                                "switch": {"index": "1", "port": "3"}, 
                                "slide": {"x": 30, "y": 0}, 
                                "order": 10,
                                "criteria": {"eirp": 39.0, "evm": 6.0, "gain": 42},
                                "freq": self.freq_config
                               },
                               {
                                "instru":{"angle": "60", "eirp_offset": self.eirp_offset["3h"]}, 
                                "aim": {"beam": "42", "pol": "h"}, 
                                "switch": {"index": "2", "port": "3"}, 
                                "slide": {"x": 30, "y": 0}, 
                                "order": 11,
                                "criteria": {"eirp": 39.0, "evm": 6.0, "gain": 42},
                                "freq": self.freq_config
                               },
                               {
                                "instru":{"angle": "60", "eirp_offset": self.eirp_offset["4v"]}, 
                                "aim": {"beam": "60", "pol": "v"}, 
                                "switch": {"index": "1", "port": "4"}, 
                                "slide": {"x": 0, "y": 30}, 
                                "order": 12,
                                "criteria": {"eirp": 39.0, "evm": 6.0, "gain": 42},
                                "freq": self.freq_config
                               },
                               {
                                "instru":{"angle": "60", "eirp_offset": self.eirp_offset["4h"]}, 
                                "aim": {"beam": "60", "pol": "h"}, 
                                "switch": {"index": "2", "port": "4"}, 
                                "slide": {"x": 0, "y": 30}, 
                                "order": 13, 
                                "criteria": {"eirp": 39.0, "evm": 6.0, "gain": 42},
                                "freq": self.freq_config
                               },
                               {
                                "instru":{"angle": "60", "eirp_offset": self.eirp_offset["5v"]}, 
                                "aim": {"beam": "54", "pol": "v"}, 
                                "switch": {"index": "1", "port": "5"}, 
                                "slide": {"x": -30, "y": 0}, 
                                "order": 14,
                                "criteria": {"eirp": 39.0, "evm": 6.0, "gain": 42},
                                "freq": self.freq_config
                               },
                               {
                                "instru":{"angle": "60", "eirp_offset": self.eirp_offset["5h"]}, 
                                "aim": {"beam": "54", "pol": "h"}, 
                                "switch": {"index": "2", "port": "5"}, 
                                "slide": {"x": -30, "y": 0}, 
                                "order": 15,
                                "criteria": {"eirp": 39.0, "evm": 6.0, "gain": 42},
                                "freq": self.freq_config
                               },
                               {
                                "instru":{"angle": "60", "eirp_offset": self.eirp_offset["2v"]}, 
                                "aim": {"beam": "48", "pol": "v"}, 
                                "switch": {"index": "1", "port": "2"}, 
                                "slide": {"x": 0, "y": -30}, 
                                "order": 16,
                                "criteria": {"eirp": 39.0, "evm": 6.0, "gain": 42},
                                "freq": self.freq_config
                               },
                               {
                                "instru":{"angle": "60", "eirp_offset": self.eirp_offset["2h"]}, 
                                "aim": {"beam": "48", "pol": "h"}, 
                                "switch": {"index": "2", "port": "2"}, 
                                "slide": {"x": 0, "y": -30}, 
                                "order": 17,
                                "criteria": {"eirp": 39.0, "evm": 6.0, "gain": 42},
                                "freq": self.freq_config
                               }
                ]
        
    update_signal_premeasured = pyqtSignal(dict)
    update_signal_postmeasured = pyqtSignal(dict)
    update_signal_measured = pyqtSignal(dict)
    update_signal_reset = pyqtSignal()
    update_signal_termination = pyqtSignal()
    update_signal_exception = pyqtSignal()

    def set_gui_params(self, gui_params):
        self._gui_params = gui_params

    def run(self):
        self._stop_thread = False
        self._list_csv = []
        self._list_csv.append(["Beam ID", "Pol.", "Direction", "Freq.", "EVM", "EVM Result", "EIRP", "EIRP Result", "Gain", "Gain Result", "SG Power"])
        count = 0

        freqs_enabled_rf = self._sync.pluto_freqs_enabled_rf

        while self._stop_thread is False:
            self.update_signal_reset.emit()
            current_time = datetime.datetime.now()
            self.csv_time = current_time.strftime("%Y_%m_%d_%H_%M_%S")
            
            if self.b_loop is True:
                print("count={}".format(count))
                print("current_time={}".format(current_time))
                self._logger.seq("count={}".format(count))
                self._logger.seq("current_time={}".format(current_time))
                count += 1

            
            self._the_pluto_engineer.slide_open()
            self._the_pluto_engineer.preset()
            
            middle_freq_rf = self._sync.pluto_freqs_rf[1]

            total_result_pass = True

            for config in self._action_config:
                if self._stop_thread is True:
                    break

                dict_rtn = {}
                self._logger.seq("\n\n")
                self._logger.seq("GUI run config={}".format(config))

                
                dict_rtn["beam"] = config["aim"]["beam"]
                self.update_signal_premeasured.emit(dict_rtn)
                dict_rtn["pol"] = config["aim"]["pol"]
                dict_rtn["pos_x"] = config["slide"]["x"]
                dict_rtn["pos_y"] = config["slide"]["y"]
                dict_rtn["result"] = {}
                try:
                    dict_rtn["result"]["value"] = self._the_pluto_engineer.run(config)
                    self._logger.seq("dict_rtn={}".format(dict_rtn))
                except Exception as e:
                    self._logger.seq("Running Exception: {}".format(e))
                    self.stop()
                    self.update_signal_exception.emit()
                    break
                self.update_signal_measured.emit(dict_rtn)
                dict_rtn["result"]["fail"] = 0
                for direction in ["tx", "rx"]:
                    for freq in self.freq_config:
                        if freq["rf"] not in freqs_enabled_rf:
                            continue
                        line_csv = []
                        line_csv.append(dict_rtn["beam"])
                        line_csv.append(dict_rtn["pol"])
                        line_csv.append(direction)
                        line_csv.append(freq["rf"])
                        if direction == "tx":
                            line_csv.append(dict_rtn["result"]["value"][direction][freq["rf"]]["evm"])
                            if freq["rf"] != middle_freq_rf:
                                line_csv.append("---")
                            elif 0 < dict_rtn["result"]["value"][direction][freq["rf"]]["evm"] < config["criteria"]["evm"]:
                                line_csv.append("PASS")
                            else:
                                line_csv.append("FAIL")
                                total_result_pass = False
                                dict_rtn["result"]["fail"] |= 1
                            line_csv.append(dict_rtn["result"]["value"][direction][freq["rf"]]["eirp"])
                            if freq["rf"] != middle_freq_rf:
                                line_csv.append("---")
                            elif dict_rtn["result"]["value"][direction][freq["rf"]]["eirp"] >= config["criteria"]["eirp"]:
                                line_csv.append("PASS")
                            else:
                                line_csv.append("FAIL")
                                total_result_pass = False
                                dict_rtn["result"]["fail"] |= 1
                            line_csv.append("---")
                            line_csv.append("---")
                        else: #rx
                            line_csv.append("---")
                            line_csv.append("---")
                            line_csv.append("---")
                            line_csv.append("---")
                            line_csv.append(dict_rtn["result"]["value"][direction][freq["rf"]]["gain"])
                            if dict_rtn["result"]["value"][direction][freq["rf"]]["gain"] >= config["criteria"]["gain"]:
                                line_csv.append("PASS")
                            else:
                                line_csv.append("FAIL")
                                total_result_pass = False
                                dict_rtn["result"]["fail"] |= 1
                        line_csv.append(dict_rtn["result"]["value"][direction][freq["rf"]]["sg_power"])
                        self._list_csv.append(line_csv)
                self.update_signal_postmeasured.emit(dict_rtn)
            # self._the_pluto_engineer.slide_close()
            self._sync.pluto_rft_pass = total_result_pass
            if self.b_loop is False or self._stop_thread is True:
                self.stop()
                self._the_pluto_engineer.action_slide({"x": 0, "y": 0})
                self._the_pluto_engineer.slide_close()
                break
            else:
                self._the_pluto_engineer.slide_power_cycle()
                # time.sleep(60)

        self.write_csv_result()
        # self._the_pluto_engineer.slide_open()
        # self._the_pluto_engineer.slide_reset_position()
        # self._the_pluto_engineer.slide_close()
        self.update_signal_termination.emit()
 
    def stop(self):
        self._stop_thread = True

    def write_csv_result(self):
        title = "result_{}".format(self._gui_params["sn"])
        self._logger.csv(title, self.csv_time, self._list_csv)


class mainwindow_customized(QtWidgets.QWidget):
    def __init__(self, pluto_core):
        super().__init__()
        self._pluto_core = pluto_core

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
            # QtWidgets.QApplication.processEvents()
            self._pluto_core.teardown()
            # self._pluto_core.slide_open()
            # self._pluto_core.slide_reset_position()
            # self._pluto_core.slide_close()
            dialog.close()
            event.accept()
        else:
            event.ignore()

class pluto_mainwindow_engineer(object):
    def __init__(self, product_type="gelato"):
        super().__init__()
        self._logger = logger
        self._sync = ats_sync()

        self._product_type = product_type
        self.bmove = False
        self._is_engineer_mode = False
        self._device_connected = False
        self.beam_list_engineer = []
        self.beam_list_count = 0
        
        self._aim_connected = False
        self._switch_connected_1 = False
        self._switch_connected_2 = False
        self._udc_connected = False

        # to do: in advance only
        self._test_config = {}

        try:
            self._pluto_engineer = pluto_core_engineer(self._product_type)
        except Exception as e:
            popup_message_box("error", "{}".format(e))
            popup_message_box("error", "open failed, please check instrument setup")
            return

        self._thread_pluto_engineer = pluto_worker(self._pluto_engineer, self._product_type)
        self._action_config = self._thread_pluto_engineer._action_config
        self._thread_pluto_engineer.update_signal_measured.connect(self.updater_info)
        self._thread_pluto_engineer.update_signal_premeasured.connect(self.updater_premeasure)
        self._thread_pluto_engineer.update_signal_postmeasured.connect(self.updater_postmeasure)
        self._thread_pluto_engineer.update_signal_reset.connect(self.reset_beam_color)
        self._thread_pluto_engineer.update_signal_termination.connect(self.worker_termination)
        self._thread_pluto_engineer.update_signal_exception.connect(self.worker_exception)
        self._form = mainwindow_customized(self._pluto_engineer)
        self.ui = ui_manager(self._form)
        self.setup_control()
        self._form.show()

        self.timer = QTimer(self._form)
        self.timer.timeout.connect(self.timer_update)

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
        self.ui.BTN_RESTORE.clicked.connect(self.btn_restore)
        self.ui.BTN_ADV_SET.clicked.connect(self.btn_advance)
        self.ui.BTN_RUN.clicked.connect(self.btn_run)
        self.ui.BTN_ABORT.clicked.connect(self.btn_abort)
        self.ui.BTN_CLEAR.clicked.connect(self.btn_clear)
        self.ui.CHECKBOX_LOOP.clicked.connect(self.checkbox_loop)
        validator = QDoubleValidator()
        self.setup_beam_control()

        self.ui.BTN_AIM_CONNECT.clicked.connect(self.btn_aim_connect)
        self.ui.BTN_SWITCH_CONNECT_1.clicked.connect(self.btn_switch_connect_1)
        self.ui.BTN_SWITCH_CONNECT_2.clicked.connect(self.btn_switch_connect_2)
        self.ui.BTN_UDC_CONNECT.clicked.connect(self.btn_udc_connect)
        self.ui.CHECKBOX_LOGSEQ.clicked.connect(self.checkbox_logseq)

    def checkbox_logseq(self):
        self._logger.enable_seq = self.ui.CHECKBOX_LOGSEQ.isChecked()

    def setup_beam_control(self):
        for index in range(len(self.ui.beam_dict)):
            self.ui.beam_dict[f'BTN_{index + 1}']['beam'].clicked.connect(self.btn_sender_beam)

    def btn_sender_beam(self):
        sender = QtWidgets.qApp.sender()
        ui_beam = self.ui.beam_dict.get(sender.objectName())
        if self._is_engineer_mode:
            self.update_beam_state(ui_beam, self._is_engineer_mode)
            self.advance_beam_set(ui_beam)

    def btn_advance(self): 
        if self._is_engineer_mode:
            self._is_engineer_mode = not self._is_engineer_mode
            self.set_test_list()
        else:
            self.sub_window = subwindow_password()
            self.sub_window.exec_()
            if self.sub_window._is_engineer_mode:
                self.recive_password(self.sub_window._is_engineer_mode)
                self.beam_list_engineer = []
                self.beam_list_count = 0
                for beam_index in range(len(self.ui.beam_dict)):
                    ui_item = self.ui.beam_dict[f'BTN_{beam_index + 1}']
                    self.update_beam_state(ui_item, self._is_engineer_mode, False)
                    self.ui.update_widget(self._is_engineer_mode, self.beam_list_engineer, ui_item) 
        self.ui.advance_connect_result(self._is_engineer_mode)
        self.ui.update_widget(self._is_engineer_mode, self.beam_list_engineer, None) 

    def setup_freqs(self):
        freqs_rf = self._sync.pluto_freqs_rf
        freqs_enabled_rf = []
        if self.ui.CHECKBOX_FREQ_0.isChecked():
            freqs_enabled_rf.append(freqs_rf[0])
        if self.ui.CHECKBOX_FREQ_1.isChecked():
            freqs_enabled_rf.append(freqs_rf[1])
        if self.ui.CHECKBOX_FREQ_2.isChecked():
            freqs_enabled_rf.append(freqs_rf[2])
        if len(freqs_enabled_rf) == 0:
            return False
        self._sync.pluto_freqs_enabled_rf = freqs_enabled_rf

    def btn_run(self):
        self.ui.LABEL_TIMER.setText("0:0")
        self._sync.pluto_rft_abort = False
        if self.setup_freqs() is False:
            popup_message_box("error", "frequency setting error")
            return
        self._thread_pluto_engineer.set_gui_params({"sn": self.ui.LINE_SN.text()})
        self.ui.behavior("run")
        self.reset_beam_color()
        self.timer_start()
        self._thread_pluto_engineer.start()

    def worker_termination(self):
        self.timer_stop()
        self.ui.behavior("run_done")

    def worker_exception(self):
        popup_message_box("error", "performing exception")
        self.btn_abort()

    def btn_abort(self):
        self.timer_stop()
        self._sync.pluto_rft_abort = True
        self.ui.behavior("abort")
        if self._thread_pluto_engineer.isRunning():

            dialog = message_dialog("Abort", "Aborting...", "blue", self._form)
            # QtWidgets.QApplication.processEvents()
            self._thread_pluto_engineer.stop()
            self._thread_pluto_engineer.wait()
            dialog.close()
        self.ui.behavior("abort_done")

    def btn_restore(self):
        self.beam_list_engineer = []
        self.list_test = [0, 9, 12, 15, 18, 41, 47, 53, 59]
        self.ui.update_beam_btn(None)
        for beam_index in range(len(self.ui.beam_dict)):
            ui_item = self.ui.beam_dict[f'BTN_{beam_index + 1}']
            if beam_index in self.list_test:
                self.update_beam_state(ui_item, None, True)
                self.beam_list_engineer.append(f'BTN_{beam_index + 1}')
            else:
                self.update_beam_state(ui_item, None, False)

    def btn_clear(self):
        self.beam_list_engineer = [None] * 18

    def checkbox_loop(self):
        self._thread_pluto_engineer.b_loop = self.ui.CHECKBOX_LOOP.isChecked()

    def recive_password(self, _is_engineer):
        self._is_engineer_mode = _is_engineer

    def advance_beam_set(self, ui_beam):
        btn_obj_name = ui_beam['beam'].objectName()
        if self.check_set_beam(btn_obj_name):
            if ui_beam['state'] and self.beam_list_count < 9:
                self.beam_list_engineer.append(btn_obj_name)
                self.beam_list_count += 1
                self.ui.update_widget(None, None, ui_beam)
            elif ui_beam['state'] is False and btn_obj_name in self.beam_list_engineer:
                self.beam_list_engineer.remove(btn_obj_name)
                self.beam_list_count -= 1
                self.ui.update_widget(None, None, ui_beam)

    def check_set_beam(self, beam_obj):
        beam_index = list(self.ui.beam_dict).index(beam_obj)
        for config in self._test_config:
            if int(config["beam"]) == beam_index and config["switch_index"] != "":
                return True

    def set_test_list(self):
        self.list_test = []
        for i in range(len(self.beam_list_engineer)):
            index = list(self.ui.beam_dict).index(self.beam_list_engineer[i])
            self.list_test.append(index)

        self._action_config = [None] * 18
        action_index = 0
        for beam_index in self.list_test:
            for config in self._test_config:
                if beam_index == int(config["beam"]):
                    beam = config["beam"]
                    x = config["x_angle"]
                    y = config["y_angle"]
                    pol = config["pol"]
                    switch_index = config["switch_index"]
                    switch_port = config["switch_port"]
                    order = action_index
                    self._action_config[action_index] = {"instru":{"eirp_offset": self._EIRP_OFFSET}, "aim": {"beam": beam, "pol": pol}, "switch": {"index": switch_index, "port": switch_port}, "slide": {"x": x, "y": y}, "order": order}
                    action_index += 1     

    def updater_info(self, dict_data):
        self.ui.append_text_info(dict_data)
    
    def reset_beam_color(self):
        # style = "border : 2px solid green; border-radius : 15px; background-color : grey; color : #6D6E7E;"
        style = "border : 2px solid green; border-radius : 15px; background-color : #E6E6E6; color : #6D6E7E;"
        self.ui.update_widget_beam(None, style)

    def updater_premeasure(self, dict_data):
        style = "border : 2px solid green; border-radius : 15px; background-color : cyan; color : #6D6E7E;"
        self.ui.update_widget_beam(dict_data, style)
    
    def updater_postmeasure(self, dict_data):
        self.ui.append_result(dict_data)
        b_fail = 0
        if dict_data["pol"] == "h":
            b_fail = self.check_result_pass(dict_data)
        if b_fail == 0:    
            if dict_data["result"]["fail"] == 1:
                style = "border : 2px solid green; border-radius : 15px; background-color : red; color : #6D6E7E;"
            else:
                style = "border : 2px solid green; border-radius : 15px; background-color : lightgreen; color : #6D6E7E;"
        else:
            style = "border : 2px solid green; border-radius : 15px; background-color : red; color : #6D6E7E;"
        self.ui.update_widget_beam(dict_data, style)
    
    def check_result_pass(self, dict_data):
        b_fail = 0
        beam_index = int(dict_data["beam"])
        if self.ui.beam_dict[f'BTN_{beam_index}']["result"]["v"] == 1:
            b_fail = 1
        return b_fail

    def update_beam_state(self, ui_item, _is_engineer_mode = None, _is_default = None):
        if _is_engineer_mode is True and _is_default is None:
            ui_item['state'] = not ui_item['state']
        elif _is_engineer_mode is None and _is_default is True:
            ui_item['state'] = True
        elif _is_default is False:
            ui_item['state'] = False

    def threading_aim_connect(self):
        com = self.ui.LINE_AIM_COM.text()
        return self._pluto_engineer.aim_connect(com)
        
    def btn_aim_connect(self):
        dialog = message_dialog("COM port", "Connecting...", "#056FE2", self._form)
        # QtWidgets.QApplication.processEvents()

        self._aim_connected = False
        self.ui.BTN_AIM_CONNECT.setEnabled(False)
        self.ui.BTN_AIM_CONNECT.setText("Connecting...")
        self.ui.LINE_AIM_COM.setEnabled(False)
        self._aim_connected = self.threading_aim_connect()
        self.aim_connect_result(self._aim_connected)
        dialog.close()
        if self._aim_connected is False:
            popup_message_box("Error", "comport connecting error")
            return
        # fbs_freq_list = self._pluto_engineer.aim_save_fbs()
        # if "[0]:26.000000" in fbs_freq_list:
        #     pass
        # else:
        #     popup_message_box("Error", "freq list abnormal: {}".format(fbs_freq_list))
        #     self._aim_connected = False
        #     self._pluto_engineer.aim_disconnect()
        #     return
            
        self.ready_check()
        
    def btn_switch_connect_1(self):
        dialog = message_dialog("COM port", "Connecting...", "#056FE2", self._form)
        # QtWidgets.QApplication.processEvents()

        self.ui.BTN_SWITCH_CONNECT_1.setEnabled(False)
        self.ui.BTN_SWITCH_CONNECT_1.setText("Connecting...")
        self.ui.LINE_SWITCH_COM_1.setEnabled(False)
        com = self.ui.LINE_SWITCH_COM_1.text()
        switch_index = 1
        self._switch_connected_1 = self._pluto_engineer.switch_connect(switch_index, com)
        self.switch_connect_result(switch_index, self._switch_connected_1)
        dialog.close()
        if self._switch_connected_1 is False:
            popup_message_box("Error", "comport connecting error")
        self.ready_check()

    def btn_switch_connect_2(self):
        dialog = message_dialog("COM port", "Connecting...", "#056FE2", self._form)
        # QtWidgets.QApplication.processEvents()

        self.ui.BTN_SWITCH_CONNECT_2.setEnabled(False)
        self.ui.BTN_SWITCH_CONNECT_2.setText("Connecting...")
        self.ui.LINE_SWITCH_COM_2.setEnabled(False)
        com = self.ui.LINE_SWITCH_COM_2.text()
        switch_index = 2
        self._switch_connected_2 = self._pluto_engineer.switch_connect(switch_index, com)
        self.switch_connect_result(switch_index, self._switch_connected_2)
        dialog.close()
        if self._switch_connected_2 is False:
            popup_message_box("Error", "comport connecting error")
        self.ready_check()

    def btn_udc_connect(self):
        dialog = message_dialog("COM port", "Connecting...", "#056FE2", self._form)
        self.ui.BTN_UDC_CONNECT.setEnabled(False)
        self.ui.BTN_UDC_CONNECT.setText("Connecting...")
        self.ui.LINE_UDC_COM.setEnabled(False)
        com = self.ui.LINE_UDC_COM.text()
        self._udc_connected = self._pluto_engineer.udc_connect(com)
        self.udc_connect_result(self._udc_connected)
        dialog.close()
        if self._udc_connected is False:
            popup_message_box("Error", "comport connecting error")
        self.ready_check()

    def popup_message_box(self, title, message):
        msg = QtWidgets.QMessageBox()
        msg.setWindowTitle(title)
        msg.setText(message)
        msg.exec_()

    def aim_connect_result(self, bConnected):
        if bConnected is False:
            self.ui.update_widget_btn(self.ui.BTN_AIM_CONNECT, True, "Connect")
            self.ui.update_widget_line(self.ui.LINE_AIM_COM, True)
        else:
            self.ui.update_widget_btn(self.ui.BTN_AIM_CONNECT, False, "Connected")
            self.ui.update_widget_line(self.ui.LINE_AIM_COM, False)
            
    def switch_connect_result(self, switch_index, bConnected):
        if switch_index == 1:
            btn = self.ui.BTN_SWITCH_CONNECT_1
            line = self.ui.LINE_SWITCH_COM_1
        elif switch_index == 2:
            btn = self.ui.BTN_SWITCH_CONNECT_2
            line = self.ui.LINE_SWITCH_COM_2
        if bConnected is False:
            self.ui.update_widget_btn(btn, True, "Connect")
            self.ui.update_widget_line(line, True)
        else:
            self.ui.update_widget_btn(btn, False, "Connected")
            self.ui.update_widget_line(line, False)

    def udc_connect_result(self, bConnected):
        if bConnected is False:
            self.ui.update_widget_btn(self.ui.BTN_UDC_CONNECT, True, "Connect")
            self.ui.update_widget_line(self.ui.LINE_UDC_COM, True)
        else:
            self.ui.update_widget_btn(self.ui.BTN_UDC_CONNECT, False, "Connected")
            self.ui.update_widget_line(self.ui.LINE_UDC_COM, False)
    
    def ready_check(self):
        if self._aim_connected is True and self._switch_connected_1 is True and self._switch_connected_2 is True and self._udc_connected is True:
            self.ui.behavior("ready")

style_status_blue = "background-color : transparent; color : #056FE2"
style_status_orange = "background-color : transparent; color : orange"
style_status_lightgreen = "background-color : transparent; color : lightgreen"
style_status_lightblue = "background-color : transparent; color : lightblue"
style_status_red = "background-color : transparent; color : red"
style_status_lightgrey = "background-color : transparent; color : lightgrey"

class ui_manager(object):
    def __init__(self, form):
        self._logger = logger
        self._sync = ats_sync()
        self._is_engineer_mode = False
        self._form = form
        self.bmove = False
        self.setup_ui()
        
    def setup_ui(self):
        self.width = 1080
        self.height = 720
        self.font = QtGui.QFont()
        self.font.setFamily("Century Gothic")
        self.font.setBold(True)
        self.font.setItalic(False)
        self.font.setWeight(75)
        self.font.setPixelSize(14)
        self._form.setObjectName("Form")
        self._form.setFixedWidth(self.width)
        self._form.setFixedHeight(self.height)
        self._form.setStyleSheet("background-color : #E6E6E6;")
        icon_path = pather.gen_base_path("aethertek_icon.png")
        self._form.setWindowIcon(QtGui.QIcon(icon_path))
        Aethertek_fig_path = pather.gen_base_path("Aethertek.png")
        self.LABEL_FIG = QtWidgets.QLabel(self._form)
        self.LABEL_FIG.setGeometry(QtCore.QRect(720, 50, 200, 60))
        self.LABEL_FIG.setScaledContents(True)
        self.LABEL_FIG.setPixmap(QtGui.QPixmap(Aethertek_fig_path))

        self.font.setPixelSize(18)
        self.LABEL_BEAM_SET = QtWidgets.QLabel(self._form)
        self.LABEL_BEAM_SET.setGeometry(QtCore.QRect(50, 50, 200, 60)) 
        self.LABEL_BEAM_SET.setObjectName("LABEL_BEAM_SET")       
        self.LABEL_BEAM_SET.setFont(self.font)

        self.font.setPixelSize(16)
        self.LABEL_COMPORT_SETTING = QtWidgets.QLabel("Comport Setting", self._form)
        self.LABEL_COMPORT_SETTING.setGeometry(QtCore.QRect(650, 140, 180, 30)) 
        self.LABEL_COMPORT_SETTING.setObjectName("LABEL_COMPORT_SETTING")       
        self.LABEL_COMPORT_SETTING.setFont(self.font)

        self.LABEL_AIM_COM = QtWidgets.QLabel('AiM:', self._form)
        self.LABEL_AIM_COM.setGeometry(650, 180, 100, 40)
        self.LABEL_AIM_COM.setFont(self.font)
        self.LABEL_AIM_COM.setObjectName('LABEL_AIM_COM')
        self.LINE_AIM_COM = QtWidgets.QLineEdit('', self._form)
        self.LINE_AIM_COM.setGeometry(750, 180, 100, 40)
        self.LINE_AIM_COM.setObjectName("LINE_AIM_COM")
        self.LINE_AIM_COM.setValidator(QIntValidator())
        self.BTN_AIM_CONNECT = QtWidgets.QPushButton('Connect', self._form)
        self.BTN_AIM_CONNECT.setGeometry(860, 180, 120, 40)
        self.BTN_AIM_CONNECT.setFont(self.font)
        self.BTN_AIM_CONNECT.setObjectName("BTN_AIM_CONNECT")

        self.LABEL_SWITCH_COM_1 = QtWidgets.QLabel('Switch 1:', self._form)
        self.LABEL_SWITCH_COM_1.setGeometry(650, 230, 100, 40) 
        self.LABEL_SWITCH_COM_1.setFont(self.font)     
        self.LABEL_SWITCH_COM_1.setObjectName('LABEL_SWITCH_COM_1')
        self.LINE_SWITCH_COM_1 = QtWidgets.QLineEdit('', self._form)
        self.LINE_SWITCH_COM_1.setGeometry(750, 230, 100, 40)
        self.LINE_SWITCH_COM_1.setObjectName('LINE_SWITCH_COM_1')
        self.LINE_SWITCH_COM_1.setValidator(QIntValidator())
        self.BTN_SWITCH_CONNECT_1 = QtWidgets.QPushButton('Connect', self._form)
        self.BTN_SWITCH_CONNECT_1.setGeometry(860, 230, 120, 40)
        self.BTN_SWITCH_CONNECT_1.setFont(self.font)
        self.BTN_SWITCH_CONNECT_1.setObjectName('BTN_SWITCH_COM_1')

        self.LABEL_SWITCH_COM_2 = QtWidgets.QLabel('Switch 2:', self._form)
        self.LABEL_SWITCH_COM_2.setGeometry(650, 280, 100, 40) 
        self.LABEL_SWITCH_COM_2.setFont(self.font)     
        self.LABEL_SWITCH_COM_2.setObjectName('LABEL_SWITCH_COM_2')
        self.LINE_SWITCH_COM_2 = QtWidgets.QLineEdit('', self._form)
        self.LINE_SWITCH_COM_2.setGeometry(750, 280, 100, 40)
        self.LINE_SWITCH_COM_2.setObjectName('LINE_SWITCH_COM_2')
        self.LINE_SWITCH_COM_2.setValidator(QIntValidator())
        self.BTN_SWITCH_CONNECT_2 = QtWidgets.QPushButton('Connect', self._form)
        self.BTN_SWITCH_CONNECT_2.setGeometry(860, 280, 120, 40)
        self.BTN_SWITCH_CONNECT_2.setFont(self.font)
        self.BTN_SWITCH_CONNECT_2.setObjectName('BTN_SWITCH_COM_2')

        self.LABEL_UDC_COM = QtWidgets.QLabel('UDC:', self._form)
        self.LABEL_UDC_COM.setGeometry(650, 330, 100, 40) 
        self.LABEL_UDC_COM.setFont(self.font)     
        self.LABEL_UDC_COM.setObjectName('LABEL_UDC_COM')
        self.LINE_UDC_COM = QtWidgets.QLineEdit('', self._form)
        self.LINE_UDC_COM.setGeometry(750, 330, 100, 40)
        self.LINE_UDC_COM.setObjectName('LINE_UDC_COM')
        self.LINE_UDC_COM.setValidator(QIntValidator())
        self.BTN_UDC_CONNECT = QtWidgets.QPushButton('Connect', self._form)
        self.BTN_UDC_CONNECT.setGeometry(860, 330, 120, 40)
        self.BTN_UDC_CONNECT.setFont(self.font)
        self.BTN_UDC_CONNECT.setObjectName('BTN_UDC_COM')

        self.LABEL_SN = QtWidgets.QLabel('SN:', self._form)
        self.LABEL_SN.setGeometry(600, 640, 40, 40)
        self.LABEL_SN.setFont(self.font)
        self.LABEL_SN.setObjectName('LABEL_SN')
        self.LINE_SN = QtWidgets.QLineEdit('', self._form)
        self.LINE_SN.setGeometry(650, 640, 130, 40)
        self.LINE_SN.setObjectName("LINE_SN")
        self.LINE_SN.setText("000")
        self.LINE_SN.setFont(self.font)
        self.LABEL_SN.setStyleSheet("background-color : transparent; color : #6D6E71")
        self.LINE_SN.setStyleSheet('border: 1px solid; border-radius: 20px; border-color: #056FE2')
        

        self.BTN_RUN = QtWidgets.QPushButton(self._form)
        self.BTN_RUN.setGeometry(QtCore.QRect(810, 640, 100, 40))
        self.BTN_RUN.setFont(self.font)
        self.BTN_RUN.setObjectName("BTN_RUN")
        self.BTN_ABORT = QtWidgets.QPushButton(self._form)
        self.BTN_ABORT.setGeometry(QtCore.QRect(930, 640, 100, 40))
        self.BTN_ABORT.setFont(self.font)
        self.BTN_ABORT.setObjectName("BTN_ABORT") 

        self.BTN_ADV_SET = QtWidgets.QPushButton(self._form)
        self.BTN_ADV_SET.setGeometry(QtCore.QRect(30, 640, 100, 40))
        self.BTN_ADV_SET.setFont(self.font)
        self.BTN_ADV_SET.setObjectName("BTN_ADV_SET")
        self.BTN_ADV_SET.hide()

        self.BTN_CLEAR = QtWidgets.QPushButton(self._form)
        self.BTN_CLEAR.setGeometry(QtCore.QRect(520, 580, 100, 40))
        self.BTN_CLEAR.setFont(self.font)
        self.BTN_CLEAR.setObjectName("BTN_CLEAR")

        self.BTN_RESTORE = QtWidgets.QPushButton(self._form)
        self.BTN_RESTORE.setGeometry(QtCore.QRect(360, 640, 150, 40))
        self.BTN_RESTORE.setFont(self.font)
        self.BTN_RESTORE.setObjectName("BTN_RESTORE")
        
        self.CHECKBOX_LOOP = QtWidgets.QCheckBox(self._form)
        self.CHECKBOX_LOOP.setGeometry(QtCore.QRect(60, 580, 150, 40))
        self.CHECKBOX_LOOP.setFont(self.font)
        self.CHECKBOX_LOOP.setObjectName("CHECKBOX_LOOP")
        self.CHECKBOX_LOOP.setChecked(False)

        self.LABEL_MOTOR_SPEED = QtWidgets.QLabel(self._form)
        self.LABEL_MOTOR_SPEED.setGeometry(QtCore.QRect(120, 650, 100, 30))
        self.LABEL_MOTOR_SPEED.setFont(self.font)
        self.LABEL_MOTOR_SPEED.setObjectName("LABEL_MOTOR_SPEED")
        self.LABEL_MOTOR_SPEED_U = QtWidgets.QLabel(self._form)
        self.LABEL_MOTOR_SPEED_U.setGeometry(QtCore.QRect(310, 650, 100, 30))
        self.LABEL_MOTOR_SPEED_U.setFont(self.font)
        self.LABEL_MOTOR_SPEED_U.setObjectName("LABEL_MOTOR_SPEED_U")
        self.LINE_MOTOR_SPEED = QtWidgets.QLineEdit(self._form)
        self.LINE_MOTOR_SPEED.setGeometry(QtCore.QRect(230, 650, 70, 30))
        self.LINE_MOTOR_SPEED.setFont(self.font)
        self.LINE_MOTOR_SPEED.setObjectName("LINE_MOTOR_SPEED")
        self.LINE_MOTOR_SPEED.setValidator(QIntValidator())

        self.LABEL_BEAM_SET.setStyleSheet("border-left : 2px solid; border-color: #056FE2; padding-left : 5px; background-color : transparent; color : #056FE2")
        self.BTN_RUN.setStyleSheet('border: 2px; border-radius: 20px; background-color: #056FE2; color: white')
        self.BTN_ABORT.setStyleSheet('border: 2px; border-radius: 20px; background-color: #056FE2; color: white')
        self.BTN_ADV_SET.setStyleSheet('border: 2px; border-radius: 20px; background-color: #056FE2; color: white')
        self.BTN_CLEAR.setStyleSheet('border: 2px; border-radius: 20px; background-color: #056FE2; color: white')
        self.BTN_RESTORE.setStyleSheet('border: 2px; border-radius: 20px; background-color: #056FE2; color: white')
        self.LINE_MOTOR_SPEED.setStyleSheet("border: 2px solid; border-radius: 10px")
        self.LABEL_COMPORT_SETTING.setStyleSheet("border-left : 2px solid; border-color: #056FE2; padding-left : 5px; background-color : transparent; color : #056FE2")
        self.LABEL_AIM_COM.setStyleSheet("background-color : transparent; color : #6D6E71")
        self.LABEL_SWITCH_COM_1.setStyleSheet("background-color : transparent; color : #6D6E71")
        self.LABEL_SWITCH_COM_2.setStyleSheet("background-color : transparent; color : #6D6E71")
        self.LABEL_UDC_COM.setStyleSheet("background-color : transparent; color : #6D6E71")
        self.LINE_AIM_COM.setStyleSheet('border: 1px solid; border-radius: 20px; border-color: #056FE2')
        self.LINE_SWITCH_COM_1.setStyleSheet('border: 1px solid; border-radius: 20px; border-color: #056FE2')
        self.LINE_SWITCH_COM_2.setStyleSheet('border: 1px solid; border-radius: 20px; border-color: #056FE2')
        self.LINE_UDC_COM.setStyleSheet('border: 1px solid; border-radius: 20px; border-color: #056FE2')
        self.BTN_AIM_CONNECT.setStyleSheet('border: 2px; border-radius: 20px; background-color: #056FE2; color: white')
        self.BTN_SWITCH_CONNECT_1.setStyleSheet('border: 2px; border-radius: 20px; background-color: #056FE2; color: white')
        self.BTN_SWITCH_CONNECT_2.setStyleSheet('border: 2px; border-radius: 20px; background-color: #056FE2; color: white')
        self.BTN_UDC_CONNECT.setStyleSheet('border: 2px; border-radius: 20px; background-color: #056FE2; color: white')

        self.TEXT_INFO = QtWidgets.QTextEdit(self._form)
        self.TEXT_INFO.setGeometry(QtCore.QRect(630, 380, 400, 250))
        self.TEXT_INFO.setFont(self.font)
        self.TEXT_INFO.setObjectName("TEXT_INFO")
        self.TEXT_INFO.setReadOnly(True)
        self.TEXT_INFO.setStyleSheet("border: 2px; border-radius: 10px; background-color: palette(base)")
        
        self.CHECKBOX_FREQ_0 = QtWidgets.QCheckBox(self._form)
        self.CHECKBOX_FREQ_0.setGeometry(QtCore.QRect(50, 640, 150, 40))
        self.CHECKBOX_FREQ_0.setFont(self.font)
        self.CHECKBOX_FREQ_0.setChecked(False)
        self.CHECKBOX_FREQ_0.setText(self._sync.pluto_freqs_rf[0])

        self.CHECKBOX_FREQ_1 = QtWidgets.QCheckBox(self._form)
        self.CHECKBOX_FREQ_1.setGeometry(QtCore.QRect(210, 640, 150, 40))
        self.CHECKBOX_FREQ_1.setFont(self.font)
        self.CHECKBOX_FREQ_1.setChecked(True)
        self.CHECKBOX_FREQ_1.setEnabled(False)
        self.CHECKBOX_FREQ_1.setText(self._sync.pluto_freqs_rf[1])

        self.CHECKBOX_FREQ_2 = QtWidgets.QCheckBox(self._form)
        self.CHECKBOX_FREQ_2.setGeometry(QtCore.QRect(370, 640, 150, 40))
        self.CHECKBOX_FREQ_2.setFont(self.font)
        self.CHECKBOX_FREQ_2.setChecked(False)
        self.CHECKBOX_FREQ_2.setText(self._sync.pluto_freqs_rf[2])

        self.LABEL_TIMER = QtWidgets.QLabel("0:0", self._form)
        self.LABEL_TIMER.setGeometry(520, 110, 100, 40)
        self.LABEL_TIMER.setFont(self.font)
        self.LABEL_TIMER.setStyleSheet("background-color : transparent; color : #6D6E71")
        
        
        self.status_font = QtGui.QFont()
        self.status_font.setFamily("Century Gothic")
        self.status_font.setBold(True)
        self.status_font.setItalic(False)
        self.status_font.setWeight(75)
        self.status_font.setPixelSize(64)
        

        self.LABEL_STATUS = QtWidgets.QLabel("", self._form)
        self.LABEL_STATUS.setGeometry(400, 30, 280, 80)
        self.LABEL_STATUS.setFont(self.status_font)
        self.LABEL_STATUS.setAlignment(Qt.AlignCenter)
        self.LABEL_STATUS.setStyleSheet("background-color : transparent; color : #6D6E71")

        self.CHECKBOX_LOGSEQ = QtWidgets.QCheckBox(self._form)
        self.CHECKBOX_LOGSEQ.setGeometry(QtCore.QRect(800, 680, 140, 40))
        self.CHECKBOX_LOGSEQ.setFont(self.font)
        self.CHECKBOX_LOGSEQ.setObjectName("CHECKBOX_LOGSEQ")
        self.CHECKBOX_LOGSEQ.setChecked(False)
        self.CHECKBOX_LOGSEQ.setText("Enable Log")

        self.set_text()
        self.set_btn_beam()
        self._update_widget_adv(self._is_engineer_mode)
        self.behavior("init")

    def set_text(self):
        self._form.setWindowTitle("Pluto")
        self.LABEL_BEAM_SET.setText('CONFORMANCE\r\nTEST')
        self.BTN_RUN.setText("Run")
        self.BTN_ABORT.setText("Abort")
        self.BTN_ADV_SET.setText("Advance")
        self.BTN_RESTORE.setText("Back to default")
        self.CHECKBOX_LOOP.setText("Loop")
        self.BTN_CLEAR.setText("Clear")
        self.LABEL_MOTOR_SPEED.setText("Slide Speed:")
        self.LABEL_MOTOR_SPEED_U.setText("º /s")

    def update_label_position(self, posi_x, posi_y, b_move):
        self.bmove = b_move
        self.LABLE_AXIS1_POS.setText("Axis 1: {}".format(posi_x))
        self.LABLE_AXIS2_POS.setText("Axis 2: {}".format(posi_y))
        self.BTN_MOTOR_SET.setEnabled(self.bmove)

    def set_btn_beam(self):
        self.beam_dict = {}
        self._add_beam_btn(0, 0, 0)
        num_points_list = [8, 12, 20, 24]
        radius = 60
        sum = 0
        for j in range(len(num_points_list)):
            radius = 60 * (1+j)
            if j > 0:
                sum = num_points_list[j -1] + sum
            if j == len(num_points_list):
                sum = 0
    
            for i in range(num_points_list[j]):
                angle = math.radians(i * (360 / num_points_list[j]) - 90)
                x = radius * math.cos(angle)
                y = radius * math.sin(angle)
                self._add_beam_btn( i + sum +1, x, y)

    def _add_beam_btn(self, beam_index, x_dist, y_dist):        
        btn_1_site = [300, 310]
        style_beam = "border : 2px solid green; border-radius : 15px; background-color : #E6E6E6; color : #6D6E7E;"
        beam_btn = QtWidgets.QPushButton(self._form)
        beam_btn.setGeometry(QtCore.QRect(int(btn_1_site[0] + x_dist), int(btn_1_site[1] + y_dist), 40, 40))
        beam_btn.setFont(self.font)
        beam_btn.setObjectName(f'BTN_{beam_index+1}')
        beam_btn.setText(f'{beam_index + 1}')
        beam_btn.setStyleSheet(style_beam)
        self.beam_dict[f'BTN_{beam_index+1}'] = {'beam': beam_btn, 'state': False, 'result':{'v': None, 'h': None}}
        self.update_beam_btn(beam_index)

    def update_beam_btn(self, beam_index = None):
        beam_index_test = [0, 9, 12, 15, 18, 41, 47, 53, 59]
        if beam_index is not None:
            if beam_index not in beam_index_test:
                self.beam_dict[f'BTN_{beam_index + 1}']['beam'].hide()  
        if beam_index is None:
            for i in range(len(self.beam_dict)):
                self.beam_dict[f'BTN_{i + 1}']["beam"].setStyleSheet("border : 2px solid green; border-radius : 15px; background-color : #E6E6E6; color : #6D6E7E;")
                if i in beam_index_test:
                    self.beam_dict[f'BTN_{i + 1}']["beam"].show()
                else:
                    self.beam_dict[f'BTN_{i + 1}']["beam"].hide()
    
    def _update_widget_adv(self, bEngineer):
        self.LABEL_MOTOR_SPEED.hide()
        self.LABEL_MOTOR_SPEED_U.hide()
        self.LINE_MOTOR_SPEED.hide()
        if bEngineer:
            self.BTN_CLEAR.show()
            self.BTN_RESTORE.show()
            self.CHECKBOX_LOOP.show()
        else:
            self.BTN_CLEAR.hide()
            self.BTN_RESTORE.hide()
            self.CHECKBOX_LOOP.hide()

    def update_widget(self, bEngineer = None, beam_list = None, ui_item = None):
        if bEngineer is not None and beam_list is not None:
            if bEngineer:
                text = 'Set'
                self._update_widget_adv(bEngineer)
                for beam_index in range(len(self.beam_dict)):
                    self.beam_dict[f'BTN_{beam_index + 1}']['beam'].show()
            else:
                text = 'Advance'
                self._update_widget_adv(bEngineer)
                for beam_index in range(len(self.beam_dict)):
                    self.beam_dict[f'BTN_{beam_index + 1}']['beam'].hide()
                for i in range(len(beam_list)):
                    self.beam_dict[beam_list[i]]['beam'].show()
            self.BTN_ADV_SET.setText(text)
        if ui_item is not None:
            if ui_item['state']: 
                style = "border : 2px solid green; border-radius : 15px; background-color : #FEC20C; color : #6D6E7E;"
            else:
                style = "border : 2px solid green; border-radius : 15px; background-color : #E6E6E6; color : #6D6E7E;"
            ui_item['beam'].setStyleSheet(style)

    def update_widget_beam(self, dict_data = None, style = None):
        if dict_data is None:
            for i in range(len(self.beam_dict)):
                self.beam_dict[f'BTN_{i + 1}']["beam"].setStyleSheet(style)
        else:
            beam_index = int(dict_data["beam"])
            self.beam_dict[f'BTN_{beam_index}']["beam"].setStyleSheet(style)     

    def update_widget_btn(self, item = None, bEnable = None, text = None):
        if bEnable is not None:
            try:
                item.setEnabled(bEnable)
            except:
                self._logger.seq("[exception] setEnabled: item={}, bEnable={}".format(item, bEnable))
        if bEnable is False:
            try:
                item.setStyleSheet('border: 1px solid; border-color: #056FE2; border-radius: 20px; background-color: #D7F0FF; color: #056FE2')
            except:
                self._logger.seq("[exception] setStyleSheet: item={}, bEnable={}".format(item, bEnable))
        if bEnable is True:
            try:
                item.setStyleSheet('border: 2px; border-radius: 20px; background-color: #056FE2; color: white')
            except:
                self._logger.seq("[exception] setStyleSheet: item={}, bEnable={}".format(item, bEnable))
        if text is not None:
            try: 
                item.setText(text)
            except:
                self._logger.seq("[exception] setStyleSheet: item={}, text={}".format(item, text))

    def update_widget_line(self, item = None, bEnable = None):
        if bEnable is not None:
            try:
                item.setEnabled(bEnable)
            except:
                self._logger.seq("[exception] setEnabled: item={}, bEnable={}".format(item, bEnable))
        if bEnable is False:
            try: 
                item.setStyleSheet('border: 1px solid; border-color: #056FE2; border-radius: 20px; background-color: #D7F0FF; color: #056FE2')
            except:
                self._logger.seq("[exception] setStyleSheet: item={}, bEnable={}".format(item, bEnable))
        if bEnable is True:
            try: 
                item.setStyleSheet('border: 1px solid; border-radius: 20px; border-color: #056FE2')
            except:
                self._logger.seq("[exception] setStyleSheet: item={}, bEnable={}".format(item, bEnable))

    def advance_connect_result(self, b_adv):
        if b_adv is True:
            self.update_widget_btn(self.BTN_RUN, False)
            self.update_widget_btn(self.BTN_ABORT, False)
        if b_adv is False:
            self.update_widget_btn(self.BTN_RUN, True)
    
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
            self.update_widget_btn(self.BTN_ABORT, True)
            self.update_widget_btn(self.BTN_RUN, False)
            self.update_widget_btn(self.BTN_ADV_SET, False)
            self.TEXT_INFO.clear()
            self.update_widget(self.LABEL_STATUS, style=style_status_blue, text="Running")
        elif scenario == "run_done":
            self.update_widget_btn(self.BTN_ABORT, False)
            self.update_widget_btn(self.BTN_RUN, True)
            self.update_widget_btn(self.BTN_ADV_SET, True)
            if self._sync.pluto_rft_abort is True:
                pass
            elif self._sync.pluto_rft_pass is True:
                self.update_widget(self.LABEL_STATUS, style=style_status_lightgreen, text="PASS")
            elif self._sync.pluto_rft_pass is False:
                self.update_widget(self.LABEL_STATUS, style=style_status_red, text="FAIL")
        elif scenario == "ready":
            self.update_widget_btn(self.BTN_ABORT, False)
            self.update_widget_btn(self.BTN_RUN, True)
            self.update_widget_btn(self.BTN_ADV_SET, True)
            self.update_widget(self.LABEL_STATUS, style=style_status_lightblue, text="Ready")
        elif scenario == "init":
            self.update_widget_btn(self.BTN_ABORT, False)
            self.update_widget_btn(self.BTN_RUN, False)
            self.update_widget_btn(self.BTN_ADV_SET, False)
            self.update_widget(self.LABEL_STATUS, style=style_status_lightgrey, text="Offline")
        elif scenario == "abort":
            self.update_widget_btn(self.BTN_ABORT, False)
            self.update_widget_btn(self.BTN_RUN, False)
            self.update_widget_btn(self.BTN_ADV_SET, False)
            self.update_widget(self.LABEL_STATUS, style=style_status_orange, text="Aborting")
        elif scenario == "abort_done":
            self.update_widget_btn(self.BTN_ABORT, False)
            self.update_widget_btn(self.BTN_RUN, True)
            self.update_widget_btn(self.BTN_ADV_SET, True)
            self.update_widget(self.LABEL_STATUS, style=style_status_orange, text="Abort")
    
    def append_text_info(self, dict_data):
        contents = f'Beam: {dict_data["beam"]}\nPol: {dict_data["pol"]}\nPos x: {dict_data["pos_x"]}\nPos y: {dict_data["pos_y"]}\nResults:\n'
        for direction in ["tx", "rx"]:
            contents = contents + direction.upper() + "\n"
            for k, v in dict_data["result"]["value"][direction].items():
                contents = contents + "freq:" + k + ",    "
                if direction == "tx":
                    contents = contents + "eirp: " + "{:.2f}".format(v["eirp"]) + ",    "
                    contents = contents + "evm: " + "{:.2f}".format(v["evm"])
                else:
                    contents = contents + "gain: " + "{:.2f}".format(v["gain"])
                contents = contents + "\n"
        self.TEXT_INFO.append(contents)

    def append_result(self, dict_data):
        beam_index = int(dict_data["beam"])
        if dict_data["pol"] == "v":
            self.beam_dict[f'BTN_{beam_index}']["result"]["v"] = dict_data["result"]["fail"]
        if dict_data["pol"] == "h":
            self.beam_dict[f'BTN_{beam_index}']["result"]["h"] = dict_data["result"]["fail"]
