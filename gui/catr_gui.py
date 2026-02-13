import os
import sys
import csv
import datetime
import time
from PyQt5 import QtWidgets, QtGui, QtCore
from PyQt5.QtCore import QTimer, QThread, pyqtSignal, Qt
from PyQt5.QtGui import QIntValidator, QDoubleValidator
from PyQt5.QtWidgets import QApplication, QMainWindow, QTabWidget, QWidget, QFileDialog

from tool.logger import logger
from tool.pather import pather

from gui.gui_template import message_dialog, open_file_dialog, popup_message_box

from logic.ats_sync import ats_sync
from logic.catr_core import catr_core
from logic.catr_core_dummy import catr_core_dummy
from config.ats_params_catr import ats_params_catr


EIRP_BEAM_SCAN_CONFIG = [
            {"azim":"-180", "elev":"-60", "beam":"54"},
            {"azim":"-180", "elev":"-45", "beam":"32"},
            {"azim":"-180", "elev":"-30", "beam":"16"},
            {"azim":"-180", "elev":"-15", "beam":"6"},
            {"azim":"-180", "elev":"0", "beam":"1"},
            {"azim":"-180", "elev":"15", "beam":"2"},
            {"azim":"-180", "elev":"30", "beam":"10"},
            {"azim":"-180", "elev":"45", "beam":"22"},
            {"azim":"-180", "elev":"60", "beam":"42"},
            {"azim":"-90", "elev":"-60", "beam":"60"},
            {"azim":"-90", "elev":"-45", "beam":"37"},
            {"azim":"-90", "elev":"-30", "beam":"19"},
            {"azim":"-90", "elev":"-15", "beam":"8"},
            {"azim":"-90", "elev":"0", "beam":"1"},
            {"azim":"-90", "elev":"15", "beam":"4"},
            {"azim":"-90", "elev":"30", "beam":"13"},
            {"azim":"-90", "elev":"45", "beam":"27"},
            {"azim":"-90", "elev":"60", "beam":"48"},
        ]

POL_CONFIG = [
    {"dut": "dut_v", "osp": "osp_v"},
    {"dut": "dut_v", "osp": "osp_h"},
    {"dut": "dut_h", "osp": "osp_h"},
    {"dut": "dut_h", "osp": "osp_v"},
]

class catr_worker(QThread):
    def __init__(self, catr_core):
        super().__init__()
        self._logger = logger
        self._sync = ats_sync()
        self._params = ats_params_catr()
        self._catr_core = catr_core

    update_signal_info = pyqtSignal(str)
    update_signal_finish = pyqtSignal(str)

    def abort_check(self):
        return self._sync.catr_abort

    def run(self):
        self.update_signal_info.emit("Testing Start")

        params = {}
        self._params.freq_dut = 0
        if self._params.product.lower() == "gelato":
            params["freq_dut"] = self._params.freq_dut = 26
            params["lo"] = self._params.lo
            params["side"] = self._params.side
        elif self._params.product.lower() == "gelato (hoya)":
            params["freq_dut"] = self._params.freq_dut = 26
            params["lo"] = self._params.lo
        elif self._params.product.lower() == "unicorn":
            params["lo"] = self._params.lo
            params["band"] = self._params.nvm_band
            params["side"] = self._params.side
            params["lo_double"] = self._params.lo_double
            params["common_port"] = self._params.common_port
            params["mode"] = self._params.mode
        elif self._params.product.lower() == "iris" or self._params.product.lower() == "iris (hoya)":
            self._params.freq_dut = 28

        POL_CONFIG = self._catr_core.set_pol_config()

        self.update_signal_info.emit("CATR Init including AIM Warm Up")
        
        if self._catr_core.catr_initiate(params) == False:
            self._sync.catr_pass = False
            self.update_signal_info.emit("CATR init fail, EVM is out of range")
            self.update_signal_finish.emit("run_done")
            return

        for bw in self._params.bandwidth:
            for freq in self._params.bw_rf_map[bw]:
                if 'v' in self._params.pol:
                    info = "SG Amplitude DUT-V, BW: {}, Freq: {}, SG: {}".format(bw, freq, self._params.amp_sg_v[bw][freq])
                if 'h' in self._params.pol:
                    info = "SG Amplitude DUT-H, BW: {}, Freq: {}, SG: {}".format(bw, freq, self._params.amp_sg_h[bw][freq])
                self.update_signal_info.emit(info)
        self.update_signal_info.emit("CATR Init Complete")

        for test_item in self._params.test_items:
            if test_item["checkbox"].isChecked() == False or self.abort_check() is True:
                continue
            self.update_signal_info.emit("{} Start".format(test_item["description"]))
            if test_item["description"] == "Radiated transmit power (beam scan)":
                for bw in self._params.bandwidth:
                    self.update_signal_info.emit("bandwidth={} start".format(bw))
                    config_waveform = {}
                    config_waveform["bandwidth"] = str(bw) + "M"
                    config_waveform["test_model"] = "TM1.1"
                
                    csv_list = [["Frequency", "dut_v", "dut_h", "Side", "LO", "IF"]]
                    freq_colname = []
                    for freq in self._params.bw_rf_map[bw]:
                        rtn_config_info = self._catr_core.get_config_info(freq)
                        if 'v' in self._params.pol and 'h' in self._params.pol:
                            amp_sg_v = self._params.amp_sg_v[bw][freq]
                            amp_sg_h = self._params.amp_sg_h[bw][freq]
                            list_amp = ["{}GHz".format(freq), amp_sg_v, amp_sg_h, rtn_config_info[0], rtn_config_info[1], rtn_config_info[2]]
                            self.update_signal_info.emit("tune power freq={}, amp_v={}, amp_h={}".format(freq, amp_sg_v, amp_sg_h))
                        elif 'v' in self._params.pol:
                            amp_sg_v = self._params.amp_sg_v[bw][freq]
                            list_amp = ["{}GHz".format(freq), amp_sg_v, "", rtn_config_info[0], rtn_config_info[1], rtn_config_info[2]]
                            self.update_signal_info.emit("tune power freq={}, amp_v={}".format(freq, amp_sg_v))
                        elif 'h' in self._params.pol:
                            amp_sg_h = self._params.amp_sg_h[bw][freq]
                            list_amp = ["{}GHz".format(freq), "", amp_sg_h, rtn_config_info[0], rtn_config_info[1], rtn_config_info[2]]
                            self.update_signal_info.emit("tune power freq={}, amp_h={}".format(freq, amp_sg_h))
                        freq_colname.append("{}GHz EVM".format(freq))
                        freq_colname.append("{}GHz Power".format(freq))
                        csv_list.append(list_amp)
                    csv_colname = ["BW", "Beam", "DUT", "OSP", "Azimuth", "Elevation"]
                    csv_colname.extend(freq_colname)
                    csv_list.append(csv_colname)
                    
                    csv_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
                    csv_title = "SN{}_FR2_{}_{}_120k_EIRP_beam_scan".format(self._params.sn, config_waveform["bandwidth"], config_waveform["test_model"])
                    filename_sg = self._catr_core.set_recall_file_sg(config_waveform["bandwidth"], config_waveform["test_model"])
                    filename_sa = "FR2_{}_{}_120k".format(config_waveform["bandwidth"], config_waveform["test_model"])
                    self.update_signal_info.emit("sg config={}".format(filename_sg))
                    self.update_signal_info.emit("sa config={}".format(filename_sa))
                    self._catr_core.instrument_init(filename_sg, filename_sa)

                    params = {}
                    params["freq_dut"] = self._params.freq_dut
                    for beam_config in EIRP_BEAM_SCAN_CONFIG:
                        params["azim"] = beam_config["azim"]
                        params["elev"] = beam_config["elev"]
                        params["beam"] = beam_config["beam"]
                        if self.abort_check() is True:
                            break
                        self._catr_core.eirp_beam_pos(params)
                        if params["azim"] == "-180":
                            dut1 = "dut_v"
                            osp1 = "osp_v"
                            dut2 = "dut_h"
                            osp2 = "osp_h"
                        elif params["azim"] == "-90":
                            dut1 = "dut_v"
                            osp1 = "osp_h"
                            dut2 = "dut_h"
                            osp2 = "osp_v"
                        list_rtn1 = [config_waveform["bandwidth"], params["beam"], dut1, osp1, params["azim"], params["elev"]]
                        list_rtn2 = [config_waveform["bandwidth"], params["beam"], dut2, osp2, params["azim"], params["elev"]]
                        for freq in self._params.bw_rf_map[bw]:
                            if self.abort_check() is True:
                                break
                            self.update_signal_info.emit("measurment start: bw={}, freq={}, azim={}, elev={}, beam={}".format(bw, freq, params["azim"], params["elev"], params["beam"]))
                            params["freq_sa"] = freq
                            params["freq_sg"] = self._catr_core.calc_sg_freq(freq)

                            if 'v' in self._params.pol and 'h' in self._params.pol:
                                params["amp_sg_v"] = self._params.amp_sg_v[bw][freq]
                                params["amp_sg_h"] = self._params.amp_sg_h[bw][freq]
                                params["loss_v"] = self._params.rf_compensation[config_waveform["bandwidth"]][freq]["v"]
                                params["loss_h"] = self._params.rf_compensation[config_waveform["bandwidth"]][freq]["h"]
                                rtn = self._catr_core.eirp_beam_measure(params)
                                self.update_signal_info.emit("measurment results: v={}, h={}".format(rtn[0], rtn[2]))
                                list_rtn1.append(rtn[0])
                                list_rtn1.append(rtn[1])
                                list_rtn2.append(rtn[2])
                                list_rtn2.append(rtn[3])
                            elif 'v' in self._params.pol:
                                params["amp_sg_v"] = self._params.amp_sg_v[bw][freq]
                                params["loss_v"] = self._params.rf_compensation[config_waveform["bandwidth"]][freq]["v"]
                                params["loss_h"] = self._params.rf_compensation[config_waveform["bandwidth"]][freq]["h"]
                                rtn = self._catr_core.eirp_beam_measure(params)
                                self.update_signal_info.emit("measurment results: v={}".format(rtn[0]))
                                list_rtn1.append(rtn[0])
                                list_rtn1.append(rtn[1])
                            elif 'h' in self._params.pol:
                                params["amp_sg_h"] = self._params.amp_sg_h[bw][freq]
                                params["loss_v"] = self._params.rf_compensation[config_waveform["bandwidth"]][freq]["v"]
                                params["loss_h"] = self._params.rf_compensation[config_waveform["bandwidth"]][freq]["h"]
                                rtn = self._catr_core.eirp_beam_measure(params)
                                self.update_signal_info.emit("measurment results: v={}, h={}".format(rtn[0], rtn[1]))
                                list_rtn2.append(rtn[0])
                                list_rtn2.append(rtn[1])
                        if 'v' in self._params.pol:
                            csv_list.append(list_rtn1)
                        if 'h' in self._params.pol:
                            csv_list.append(list_rtn2)
                    self.update_signal_info.emit("bandwidth={} end".format(bw))    
                    self._logger.csv(csv_title, csv_time, csv_list)

            elif test_item["description"] == "OTA total power dynamic range":
                for bw in self._params.bandwidth:
                    self.update_signal_info.emit("bandwidth={} start".format(bw))
                    config_waveform = {}
                    config_waveform["bandwidth"] = str(bw) + "M"
                    config_waveform["test_model"] = ["TM3.1", "TM2"]
                    csv_list = [["Frequency", "dut_v", "dut_h", "Side", "LO", "IF"]]
                    freq_colname = []
                    for freq in self._params.bw_rf_map[bw]:
                        rtn_config_info = self._catr_core.get_config_info(freq)
                        if 'v' in self._params.pol and 'h' in self._params.pol:
                            amp_sg_v = self._params.amp_sg_v[bw][freq]
                            amp_sg_h = self._params.amp_sg_h[bw][freq]
                            list_amp = ["{}GHz".format(freq), amp_sg_v, amp_sg_h, rtn_config_info[0], rtn_config_info[1], rtn_config_info[2]]
                        elif 'v' in self._params.pol:
                            amp_sg_v = self._params.amp_sg_v[bw][freq]
                            list_amp = ["{}GHz".format(freq), amp_sg_v, "", rtn_config_info[0], rtn_config_info[1], rtn_config_info[2]]
                        elif 'h' in self._params.pol:
                            amp_sg_h = self._params.amp_sg_h[bw][freq]
                            list_amp = ["{}GHz".format(freq), "", amp_sg_h, rtn_config_info[0], rtn_config_info[1], rtn_config_info[2]]
                        freq_colname.append("{}GHz Power".format(freq))
                        csv_list.append(list_amp)
                    csv_colname = ["BW", "DUT", "OSP", ]
                    csv_colname.extend(freq_colname)
                    csv_list.append(csv_colname)
                    
                    csv_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
                    csv_title = "SN{}_FR2_{}_{}_120k_OTA_total_power_dynamic_range".format(self._params.sn, config_waveform["bandwidth"], config_waveform["test_model"][0])
                    self._catr_core.reset_catr_pos()

                    for pol_config in POL_CONFIG:
                        dut = pol_config["dut"]
                        osp = pol_config["osp"]
                        
                        if (dut == "dut_v" and osp == "osp_v") or (dut == "dut_h" and osp == "osp_h"):
                            list_rtn = [config_waveform["bandwidth"], dut, osp, ]
                            self._catr_core.set_pol(dut, osp)

                            for freq in self._params.bw_rf_map[bw]:
                                if self.abort_check() is True:
                                    break
                                if dut == "dut_v":
                                    amp = self._params.amp_sg_v[bw][freq]
                                else:
                                    amp = self._params.amp_sg_h[bw][freq]

                                self.update_signal_info.emit("measurment start: bw={}, freq={}, dut={}, osp={}, amp={}".format(bw, freq, dut, osp, amp))
                                
                                freq_sg = self._catr_core.calc_sg_freq(freq)
                                freq_sa = freq
                                cp_diff = self._catr_core.channel_pwr_diff(config_waveform, amp, freq_sg, freq_sa)
                                self.update_signal_info.emit("measurement results: channel power diff={}".format(cp_diff))
                                list_rtn.append(cp_diff)
                            if self.abort_check() is True:
                                break
                            csv_list.append(list_rtn)
                    if self.abort_check() is True:
                        break    
                    self.update_signal_info.emit("bandwidth={} end".format(bw))   
                    self._logger.csv(csv_title, csv_time, csv_list)

            elif test_item["description"] == "OTA base station output power":
                for bw in self._params.bandwidth:
                    self.update_signal_info.emit("bandwidth={} start".format(bw))
                    config_waveform = {}
                    config_waveform["bandwidth"] = str(bw) + "M"
                    config_waveform["test_model"] = "TM1.1"
                    csv_list = [["Frequency", "dut_v", "dut_h", "Side", "LO", "IF"]]

                    params = {}
                    params["bandwidth"] = bw
                    params["test_item"] = test_item["description"]

                    for freq in self._params.bw_rf_map[bw]:
                        rtn_config_info = self._catr_core.get_config_info(freq)
                        if 'v' in self._params.pol and 'h' in self._params.pol:
                            amp_sg_v = self._params.amp_sg_v[bw][freq]
                            amp_sg_h = self._params.amp_sg_h[bw][freq]
                            list_amp = ["{}GHz".format(freq), amp_sg_v, amp_sg_h, rtn_config_info[0], rtn_config_info[1], rtn_config_info[2]]
                        elif 'v' in self._params.pol:
                            amp_sg_v = self._params.amp_sg_v[bw][freq]
                            list_amp = ["{}GHz".format(freq), amp_sg_v, "", rtn_config_info[0], rtn_config_info[1], rtn_config_info[2]]
                        elif 'h' in self._params.pol:
                            amp_sg_h = self._params.amp_sg_h[bw][freq]
                            list_amp = ["{}GHz".format(freq), "", amp_sg_h, rtn_config_info[0], rtn_config_info[1], rtn_config_info[2]]
                        csv_list.append(list_amp)
                    
                    filename_sg = self._catr_core.set_recall_file_sg(config_waveform["bandwidth"], config_waveform["test_model"])
                    filename_sa = "ChanPwr_{}_{}".format(config_waveform["bandwidth"], config_waveform["test_model"])
                    self.update_signal_info.emit("sg config={}".format(filename_sg))
                    self.update_signal_info.emit("sa config={}".format(filename_sa))
                    self._catr_core.instrument_init(filename_sg, filename_sa)
                    
                    list_result_trp = []

                    for pol_index in range(len(POL_CONFIG)):
                        if self.abort_check() is True:
                            break
                        pol_config = POL_CONFIG[pol_index]
                        dut = pol_config["dut"]
                        osp = pol_config["osp"]
                        params["dut"] = dut
                        params["osp"] = osp
                        csv_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
                        csv_title = "SN{}_FR2_{}_{}_{}_{}_120k_base_station_output_power".format(self._params.sn, config_waveform["bandwidth"], config_waveform["test_model"], dut, osp)
                        csv_list_by_pol = []

                        self._catr_core.set_pol(dut, osp)
                        self._catr_core.reset_catr_pos()
                        base_station_power_array = self._catr_core.trp_power_measure(params)
                        if self.abort_check() is True:
                            break

                        rtn_list_calc_trp = self._catr_core.calc_power(bw, base_station_power_array)
                        if self.abort_check() is True:
                            break

                        csv_list_by_pol.extend(csv_list)
                        csv_list_by_pol.extend(base_station_power_array)
                        csv_list_by_pol.extend(rtn_list_calc_trp)

                        self._logger.csv(csv_title, csv_time, csv_list_by_pol)
                        
                        list_result_trp.append({"config": pol_config})
                        list_result_trp[pol_index]["power"] = {str(pair[0]) : str(pair[1]) for pair in rtn_list_calc_trp}
                    if self.abort_check() is True:
                        break
                    
                    rtn_summary_trp = self._catr_core.calc_power_result(bw, list_result_trp)
                    if self.abort_check() is True:
                        break
                    csv_list.extend(rtn_summary_trp)

                    csv_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
                    csv_title = "SN{}_FR2_{}_{}_summary_base_station_output_power".format(self._params.sn, config_waveform["bandwidth"], config_waveform["test_model"])
                    self.update_signal_info.emit("bandwidth={} end".format(bw))
                    self._logger.csv(csv_title, csv_time, csv_list)

            elif test_item["description"] == "Radiated transmit power":
                for bw in self._params.bandwidth:
                    self.update_signal_info.emit("bandwidth={} start".format(bw))
                    config_waveform = {}
                    config_waveform["bandwidth"] = str(bw) + "M"
                    config_waveform["test_model"] = "TM1.1"

                    csv_list = [["Frequency", "dut_v", "dut_h", "Side", "LO", "IF"]]
                    freq_colname = []
                    for freq in self._params.bw_rf_map[bw]:
                        rtn_config_info = self._catr_core.get_config_info(freq)
                        if 'v' in self._params.pol and 'h' in self._params.pol:
                            amp_sg_v = self._params.amp_sg_v[bw][freq]
                            amp_sg_h = self._params.amp_sg_h[bw][freq]
                            list_amp = ["{}GHz".format(freq), amp_sg_v, amp_sg_h, rtn_config_info[0], rtn_config_info[1], rtn_config_info[2]]
                        elif 'v' in self._params.pol:
                            amp_sg_v = self._params.amp_sg_v[bw][freq]
                            list_amp = ["{}GHz".format(freq), amp_sg_v, "", rtn_config_info[0], rtn_config_info[1], rtn_config_info[2]]
                        elif 'h' in self._params.pol:
                            amp_sg_h = self._params.amp_sg_h[bw][freq]
                            list_amp = ["{}GHz".format(freq), "", amp_sg_h, rtn_config_info[0], rtn_config_info[1], rtn_config_info[2]]
                        freq_colname.append("{}GHz Power".format(freq))
                        csv_list.append(list_amp)
                    csv_colname = ["BW", "DUT", "OSP", ]
                    csv_colname.extend(freq_colname)
                    csv_list.append(csv_colname)

                    csv_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
                    csv_title = "SN{}_FR2_{}_{}_120k_radiated_transmit_power".format(self._params.sn, config_waveform["bandwidth"], config_waveform["test_model"])
                    filename_sg = self._catr_core.set_recall_file_sg(config_waveform["bandwidth"], config_waveform["test_model"])
                    filename_sa = "ChanPwr_{}_{}".format(config_waveform["bandwidth"], config_waveform["test_model"])
                    self.update_signal_info.emit("sg config={}".format(filename_sg))
                    self.update_signal_info.emit("sa config={}".format(filename_sa))
                    self._catr_core.instrument_init(filename_sg, filename_sa)
                    self._catr_core.reset_catr_pos()
                    list_transmit_power = []

                    for pol_index in range(len(POL_CONFIG)):
                        pol_config = POL_CONFIG[pol_index]
                        dut = pol_config["dut"]
                        osp = pol_config["osp"]
                        self._catr_core.set_pol(dut, osp)
                        
                        list_rtn = [config_waveform["bandwidth"], dut, osp]
                        list_calculate_power_result = []
                        for freq in self._params.bw_rf_map[bw]: 
                            if self.abort_check() is True:
                                break
                            if dut == "dut_v":
                                amp = self._params.amp_sg_v[bw][freq]
                            else:
                                amp = self._params.amp_sg_h[bw][freq]
                                    
                            if osp == "osp_v":
                                loss = self._params.rf_compensation[config_waveform["bandwidth"]][freq]["v"]
                            else:
                                loss = self._params.rf_compensation[config_waveform["bandwidth"]][freq]["h"]

                            self.update_signal_info.emit("measurement start: bw={}, freq={}, dut={}, osp={}".format(bw, freq, dut, osp))
                            transmit_power_rtn = self._catr_core.radiated_transmit_power_measure(freq, amp, loss)
                            self.update_signal_info.emit("measurement results: power={}".format(transmit_power_rtn))
                            list_rtn.append(transmit_power_rtn)
                            list_calculate_power_result.append([freq, transmit_power_rtn])
                        if self.abort_check() is True:
                            break
                        csv_list.append(list_rtn)
                        list_transmit_power.append({"config": pol_config})
                        list_transmit_power[pol_index]["power"] = {str(pair[0]) : str(pair[1]) for pair in list_calculate_power_result}
                    if self.abort_check() is True:
                        break
                    rtn_summary_radiated_transmit_power = self._catr_core.calc_power_result(bw, list_transmit_power)
                    csv_list.extend(rtn_summary_radiated_transmit_power)
                    self.update_signal_info.emit("bandwidth={} end".format(bw))
                    self._logger.csv(csv_title, csv_time, csv_list)

            elif test_item["description"] == "OTA transmitter transient period":
                for bw in self._params.bandwidth:
                    self.update_signal_info.emit("bandwidth={} start".format(bw))
                    config_waveform = {}
                    config_waveform["bandwidth"] = str(bw) + "M"
                    config_waveform["test_model"] = "TM1.1"
                    csv_list = [["Frequency", "dut_v", "dut_h", "Side", "LO", "IF"]]
                    freq_colname = []

                    for freq in self._params.bw_rf_map[bw]:
                        rtn_config_info = self._catr_core.get_config_info(freq)
                        if 'v' in self._params.pol and 'h' in self._params.pol:
                            amp_sg_v = self._params.amp_sg_v[bw][freq]
                            amp_sg_h = self._params.amp_sg_h[bw][freq]
                            list_amp = ["{}GHz".format(freq), amp_sg_v, amp_sg_h, rtn_config_info[0], rtn_config_info[1], rtn_config_info[2]]
                        elif 'v' in self._params.pol:
                            amp_sg_v = self._params.amp_sg_v[bw][freq]
                            list_amp = ["{}GHz".format(freq), amp_sg_v, "", rtn_config_info[0], rtn_config_info[1], rtn_config_info[2]]
                        elif 'h' in self._params.pol:
                            amp_sg_h = self._params.amp_sg_h[bw][freq]
                            list_amp = ["{}GHz".format(freq), "", amp_sg_h, rtn_config_info[0], rtn_config_info[1], rtn_config_info[2]]
                        freq_colname.append("{}GHz Power".format(freq))
                        freq_colname.append("{}GHz Ramp up".format(freq))
                        freq_colname.append("{}GHz Ramp down".format(freq))
                        csv_list.append(list_amp)
                    csv_colname = ["BW", "DUT", "OSP"]
                    csv_colname.extend(freq_colname)
                    csv_list.append(csv_colname)

                    csv_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
                    csv_title = "SN{}_FR2_{}_{}_120k_transmitter_transient_period".format(self._params.sn, config_waveform["bandwidth"], config_waveform["test_model"])
                    filename_sg = self._catr_core.set_recall_file_sg(config_waveform["bandwidth"], config_waveform["test_model"])
                    filename_sa = "OnOff_{}_{}".format(config_waveform["bandwidth"], config_waveform["test_model"])
                    self.update_signal_info.emit("sg config={}".format(filename_sg))
                    self.update_signal_info.emit("sa config={}".format(filename_sa))
                    self._catr_core.instrument_init(filename_sg, filename_sa)
                    self._catr_core.reset_catr_pos()

                    for pol_config in POL_CONFIG:
                        dut = pol_config["dut"]
                        osp = pol_config["osp"]

                        if (dut == "dut_v" and osp == "osp_v") or (dut == "dut_h" and osp == "osp_h"):
                            self._catr_core.set_pol(dut, osp)
                            list_rtn = [config_waveform["bandwidth"], dut, osp]

                            for freq in self._params.bw_rf_map[bw]:
                                if self.abort_check() is True:
                                    break
                                if dut == "dut_v":
                                    amp = self._params.amp_sg_v[bw][freq]
                                else:
                                    amp = self._params.amp_sg_h[bw][freq]

                                self.update_signal_info.emit("measurement start: bw={}, freq={}, dut={}, osp={}".format(bw, freq, dut, osp))
                                rtn_list_transient_period = self._catr_core.transmitter_transient_period_measure(freq, amp)
                                self.update_signal_info.emit("measurement results: power={}, ramp up={}, ramp down={}".format(rtn_list_transient_period[0], rtn_list_transient_period[1], rtn_list_transient_period[2]))
                                list_rtn.extend(rtn_list_transient_period)
                            if self.abort_check() is True:
                                break
                            csv_list.append(list_rtn)    
                        if self.abort_check() is True:
                            break
                    if self.abort_check() is True:
                        break 
                    self.update_signal_info("bandwidth={} end".format(bw))
                    self._logger.csv(csv_title, csv_time, csv_list)

            elif test_item["description"] == "OTA frequency error":
                for bw in self._params.bandwidth:
                    self.update_signal_info.emit("bandwidth={} start".format(bw))
                    config_waveform = {}
                    config_waveform["bandwidth"] = str(bw) + "M"
                    list_test_model = ["TM3.1", "TM2"]

                    for waveform in list_test_model:
                        config_waveform["test_model"] = waveform
                        csv_list = [["Frequency", "dut_v", "dut_h", "Side", "LO", "IF"]]
                        freq_colname = []

                        for freq in self._params.bw_rf_map[bw]:
                            rtn_config_info = self._catr_core.get_config_info(freq)
                            if 'v' in self._params.pol and 'h' in self._params.pol:
                                amp_sg_v = self._params.amp_sg_v[bw][freq]
                                amp_sg_h = self._params.amp_sg_h[bw][freq]
                                list_amp = ["{}GHz".format(freq), amp_sg_v, amp_sg_h, rtn_config_info[0], rtn_config_info[1], rtn_config_info[2]]
                            elif 'v' in self._params.pol:
                                amp_sg_v = self._params.amp_sg_v[bw][freq]
                                list_amp = ["{}GHz".format(freq), amp_sg_v, "", rtn_config_info[0], rtn_config_info[1], rtn_config_info[2]]
                            elif 'h' in self._params.pol:
                                amp_sg_h = self._params.amp_sg_h[bw][freq]
                                list_amp = ["{}GHz".format(freq), "", amp_sg_h, rtn_config_info[0], rtn_config_info[1], rtn_config_info[2]]
                            freq_colname.append("{}GHz Frequency error".format(freq))
                            csv_list.append(list_amp)
                        csv_colname = ["BW", "DUT", "OSP", ]
                        csv_colname.extend(freq_colname)
                        csv_list.append(csv_colname)

                        csv_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
                        csv_title = "SN{}_FR2_{}_{}_120k_frequency_error".format(self._params.sn, config_waveform["bandwidth"], config_waveform["test_model"])
                        filename_sg = self._catr_core.set_recall_file_sg(config_waveform["bandwidth"], config_waveform["test_model"])
                        filename_sa = "FR2_{}_{}_120k".format(config_waveform["bandwidth"], config_waveform["test_model"])
                        self.update_signal_info.emit("sg config={}".format(filename_sg))
                        self.update_signal_info.emit("sa config={}".format(filename_sa))
                        self._catr_core.instrument_init(filename_sg, filename_sa)
                        self._catr_core.reset_catr_pos()

                        for pol_config in POL_CONFIG:
                            dut = pol_config["dut"]
                            osp = pol_config["osp"]

                            if (dut == "dut_v" and osp == "osp_v") or (dut == "dut_h" and osp == "osp_h"):
                                self._catr_core.set_pol(dut, osp)
                                list_rtn = [config_waveform["bandwidth"], dut, osp]
                                for freq in self._params.bw_rf_map[bw]:
                                    if self.abort_check() is True:
                                        break
                                    if dut == "dut_v":
                                        amp = self._params.amp_sg_v[bw][freq]
                                    else:
                                        amp = self._params.amp_sg_h[bw][freq]
                                    self.update_signal_info.emit("measurement start: bw={}, freq={}, dut={}, osp={}".format(bw, freq, dut, osp))
                                    rtn_frequency_error = self._catr_core.frequency_error_measure(freq, amp)
                                    self.update_signal_info.emit("measurement results: frequency error={}".format(rtn_frequency_error))
                                    list_rtn.append(rtn_frequency_error)
                                if self.abort_check() is True:
                                    break
                                csv_list.append(list_rtn)
                        if self.abort_check() is True:
                            break
                        self.update_signal_info.emit("bandwidht={} end".format(bw))
                        self._logger.csv(csv_title, csv_time, csv_list)

            elif test_item["description"] == "OTA modulation quality":
                for bw in self._params.bandwidth:
                    self.update_signal_info.emit("bandwidth={} start".format(bw))
                    config_waveform = {}
                    config_waveform["bandwidth"] = str(bw) + "M"
                    config_waveform["test_model"] = self._catr_core.set_test_model()

                    freq_colname = []
                    csv_list = [["Frequency", "dut_v", "dut_h", "Side", "LO", "IF"]]

                    for freq in self._params.bw_rf_map[bw]:
                        rtn_config_info = self._catr_core.get_config_info(freq)
                        if 'v' in self._params.pol and 'h' in self._params.pol:
                            amp_sg_v = self._params.amp_sg_v[bw][freq]
                            amp_sg_h = self._params.amp_sg_h[bw][freq]
                            list_amp = ["{}GHz".format(freq), amp_sg_v, amp_sg_h, rtn_config_info[0], rtn_config_info[1], rtn_config_info[2]]
                        elif 'v' in self._params.pol:
                            amp_sg_v = self._params.amp_sg_v[bw][freq]
                            list_amp = ["{}GHz".format(freq), amp_sg_v, "", rtn_config_info[0], rtn_config_info[1], rtn_config_info[2]]
                        elif 'h' in self._params.pol:
                            amp_sg_h = self._params.amp_sg_h[bw][freq]
                            list_amp = ["{}GHz".format(freq), "", amp_sg_h, rtn_config_info[0], rtn_config_info[1], rtn_config_info[2]]
                        freq_colname.append("{}GHz modulation quality".format(freq))
                        csv_list.append(list_amp)
                    csv_colname = ["BW", "DUT", "OSP", ]
                    csv_colname.extend(freq_colname)
                    csv_list.append(csv_colname)

                    csv_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
                    csv_title = "SN{}_FR2_{}_{}_120k_modulation_quality".format(self._params.sn, config_waveform["bandwidth"], config_waveform["test_model"])
                    filename_sg = self._catr_core.set_recall_file_sg(config_waveform["bandwidth"], config_waveform["test_model"])
                    filename_sa = "FR2_{}_{}_120k".format(config_waveform["bandwidth"], config_waveform["test_model"])
                    self.update_signal_info.emit("sg config={}".format(filename_sg))
                    self.update_signal_info.emit("sa config={}".format(filename_sa))
                    self._catr_core.instrument_init(filename_sg, filename_sa)
                    self._catr_core.reset_catr_pos()

                    for pol_config in POL_CONFIG:
                        dut = pol_config["dut"]
                        osp = pol_config["osp"]

                        if (dut == "dut_v" and osp == "osp_v") or (dut == "dut_h" and osp == "osp_h"):
                            self._catr_core.set_pol(dut, osp)
                            list_rtn = [config_waveform["bandwidth"], dut, osp]

                            for freq in self._params.bw_rf_map[bw]:
                                if self.abort_check() is True:
                                    break
                                if dut == "dut_v":
                                    amp = self._params.amp_sg_v[bw][freq]
                                else:
                                    amp = self._params.amp_sg_h[bw][freq]    
                                self.update_signal_info.emit("measurement start: bw={}, freq={}, dut={}, osp={}".format(bw, freq, dut, osp))
                                rtn_modulation_quality = self._catr_core.modulation_quality_measure(freq, amp)
                                self.update_signal_info.emit("measurement results: modulation quality={}".format(rtn_modulation_quality))
                                list_rtn.append(rtn_modulation_quality)
                            if self.abort_check() is True:
                                break
                            csv_list.append(list_rtn)
                    if self.abort_check() is True:
                        break
                    self.update_signal_info("bandwidth={} end".format(bw))
                    self._logger.csv(csv_title, csv_time, csv_list)

            elif test_item["description"] == "OTA Adjacent channel leakage power ratio (ACLR)":
                for bw in self._params.bandwidth:
                    self.update_signal_info.emit("bandwidth={} start".format(bw))
                    config_waveform = {}
                    config_waveform["bandwidth"] = str(bw) + "M"
                    config_waveform["test_model"] = "TM1.1"

                    csv_list = [["Frequency", "dut_v", "dut_h", "Side", "LO", "IF"]]
                    
                    for freq in self._params.bw_rf_map[bw]:
                        rtn_config_info = self._catr_core.get_config_info(freq)
                        if 'v' in self._params.pol and 'h' in self._params.pol:
                            amp_sg_v = self._params.amp_sg_v[bw][freq]
                            amp_sg_h = self._params.amp_sg_h[bw][freq]
                            list_amp = ["{}GHz".format(freq), amp_sg_v, amp_sg_h, rtn_config_info[0], rtn_config_info[1], rtn_config_info[2]]
                        elif 'v' in self._params.pol:
                            amp_sg_v = self._params.amp_sg_v[bw][freq]
                            list_amp = ["{}GHz".format(freq), amp_sg_v, "", rtn_config_info[0], rtn_config_info[1], rtn_config_info[2]]
                        elif 'h' in self._params.pol:
                            amp_sg_h = self._params.amp_sg_h[bw][freq]
                            list_amp = ["{}GHz".format(freq), "", amp_sg_h, rtn_config_info[0], rtn_config_info[1], rtn_config_info[2]]
                        csv_list.append(list_amp)

                    csv_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
                    csv_title = "SN{}_FR2_{}_{}_summary_adjacent_channel_leakage_power_ratio_(ACLR)".format(self._params.sn, config_waveform["bandwidth"], config_waveform["test_model"])
                    filename_sg = self._catr_core.set_recall_file_sg(config_waveform["bandwidth"], config_waveform["test_model"])
                    filename_sa = "ACP_{}_LNA_{}".format(config_waveform["bandwidth"], config_waveform["test_model"])
                    self.update_signal_info.emit("sg config={}".format(filename_sg))
                    self.update_signal_info.emit("sa config={}".format(filename_sa))
                    self._catr_core.instrument_init(filename_sg, filename_sa)

                    list_result_acp = []

                    for pol_index in range(len(POL_CONFIG)):
                        if self.abort_check() is True:
                            break
                        pol_config = POL_CONFIG[pol_index]
                        dut = pol_config["dut"]
                        osp = pol_config["osp"]
                        csv_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
                        csv_title = "SN{}_FR2_{}_{}_{}_{}_120k_adjacent_channel_leakage_power_ratio_aclr".format(self._params.sn, config_waveform["bandwidth"], config_waveform["test_model"], dut, osp)
                        csv_list_by_pol = []
                        
                        self._catr_core.set_pol(dut, osp)
                        self._catr_core.reset_catr_pos()
                        aclr_array = self._catr_core.aclr_measure(bw, dut, osp)
                        if self.abort_check() is True:
                            break

                        erip_array = aclr_array[0]
                        lower_acp_array = aclr_array[1]
                        upper_acp_array = aclr_array[2]
                    
                        rtn_list_calc_erip = self._catr_core.calc_power(bw, erip_array)
                        rtn_list_calc_lower_acp = self._catr_core.calc_power(bw, lower_acp_array)
                        rtn_list_calc_upper_acp = self._catr_core.calc_power(bw, upper_acp_array)

                        csv_list_by_pol.extend(csv_list)
                        csv_list_by_pol.extend(erip_array)
                        csv_list_by_pol.extend(rtn_list_calc_erip)
                        csv_list_by_pol.extend(lower_acp_array)
                        csv_list_by_pol.extend(rtn_list_calc_lower_acp)
                        csv_list_by_pol.extend(upper_acp_array)
                        csv_list_by_pol.extend(rtn_list_calc_upper_acp)
                        
                        self._logger.csv(csv_title, csv_time, csv_list_by_pol)

                        list_result_acp.append({"config": pol_config})
                        list_result_acp[pol_index]["trp"] = {str(pair[0]): str(pair[1]) for pair in rtn_list_calc_erip}
                        list_result_acp[pol_index]["lower_acp"] = {str(pair[0]): str(pair[1]) for pair in rtn_list_calc_lower_acp}
                        list_result_acp[pol_index]["upper_acp"] = {str(pair[0]): str(pair[1]) for pair in rtn_list_calc_upper_acp}
                    if self.abort_check() is True:
                        break
                    rtn_summary_aclr = self._catr_core.calc_aclr_result(bw, list_result_acp)
                    csv_list.extend(rtn_summary_aclr)
                    self.update_signal_info.emit("bandwidth={} end".format(bw))
                    self._logger.csv(csv_title, csv_time, csv_list)

            elif test_item["description"] == "OTA occupied bandwidth": #only can use in high side mode 
                for bw in self._params.bandwidth:
                    self.update_signal_info.emit("bandwidth={} start".format(bw))
                    config_waveform = {}
                    config_waveform["bandwidth"] = str(bw) + "M"
                    config_waveform["test_model"] = "TM1.1"

                    freq_colname = []
                    csv_list = [["Frequency", "dut_v", "dut_h", "Side", "LO", "IF"]]

                    for freq in self._params.bw_rf_map[bw]:
                        rtn_config_info = self._catr_core.get_config_info(freq)
                        if 'v' in self._params.pol and 'h' in self._params.pol:
                            amp_sg_v = self._params.amp_sg_v[bw][freq]
                            amp_sg_h = self._params.amp_sg_h[bw][freq]
                            list_amp = ["{}GHz".format(freq), amp_sg_v, amp_sg_h, rtn_config_info[0], rtn_config_info[1], rtn_config_info[2]]
                        elif 'v' in self._params.pol:
                            amp_sg_v = self._params.amp_sg_v[bw][freq]
                            list_amp = ["{}GHz".format(freq), amp_sg_v, "", rtn_config_info[0], rtn_config_info[1], rtn_config_info[2]]
                        elif 'h' in self._params.pol:
                            amp_sg_h = self._params.amp_sg_h[bw][freq]
                            list_amp = ["{}GHz".format(freq), "", amp_sg_h, rtn_config_info[0], rtn_config_info[1], rtn_config_info[2]]
                        freq_colname.append("{}GHz OBW".format(freq))
                        csv_list.append(list_amp)

                    csv_colname = ["BW", "DUT", "OSP", ]
                    csv_colname.extend(freq_colname)
                    csv_list.append(csv_colname)

                    csv_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
                    csv_title = "SN{}_FR2_{}_{}_120k_occupied_bandwidth".format(self._params.sn, config_waveform["bandwidth"], config_waveform["test_model"])
                    filename_sg = self._catr_core.set_recall_file_sg(config_waveform["bandwidth"], config_waveform["test_model"])
                    filename_sa = "OBW_{}_{}".format(config_waveform["bandwidth"], config_waveform["test_model"])
                    self.update_signal_info.emit("sg config={}".format(filename_sg))
                    self.update_signal_info.emit("sa config={}".format(filename_sa))
                    self._catr_core.instrument_init(filename_sg, filename_sa)
                    self._catr_core.reset_catr_pos()

                    for pol_config in POL_CONFIG:
                        dut = pol_config["dut"]
                        osp = pol_config["osp"]

                        if (dut == "dut_v" and osp == "osp_v") or (dut == "dut_h" and osp == "osp_h"):
                            self._catr_core.set_pol(dut, osp)
                            list_rtn = [config_waveform["bandwidth"], dut, osp]

                            for freq in self._params.bw_rf_map[bw]:
                                if self.abort_check() is True:
                                    break
                                if dut == "dut_v":
                                    amp = self._params.amp_sg_v[bw][freq]
                                else:
                                    amp = self._params.amp_sg_h[bw][freq]    
                                self.update_signal_info.emit("measurement start: bw={}, freq={}, dut={}, osp={}".format(bw, freq, dut, osp))
                                rtn_occupied_bandwidth = self._catr_core.occupied_bandwidth_measure(freq, amp)
                                self.update_signal_info.emit("measurement results: OBW={}".format(rtn_occupied_bandwidth))
                                list_rtn.append(rtn_occupied_bandwidth)
                            if self.abort_check() is True:
                                break
                            csv_list.append(list_rtn)
                    if self.abort_check() is True:
                        break
                    self.update_signal_info.emit("bandwidth={} end".format(bw))
                    self._logger.csv(csv_title, csv_time, csv_list)
            
            elif test_item["description"] == "OTA operating band unwanted emissions":
                for bw in self._params.bandwidth:
                    self.update_signal_info.emit("bandwidth={} start".format(bw))
                    config_waveform = {}
                    config_waveform["bandwidth"] = str(bw) + "M"
                    config_waveform["test_model"] = "TM1.1" 
                    
                    csv_list = [["Frequency", "dut_v", "dut_h", "Side", "LO", "IF"]]

                    params = {}
                    params["bandwidth"] = config_waveform["bandwidth"]
                    params["waveform"] = config_waveform["test_model"]

                    for freq in self._params.bw_rf_map[bw]:
                        rtn_config_info = self._catr_core.get_config_info(freq)
                        if 'v' in self._params.pol and 'h' in self._params.pol:
                            amp_sg_v = self._params.amp_sg_v[bw][freq]
                            amp_sg_h = self._params.amp_sg_h[bw][freq]
                            list_amp = ["{}GHz".format(freq), amp_sg_v, amp_sg_h, rtn_config_info[0], rtn_config_info[1], rtn_config_info[2]]
                            self.update_signal_info.emit("tune power freq={}, amp_v={}, amp_h={}".format(freq, amp_sg_v, amp_sg_h))
                        elif 'v' in self._params.pol:
                            amp_sg_v = self._params.amp_sg_v[bw][freq]
                            list_amp = ["{}GHz".format(freq), amp_sg_v, "", rtn_config_info[0], rtn_config_info[1], rtn_config_info[2]]
                            self.update_signal_info.emit("tune power freq={}, amp_v={}".format(freq, amp_sg_v))
                        elif 'h' in self._params.pol:
                            amp_sg_h = self._params.amp_sg_h[bw][freq]
                            list_amp = ["{}GHz".format(freq), "", amp_sg_h, rtn_config_info[0], rtn_config_info[1], rtn_config_info[2]]
                            self.update_signal_info.emit("tune power freq={}, amp_h={}".format(freq, amp_sg_h))
                        csv_list.append(list_amp)
                    csv_colname = ["BW", "DUT", "OSP", "Frequency", "Amp", "Referance Power", 
                                   "Lower Limit(A)", "Lower Freq(A)", "Lower Status(A)", "Upper Limit(A)", "Upper Freq(A)", "Upper Status(A)",
                                   "Lower Limit(B)", "Lower Freq(B)", "Lower Status(B)", "Upper Limit(B)", "Upper Freq(B)", "Upper Status(B)"]
                    csv_list.append(csv_colname)
                    
                    csv_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
                    csv_title = "SN{}_FR2_{}_{}_120k_OTA_operating_band_unwanted_emissions".format(self._params.sn, config_waveform["bandwidth"], config_waveform["test_model"])
                
                    self._catr_core.reset_catr_pos()

                    for pol_config in POL_CONFIG:
                        dut = pol_config["dut"]
                        osp = pol_config["osp"]

                        if (dut == "dut_v" and osp == "osp_v") or (dut == "dut_h" and osp == "osp_h"):
                            params["dut"] = dut
                            params["osp"] = osp
                            self._catr_core.set_pol(dut, osp)

                            for freq in self._params.bw_rf_map[bw]:
                                if self.abort_check() is True:
                                    break
                                if dut == "dut_v":
                                    params["amp"] = self._params.amp_sg_v[bw][freq]
                                elif dut == "dut_h":
                                    params["amp"] = self._params.amp_sg_h[bw][freq]
                                if osp == "osp_v":
                                    params["loss"] = self._params.rf_compensation[config_waveform["bandwidth"]][freq]["v"]
                                elif osp == "osp_h":
                                    params["loss"] = self._params.rf_compensation[config_waveform["bandwidth"]][freq]["h"]
                                params["freq_sg"] = self._catr_core.calc_sg_freq(freq)
                                params["freq_sa"] = freq

                                self.update_signal_info.emit("measurement start: bw={}, freq={}, dut={}, amp={}".format(bw, freq, dut, osp, params["amp"]))
                                obue = self._catr_core.obue_measure(params)
                               
                                if obue == False:
                                    self._sync.catr_pass = False
                                    self.update_signal_info.emit("Tune gate delay fail, BW={}, dut={}, osp={}, freq={}".format(bw, dut, osp, freq))
                                    break 

                                self.update_signal_info.emit("measurement results: {}".format(obue))
                                csv_list.extend(obue)
                            if self.abort_check() is True:
                                break
                    if self.abort_check() is True:
                        break
                self.update_signal_info.emit("bandwidth={} end".format(bw))
                self._logger.csv(csv_title, csv_time, csv_list)

            elif test_item["description"] == "General OTA transmitter spurious emissions":
                for bw in self._params.bandwidth:
                    self.update_signal_info.emit("bandwidth={} start".format(bw))
                    config_waveform = {}
                    config_waveform["bandwidth"] = str(bw) + "M"
                    config_waveform["test_model"] = "TM1.1"

                    csv_list = [["Frequency", "dut_v", "dut_h", "Side", "LO", "IF"]]

                    params = {}
                    params["bandwidth"] = config_waveform["bandwidth"]
                    params["waveform"] = config_waveform["test_model"]

                    for freq in self._params.bw_rf_map[bw]:
                        rtn_config_info = self._catr_core.get_config_info(freq)
                        if 'v' in self._params.pol and 'h' in self._params.pol:
                            amp_sg_v = self._params.amp_sg_v[bw][freq]
                            amp_sg_h = self._params.amp_sg_h[bw][freq]
                            list_amp = ["{}GHz".format(freq), amp_sg_v, amp_sg_h, rtn_config_info[0], rtn_config_info[1], rtn_config_info[2]]
                            self.update_signal_info.emit("tune power freq={}, amp_v={}, amp_h={}".format(freq, amp_sg_v, amp_sg_h))
                        elif 'v' in self._params.pol:
                            amp_sg_v = self._params.amp_sg_v[bw][freq]
                            list_amp = ["{}GHz".format(freq), amp_sg_v, "", rtn_config_info[0], rtn_config_info[1], rtn_config_info[2]]
                            self.update_signal_info.emit("tune power freq={}, amp_v={}".format(freq, amp_sg_v))
                        elif 'h' in self._params.pol:
                            amp_sg_h = self._params.amp_sg_h[bw][freq]
                            list_amp = ["{}GHz".format(freq), "", amp_sg_h, rtn_config_info[0], rtn_config_info[1], rtn_config_info[2]]
                            self.update_signal_info.emit("tune power freq={}, amp_h={}".format(freq, amp_sg_h))
                        csv_list.append(list_amp)
                    csv_colname = ["DUT", "OSP", "RF Frequency", "Antenna", "Frequency Range", "Frequency", 
                                   "Amp", "Limit", "Delta Limit", "Processed Amp", "Status"]
                    csv_list.append(csv_colname)

                    csv_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
                    csv_title = "SN{}_FR2_{}_{}_general_OTA_transmitter_spurious_emissions".format(self._params.sn, config_waveform["bandwidth"], config_waveform["test_model"])

                    self._catr_core.reset_catr_pos()

                    for pol_config in POL_CONFIG:
                        dut = pol_config["dut"]
                        osp = pol_config["osp"]

                        if (dut == "dut_v" and osp == "osp_v") or (dut == "dut_h" and osp == "osp_h"):
                            params["dut"] = dut
                            params["osp"] = osp
                            self._catr_core.set_pol(dut, osp)

                            for freq in self._params.bw_rf_map[bw]:
                                if self.abort_check() is True:
                                    break
                                if dut == "dut_v":
                                    params["amp"] = self._params.amp_sg_v[bw][freq]
                                elif dut == "dut_h":
                                    params["amp"] = self._params.amp_sg_h[bw][freq]
                                if osp == "osp_v":
                                    params["loss"] = self._params.rf_compensation[config_waveform["bandwidth"]][freq]["v"]
                                elif osp == "osp_h":
                                    params["loss"] = self._params.rf_compensation[config_waveform["bandwidth"]][freq]["h"]
                                params["freq_sg"] = self._catr_core.calc_sg_freq(freq)
                                params["freq_sa"] = freq

                                self.update_signal_info.emit("measurement start: bw={}, freq={}, dut={}, amp={}".format(bw, freq, dut, osp, params["amp"]))
                                spurious_emission_results = self._catr_core.spurious_emissions_measure(params)
                                csv_list.extend(spurious_emission_results)
                    self.update_signal_info.emit("bandwidth={} end".format(bw))
                    self._logger.csv(csv_title, csv_time, csv_list)

            elif test_item["description"] == "OTA modulation quality (power EVM scan)":
                rtn_tune_power = self._catr_core.tune_power(power_evm_scan = True)
                if rtn_tune_power is True:
                    for bw in self._params.bandwidth: 
                        for freq in self._params.bw_rf_map[bw]:
                            if 'v' in self._params.pol:
                                info = "SG Amplitude DUT-V, BW: {}, Freq: {}, SG: {}".format(bw, freq, self._params.amp_sg_v[bw][freq])
                            if 'h' in self._params.pol:
                                info = "SG Amplitude DUT-H, BW: {}, Freq: {}, SG: {}".format(bw, freq, self._params.amp_sg_h[bw][freq])
                            self.update_signal_info.emit(info)
                            
                    for bw in self._params.bandwidth:
                        self.update_signal_info.emit("bandwidth={} start".format(bw))
                        config_waveform = {}
                        config_waveform["bandwidth"] = str(bw) + "M"
                        config_waveform["test_model"] = self._catr_core.set_test_model() #"TM3.1" or "TM3.1a"

                        csv_list = [["Frequency", "dut_v", "dut_h", "Side", "LO", "IF"]]
                        freq_colname = []
                        params = {}
                        params["bandwidth"] = config_waveform["bandwidth"]
                        for freq in self._params.bw_rf_map[bw]:
                            
                            rtn_config_info = self._catr_core.get_config_info(freq)
                            if 'v' in self._params.pol and 'h' in self._params.pol:
                                amp_sg_v = self._params.amp_sg_v[bw][freq]
                                amp_sg_h = self._params.amp_sg_h[bw][freq]
                                list_amp = ["{}GHz".format(freq), amp_sg_v, amp_sg_h, rtn_config_info[0], rtn_config_info[1], rtn_config_info[2]]
                            elif 'v' in self._params.pol:
                                amp_sg_v = self._params.amp_sg_v[bw][freq]
                                list_amp = ["{}GHz".format(freq), amp_sg_v, "", rtn_config_info[0], rtn_config_info[1], rtn_config_info[2]]
                            elif 'h' in self._params.pol:
                                amp_sg_h = self._params.amp_sg_h[bw][freq]
                                list_amp = ["{}GHz".format(freq), "", amp_sg_h, rtn_config_info[0], rtn_config_info[1], rtn_config_info[2]]
                            csv_list.append(list_amp)
                        csv_colname = ["BW", "DUT", "OSP", "Frequency", "Amp", "EVM", "Power"]
                        csv_colname.extend(freq_colname)
                        csv_list.append(csv_colname)

                        csv_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
                        csv_title = "SN{}_FR2_{}_{}_120k_scan_power_and_evm".format(self._params.sn, config_waveform["bandwidth"], config_waveform["test_model"])
                        filename_sg = self._catr_core.set_recall_file_sg(config_waveform["bandwidth"], config_waveform["test_model"])
                        filename_sa = "FR2_{}_{}_120k".format(config_waveform["bandwidth"], config_waveform["test_model"])
                        self.update_signal_info.emit("sg config={}".format(filename_sg))
                        self.update_signal_info.emit("sa config={}".format(filename_sa))
                        self._catr_core.instrument_init(filename_sg, filename_sa)
                        self._catr_core.reset_catr_pos()

                        for pol_config in POL_CONFIG:
                            dut = pol_config["dut"]
                            osp = pol_config["osp"]
                            params["dut"] = dut
                            params["osp"] = osp
                            
                            if (dut == "dut_v" and osp == "osp_v") or (dut == "dut_h" and osp == "osp_h"):
                                self._catr_core.set_pol(dut, osp)

                                for freq in self._params.bw_rf_map[bw]:
                                    if self.abort_check() is True:
                                        break
                                    if dut == "dut_v":
                                        params["amp"] = self._params.amp_sg_v[bw][freq]
                                    else:
                                        params["amp"] = self._params.amp_sg_h[bw][freq]
                                        
                                    if osp == "osp_v":
                                        params["loss"] = self._params.rf_compensation[config_waveform["bandwidth"]][freq]["v"]
                                    else:
                                        params["loss"] = self._params.rf_compensation[config_waveform["bandwidth"]][freq]["h"]
                                    params["freq_sg"] = self._catr_core.calc_sg_freq(freq)
                                    params["freq_sa"] = freq

                                    self.update_signal_info.emit("measurment start: bw={}, freq={}, dut={}, osp={}, amp={}".format(bw, freq, dut, osp, params["amp"]))
                                    power_and_evm = self._catr_core.power_and_evm_measure(params)
                                    self.update_signal_info.emit("measurement results: {}".format(power_and_evm))
                                    csv_list.extend(power_and_evm)
                            if self.abort_check() is True:
                                break
                        self.update_signal_info.emit("bandwidth={} end".format(bw))
                        self._logger.csv(csv_title, csv_time, csv_list)

                elif rtn_tune_power is False:
                    
                    self._sync.catr_pass = False
                    self.update_signal_info.emit("EVM is out of range")
                
            self.update_signal_info.emit("{} End".format(test_item["description"]))
        self._catr_core.teardown()
        self.update_signal_finish.emit("run_done")


style_button_enable = "border: 2px; border-radius: 20px; background-color: #056FE2; color: white"
style_button_disable = "border: 1px solid; border-color: #056FE2; border-radius: 20px; background-color: #D7F0FF; color: #056FE2"
style_status_blue = "background-color : transparent; color : blue"
style_status_orange = "background-color : transparent; color : orange"
style_status_lightgreen = "background-color : transparent; color : lightgreen"
style_status_lightblue = "background-color : transparent; color : lightblue"
style_status_red = "background-color : transparent; color : red"
style_status_lightgrey = "background-color : transparent; color : lightgrey"


class catr_gui(QMainWindow):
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
            if self._sync.catr_abort is False and self._thread_catr_worker.isRunning():
                self._sync.catr_abort = True
                self.processevent_until_thread_finish()
            dialog.close()
            event.accept()
        else:
            event.ignore()

    def processevent_until_thread_finish(self):
        timeout = 60
        start_time = time.time()
        while self._thread_catr_worker.isRunning():
            QtWidgets.QApplication.processEvents()
            time.sleep(0.1)

            elapsed_time = time.time() - start_time
            if elapsed_time > timeout:
                print("timeout")
                break

    def __init__(self):
        super().__init__()
        self._logger = logger
        self._sync = ats_sync()
        self._params = ats_params_catr()
        try:
            self._catr_core = catr_core()
        except:
            print("catr core launch failed")
            self._catr_core = catr_core_dummy()

        self.product_list = ["IRIS", "GELATO", "UNICORN", "IRIS (HOYA)", "GELATO (HOYA)", "UNICORN FOR JIO"]

        self.options_test_item = [{"chapter": "6.2",
                                   "description": "Radiated transmit power",
                                   "classification": "eirp"},
                                  {"chapter": "6.2",
                                   "description": "Radiated transmit power (beam scan)",
                                   "classification": "eirp"},
                                  {"chapter": "6.3",
                                   "description": "OTA base station output power",
                                   "classification": "trp"},
                                  {"chapter": "6.4",
                                   "description": "OTA total power dynamic range",
                                   "classification": "eirp"},
                                  {"chapter": "6.5.1",
                                   "description": "OTA transmitter OFF power",
                                   "classification": "trp"},
                                  {"chapter": "6.5.2",
                                   "description": "OTA transmitter transient period",
                                   "classification": "eirp"},
                                  {"chapter": "6.6.2",
                                   "description": "OTA frequency error",
                                   "classification": "eirp"},
                                  {"chapter": "6.6.3",
                                   "description": "OTA modulation quality",
                                   "classification": "eirp"},
                                   {"chapter": "6.6.3",
                                   "description": "OTA modulation quality (power EVM scan)",
                                   "classification": "eirp"},
                                  {"chapter": "6.6.4",
                                   "description": "OTA time alignment error",
                                   "classification": "trp"},
                                  {"chapter": "6.7.2",
                                   "description": "OTA occupied bandwidth",
                                   "classification": "eirp"},
                                  {"chapter": "6.7.3",
                                   "description": "OTA Adjacent channel leakage power ratio (ACLR)",
                                   "classification": "trp"},
                                  {"chapter": "6.7.4",
                                   "description": "OTA operating band unwanted emissions",
                                   "classification": "eirp"},
                                  {"chapter": "6.7.5.2",
                                   "description": "General OTA transmitter spurious emissions",
                                   "classification": "eirp"}
                                 ]

        self.options_bandwidth = [{"bw": "50"},
                                  {"bw": "100"},
                                  {"bw": "200"},
                                  {"bw": "400"}
                                 ]

        self.evm_spec = ["3.5", "6"]

        self.options_pol = ["V", "H"]

        self.options_side = ["High", "Low"]

        self.options_bw = ["50", "100", "200", "400"]

        self._thread_catr_worker = catr_worker(self._catr_core)
        self._thread_catr_worker.update_signal_info.connect(self.append_info)
        self._thread_catr_worker.update_signal_finish.connect(self.ui_behavior)
        self._thread_catr_worker.update_signal_finish.connect(self.action_btn_aim_disconnect)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.timer_update)
        
        self.aim_connected = False
        self.sg_connected = False
        self.sa_connected = False

        self._sync.catr_abort = False

        # UI
        self.setup_ui()
        self.ui_behavior("init")
        # self.btn_run.setEnabled(True) # for dev
        self.show()

        # reading CSV
        self.read_csv_bw_rf_map()
        self.read_csv_rf_compensation()

        # self.dev()
    
    def list_params(self):
        print(vars(self._params))

    def dev(self):
        self.read_csv_bw_rf_map()
        self.read_csv_rf_compensation()
        self.set_params()
        self.list_params()

    def read_csv_bw_rf_map(self):
        self._params.bw_rf_map = {}
        csv_path = pather.gen_config_path("bw_rf_map.csv")
        with open(csv_path, mode='r', newline='') as csv_file:
            csv_reader = csv.reader(csv_file)
            header = next(csv_reader)
            for row in csv_reader:
                self._params.bw_rf_map[(float)(row[0])] = []
                for column in range(1, len(row)):
                    if len(row[column]) > 0:
                        self._params.bw_rf_map[(float)(row[0])].append((float)(row[column]))

    def read_csv_rf_compensation(self):
        self._params.rf_compensation = {}
        csv_path = pather.gen_config_path("rf_compensation.csv")
        with open(csv_path, mode='r', newline='') as csv_file:
            csv_reader = csv.reader(csv_file)
            header = next(csv_reader)
            self._params.rf_compensation["400M"] = {}
            self._params.rf_compensation["200M"] = {}
            self._params.rf_compensation["100M"] = {}
            self._params.rf_compensation["50M"] = {}
            for row in csv_reader:
                self._params.rf_compensation["400M"][(float)(row[0])] = {}
                self._params.rf_compensation["200M"][(float)(row[0])] = {}
                self._params.rf_compensation["100M"][(float)(row[0])] = {}
                self._params.rf_compensation["50M"][(float)(row[0])] = {}

                self._params.rf_compensation["400M"][(float)(row[0])]["v"] = (float)(row[1])
                self._params.rf_compensation["400M"][(float)(row[0])]["h"] = (float)(row[2])
                self._params.rf_compensation["200M"][(float)(row[0])]["v"] = (float)(row[3])
                self._params.rf_compensation["200M"][(float)(row[0])]["h"] = (float)(row[4])
                self._params.rf_compensation["100M"][(float)(row[0])]["v"] = (float)(row[5])
                self._params.rf_compensation["100M"][(float)(row[0])]["h"] = (float)(row[6])
                self._params.rf_compensation["50M"][(float)(row[0])]["v"] = (float)(row[7])
                self._params.rf_compensation["50M"][(float)(row[0])]["h"] = (float)(row[8])

    def dict_config_ui_widgets(self):
        dict_ui_widgets = {
            "line": {
                "sg_ip": self.line_sg_ip,
                "sa_ip": self.line_sa_ip,
                "aim_com": self.line_aim_com,
                "lo": self.line_lo,
                "sn": self.line_sn,
                "angle_interval": self.line_angle_interval
            },
            "combobox": {
                "product": self.combobox_product,
                "evm_spec": self.combobox_evm_spec,
                "side": self.combobox_side,
                "mode": self.combobox_mode,
                "nvm_band": self.combobox_nvm_band,
                "common_port": self.combobox_common_port
            },
            "checkbox": {
                "test_item": self.checkboxes_test_item, 
                "bandwidth": self.checkboxes_bandwidth,
                "pol": [self.checkbox_pol_v, self.checkbox_pol_h],
                "lo_double": [self.checkbox_lo_double], 
                "logseq": [self.checkbox_logseq]
            }
        }
        return dict_ui_widgets
    
    def save_config(self):
        csv_title = "test_config"
        csv_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
        csv_lines = self.read_ui_config()
        self._logger.csv(csv_title, csv_time, csv_lines)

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
        rtn_dict_widgets = self.dict_config_ui_widgets()
        for widgets_type, widgets in rtn_dict_widgets.items():
            for key, value in widgets.items():
                if widgets_type == "line":
                    config = [key, value.text()]
                elif widgets_type == "combobox":
                    config = [key, value.currentText()]
                elif widgets_type == "checkbox":
                    config = [key]
                    for config_checkbox in value:
                        if config_checkbox.isChecked():                     
                            config.append(config_checkbox.text())
                csv_list.append(config)
        return csv_list

    def setup_ui(self):
        self.central_widget = QWidget(self)
        self.setCentralWidget(self.central_widget)
        self.setWindowTitle("CATR")

        self.width = 1200
        self.height = 950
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

        self.label_timer = QtWidgets.QLabel("0:0", self)
        self.label_timer.setGeometry(1140, 80, 100, 40)
        self.label_timer.setFont(self.font)
        
        self.btn_run = QtWidgets.QPushButton("Start", self.central_widget)
        self.btn_run.setGeometry(900, 80, 90, 40)
        self.btn_run.setFont(self.font)
        self.btn_run.setEnabled(False)
        
        self.btn_abort = QtWidgets.QPushButton("Abort", self.central_widget)
        self.btn_abort.setGeometry(1000, 80, 90, 40)
        self.btn_abort.setFont(self.font)
        self.btn_abort.setEnabled(False)

        self.checkbox_logseq = QtWidgets.QCheckBox(self.central_widget)
        self.checkbox_logseq.setGeometry(QtCore.QRect(480, 80, 100, 40))
        self.checkbox_logseq.setFont(self.font)
        self.checkbox_logseq.setChecked(False)
        self.checkbox_logseq.setText("Enable Log")

        self.btn_load_csv = QtWidgets.QPushButton("Load", self.central_widget)
        self.btn_load_csv.setGeometry(QtCore.QRect(40, 80, 80, 40))
        self.btn_load_csv.setFont(self.font)

        self.btn_save_csv = QtWidgets.QPushButton("Save", self.central_widget)
        self.btn_save_csv.setGeometry(QtCore.QRect(130, 80, 80, 40))
        self.btn_save_csv.setFont(self.font)
        
        self.label_status = QtWidgets.QLabel("", self)
        self.label_status.setGeometry(590, 50, 280, 80)
        self.label_status.setFont(self.status_font)
        self.label_status.setAlignment(Qt.AlignCenter)

        self.group_test_item = QtWidgets.QGroupBox("Test Item", self.central_widget)
        self.group_test_item.setGeometry(40,140,480,620)
        self.group_test_item.setFont(self.font)
        self.group_test_item.lower()
        layout_test_item = QtWidgets.QVBoxLayout(self.group_test_item)
        self.checkboxes_test_item = []
        for item in self.options_test_item:
            checkbox = QtWidgets.QCheckBox(item["chapter"] + ": " + item["description"], self.central_widget)
            # checkbox.stateChanged.connect(self.checkbox_state_changed)
            layout_test_item.addWidget(checkbox)
            self.checkboxes_test_item.append(checkbox)
            item["checkbox"] = checkbox
        self.setLayout(layout_test_item)

        self.group_bandwidth = QtWidgets.QGroupBox("Bandwidth", self.central_widget)
        self.group_bandwidth.setGeometry(540,140,100,200)
        self.group_bandwidth.setFont(self.font)
        self.group_bandwidth.lower()
        layout_bandwidth = QtWidgets.QVBoxLayout(self.group_bandwidth)
        self.checkboxes_bandwidth = []
        for bw in self.options_bandwidth:
            checkbox = QtWidgets.QCheckBox(bw["bw"] + " MHz", self.central_widget)
            # checkbox.stateChanged.connect(self.checkbox_state_changed)
            layout_bandwidth.addWidget(checkbox)
            self.checkboxes_bandwidth.append(checkbox)
        self.setLayout(layout_bandwidth)

        self.group_settings = QtWidgets.QGroupBox("Extra Settings", self.central_widget)
        self.group_settings.setGeometry(540,360,620,580)
        self.group_settings.setFont(self.font)
        self.group_settings.lower()
        
        label_sg_ip = QtWidgets.QLabel('SG IP:', self.group_settings)
        label_sg_ip.setGeometry(10, 30, 100, 40)
        label_sg_ip.setFont(self.font)
        self.line_sg_ip = QtWidgets.QLineEdit('', self.group_settings)
        self.line_sg_ip.setGeometry(120, 30, 290, 40)
        self.line_sg_ip.setFont(self.font)
        self.btn_sg_connect = QtWidgets.QPushButton('Connect', self.group_settings)
        self.btn_sg_connect.setGeometry(430, 30, 90, 40)
        self.btn_sg_connect.setFont(self.font)

        label_sa_ip = QtWidgets.QLabel('SA IP:', self.group_settings)
        label_sa_ip.setGeometry(10, 80, 100, 40)
        label_sa_ip.setFont(self.font)
        self.line_sa_ip = QtWidgets.QLineEdit('', self.group_settings)
        self.line_sa_ip.setGeometry(120, 80, 290, 40)
        self.line_sa_ip.setFont(self.font)
        self.btn_sa_connect = QtWidgets.QPushButton('Connect', self.group_settings)
        self.btn_sa_connect.setGeometry(430, 80, 90, 40)
        self.btn_sa_connect.setFont(self.font)   

        label_product = QtWidgets.QLabel('Product:', self.group_settings)
        label_product.setGeometry(10, 130, 100, 40)
        label_product.setFont(self.font)
        self.combobox_product = QtWidgets.QComboBox(self.group_settings)
        for product in self.product_list:
            self.combobox_product.addItem(product)
        self.combobox_product.setGeometry(120, 130, 130, 40)  
        self.combobox_product.setFont(self.font)

        label_aim_com = QtWidgets.QLabel('COM:', self.group_settings)
        label_aim_com.setGeometry(260, 130, 100, 40)
        label_aim_com.setFont(self.font)
        self.line_aim_com = QtWidgets.QLineEdit('', self.group_settings)
        self.line_aim_com.setGeometry(310, 130, 100, 40)
        self.line_aim_com.setValidator(QIntValidator())
        self.line_aim_com.setFont(self.font)
        self.btn_aim_connect = QtWidgets.QPushButton('Connect', self.group_settings)
        self.btn_aim_connect.setGeometry(430, 130, 90, 40)
        self.btn_aim_connect.setFont(self.font)

        label_evm_spec = QtWidgets.QLabel('EVM Spec.:', self.group_settings)
        label_evm_spec.setGeometry(10, 180, 100, 40)
        label_evm_spec.setFont(self.font)
        self.combobox_evm_spec = QtWidgets.QComboBox(self.group_settings)
        for spec in self.evm_spec:
            self.combobox_evm_spec.addItem(spec + "%")
        self.combobox_evm_spec.setGeometry(120, 180, 130, 40)
        self.combobox_evm_spec.setFont(self.font)

        label_pol = QtWidgets.QLabel('Pol.:', self.group_settings)
        label_pol.setGeometry(10, 230, 100, 40)
        label_pol.setFont(self.font)
        self.checkbox_pol_v = QtWidgets.QCheckBox(self.group_settings)
        self.checkbox_pol_v.setGeometry(QtCore.QRect(120, 230, 30, 40))
        self.checkbox_pol_v.setFont(self.font)
        self.checkbox_pol_v.setChecked(False)
        self.checkbox_pol_v.setText("V")
        self.checkbox_pol_h = QtWidgets.QCheckBox(self.group_settings)
        self.checkbox_pol_h.setGeometry(QtCore.QRect(160, 230, 30, 40))
        self.checkbox_pol_h.setFont(self.font)
        self.checkbox_pol_h.setChecked(False)
        self.checkbox_pol_h.setText("H")

        label_side = QtWidgets.QLabel('H/L Side.:', self.group_settings)
        label_side.setGeometry(10, 280, 100, 40)
        label_side.setFont(self.font)
        self.combobox_side = QtWidgets.QComboBox(self.group_settings)
        for side in self.options_side:
            self.combobox_side.addItem(side)
        self.combobox_side.setGeometry(120, 280, 130, 40)
        self.combobox_side.setFont(self.font)

        label_lo = QtWidgets.QLabel('LO:', self.group_settings)
        label_lo.setGeometry(260, 280, 30, 40)
        label_lo.setFont(self.font)
        self.line_lo = QtWidgets.QLineEdit('', self.group_settings)
        self.line_lo.setGeometry(290, 280, 100, 40)
        self.line_lo.setValidator(QDoubleValidator())
        self.line_lo.setFont(self.font)

        self.checkbox_lo_double = QtWidgets.QCheckBox(self.group_settings)
        self.checkbox_lo_double.setGeometry(QtCore.QRect(400, 280, 60, 40))
        self.checkbox_lo_double.setFont(self.font)
        self.checkbox_lo_double.setChecked(False)
        self.checkbox_lo_double.setText("2LO")
        self.checkbox_lo_double.setEnabled(False)

        label_sn = QtWidgets.QLabel('SN:', self.group_settings)
        label_sn.setGeometry(10, 330, 100, 40)
        label_sn.setFont(self.font)
        self.line_sn = QtWidgets.QLineEdit('', self.group_settings)
        self.line_sn.setGeometry(120, 330, 100, 40)
        self.line_sn.setValidator(QIntValidator())
        self.line_sn.setFont(self.font)

        label_angle_interval = QtWidgets.QLabel('Angle Interval:', self.group_settings)
        label_angle_interval.setGeometry(10, 380, 100, 40)
        label_angle_interval.setFont(self.font)
        self.line_angle_interval = QtWidgets.QLineEdit('', self.group_settings)
        self.line_angle_interval.setGeometry(120, 380, 100, 40)
        self.line_angle_interval.setValidator(QIntValidator())
        self.line_angle_interval.setText("15")
        self.line_angle_interval.setFont(self.font)

        label_mode = QtWidgets.QLabel('Mode:', self.group_settings)
        label_mode.setGeometry(10, 430, 100, 40)
        label_mode.setFont(self.font)
        self.combobox_mode = QtWidgets.QComboBox(self.group_settings)
        self.combobox_mode.addItem("Internal")
        self.combobox_mode.addItem("External")
        self.combobox_mode.setGeometry(120, 430, 130, 40)
        self.combobox_mode.setFont(self.font)

        label_nvm_band = QtWidgets.QLabel('NVM Band:', self.group_settings)
        label_nvm_band.setGeometry(10, 480, 100, 40)
        label_nvm_band.setFont(self.font)
        self.combobox_nvm_band = QtWidgets.QComboBox(self.group_settings)
        self.combobox_nvm_band.addItem("0")
        self.combobox_nvm_band.addItem("1")
        self.combobox_nvm_band.setGeometry(120, 480, 130, 40)
        self.combobox_nvm_band.setFont(self.font)
        self.combobox_nvm_band.setEnabled(False)

        label_common_port = QtWidgets.QLabel('Common Port:', self.group_settings)
        label_common_port.setGeometry(10, 530, 100, 40)
        label_common_port.setFont(self.font)
        self.combobox_common_port = QtWidgets.QComboBox(self.group_settings)
        self.combobox_common_port.addItem("Combine")
        self.combobox_common_port.addItem("Branch")
        self.combobox_common_port.setGeometry(120, 530, 130, 40)
        self.combobox_common_port.setFont(self.font)
        self.combobox_common_port.setEnabled(False)

        group_info = QtWidgets.QGroupBox("Info", self.central_widget)
        group_info.setGeometry(650,140,500,200)
        group_info.setFont(self.font)
        group_info.lower()
        layout_info = QtWidgets.QVBoxLayout(group_info)
        self.text_info = QtWidgets.QTextEdit(self.central_widget)
        self.text_info.setFont(self.font)
        self.text_info.setReadOnly(True)
        layout_info.addWidget(self.text_info)
        self.setLayout(layout_info)

        self.btn_run.setStyleSheet(style_button_disable)
        self.btn_abort.setStyleSheet(style_button_disable)
        self.btn_aim_connect.setStyleSheet(style_button_enable)
        self.btn_sg_connect.setStyleSheet(style_button_enable)
        self.btn_sa_connect.setStyleSheet(style_button_enable)
        self.btn_save_csv.setStyleSheet(style_button_enable)
        self.btn_load_csv.setStyleSheet(style_button_enable)

        self.btn_run.clicked.connect(self.action_btn_run)
        self.btn_abort.clicked.connect(self.action_btn_abort)
        self.btn_aim_connect.clicked.connect(self.action_btn_aim_connect)
        self.btn_sg_connect.clicked.connect(self.action_btn_sg_connect)
        self.btn_sa_connect.clicked.connect(self.action_btn_sa_connect)
        self.btn_load_csv.clicked.connect(self.action_btn_csv_load)
        self.btn_save_csv.clicked.connect(self.action_btn_csv_save)

    def set_params(self):
        self._params.test_items = self.options_test_item
        self._params.bandwidth = []
        for checkbox in self.checkboxes_bandwidth:
            if checkbox.isChecked():
                self._params.bandwidth.append((int)(checkbox.text().strip(" MHz")))
        self._params.evm_spec = (float)(self.combobox_evm_spec.currentText().strip("%"))
        self._params.pol = []
        if self.checkbox_pol_v.isChecked() is True:
            self._params.pol.append("v")
        if self.checkbox_pol_h.isChecked() is True:
            self._params.pol.append("h")
        self._params.side = self.combobox_side.currentText()
        self._params.lo = (float)(self.line_lo.text())
        self._params.lo_double = self.checkbox_lo_double.isChecked()
        self._params.sn = self.line_sn.text()
        self._params.angle_interval = (int)(self.line_angle_interval.text())
        self._params.mode = self.combobox_mode.currentText()
        self._params.nvm_band = self.combobox_nvm_band.currentText()
        self._params.common_port = self.combobox_common_port.currentText()

    def checkbox_state_changed(self, state):
        sender_checkbox = self.sender()

        # if state == 2:  # 2 表示勾選狀態
        #     print(f'Checkbox "{sender_checkbox.text()}" is checked')
        # else:
        #     print(f'Checkbox "{sender_checkbox.text()}" is unchecked')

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
        # self.dev()
        # return
        if self.extra_setting_check() is False:
            return

        self.label_timer.setText("0:0")
        self._sync.catr_abort = False
        self._sync.catr_pass = True
        self.set_params()
        self.save_config()
        self.text_info.clear()
        self.ui_behavior("run")
        self.timer_start()
        self._thread_catr_worker.start()

    def action_btn_abort(self):
        self.ui_behavior("abort")
        self._sync.catr_abort = True
        if self._thread_catr_worker.isRunning():
            dialog = message_dialog("Abort", "Aborting...", "blue", self)
            self.processevent_until_thread_finish()
            dialog.close()
        self.ui_behavior("abort_done")

    def action_btn_aim_connect(self):
        self.com = self.line_aim_com.text()
        self._params.product = self.combobox_product.currentText()
        product = self._params.product.lower()
        dialog = message_dialog("COM port", "Connecting...", "#056FE2", self)
        self.update_widget(self.btn_aim_connect, enable=False, text="Connecting...")
        self.update_widget(self.line_aim_com, enable=False)
        exception_occurred = False
        exception_info = ""
        try:
            self.aim_connected = self._catr_core.aim_connect(self.com, product)
        except Exception as e:
            exception_occurred = True
            exception_info = e

        if self.aim_connected is False or exception_occurred is True:
            popup_message_box("Error", "comport connecting error {}".format(exception_info))
            self.update_widget(self.btn_aim_connect, enable=True, text="Connect", style=style_button_enable)
            self.update_widget(self.line_aim_com, enable=True)
        else:
            self.update_widget(self.btn_aim_connect, enable=False, text="Connected", style=style_button_disable)
            self.update_widget(self.line_aim_com, enable=False)
            self.update_widget(self.combobox_product, enable=False)
            if product == "unicorn":
                self.update_widget(self.checkbox_lo_double, enable=True)
                self.update_widget(self.combobox_nvm_band, enable=True)
                self.update_widget(self.combobox_common_port, enable=True)
            self.device_check()
        dialog.close()

    def action_btn_aim_disconnect(self):
        if self.aim_connected is True:
            self.aim_connected = False
            dialog = message_dialog("COM port", "Disconnecting", "#056FE2", self)
            self.update_widget(self.btn_aim_connect, enable=False, text="Disconnecting...")
            self.update_widget(self.line_aim_com, enable=False)
            exception_occurred = False
            exception_info = ""
            
            try:
                self._catr_core.aim_disconnect()
            except Exception as e:
                exception_occurred = True
                exception_info = e
            if exception_occurred is True:
                popup_message_box("Error", "comport disconnecting error {}".format(exception_info))
                self.update_widget(self.btn_aim_connect, enable=False, text="Connected", style=style_button_disable)
                self.update_widget(self.line_aim_com, enable=False)
            else:
                self.update_widget(self.btn_aim_connect, enable=True, text="Connect", style=style_button_enable)
                self.update_widget(self.line_aim_com, enable=True)
                self.update_widget(self.combobox_product, enable=True)
            dialog.close()
    
    def action_btn_sg_connect(self):
        self.sg_resource_ip = self.line_sg_ip.text()
        dialog = message_dialog("SG", "Connecting...", "#056FE2", self)
        self.update_widget(self.btn_sg_connect, enable=False, text="Connecting...")
        self.update_widget(self.line_sg_ip, enable=False)
        exception_occurred = False
        exception_info = ""
        try: 
            self.sg_connected = self._catr_core.sg_connect(self.sg_resource_ip)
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
            self.sa_connected = self._catr_core.sa_connect(self.sa_resource_ip)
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

    def action_btn_csv_load(self):
        rtn_config_csv = self.read_csv_config()
        rtn_config_widgets = self.dict_config_ui_widgets()
        
        line_widgets = rtn_config_widgets["line"]
        combobox_widgets = rtn_config_widgets["combobox"]
        checkbox_widgets = rtn_config_widgets["checkbox"]
        
        for item in rtn_config_csv:
            if not rtn_config_csv[item]:
                continue
            for widget in line_widgets:
                if item == widget:
                    line_widgets[widget].setText(str(rtn_config_csv[item][0]))
                    continue    
            for widget in combobox_widgets:
                if item == widget:
                    combobox_widgets[widget].setCurrentText(str(rtn_config_csv[item][0]))
                    continue
            for widget in checkbox_widgets:
                if item == widget:
                    for config in rtn_config_csv[item]:
                        for ui_widget in checkbox_widgets[item]:
                            if config == ui_widget.text():
                                ui_widget.setChecked(True)
                                continue

    def action_btn_csv_save(self):
        self.save_config()
        log_path = pather.log_path()
        file_type = "CSV UTF-8 (*.csv)"
        filename, _ = QFileDialog.getSaveFileName(self, 'Save File', log_path, file_type)
        csv_lines = self.read_ui_config()
        if filename:
            with open(filename, 'w', newline='') as csv_file:
                csv_writer = csv.writer(csv_file)
                csv_writer.writerows(csv_lines)
        
    def ui_behavior(self, scenario):
        if scenario == "run":
            self.update_widget(self.group_test_item, enable=False)
            self.update_widget(self.group_bandwidth, enable=False)
            self.update_widget(self.group_settings, enable=False)
            self.update_widget(self.checkbox_logseq, enable=False)
            self.update_widget(self.btn_load_csv, enable=False, style=style_button_disable)
            self.update_widget(self.btn_save_csv, enable=False, style=style_button_disable)
            self.update_widget(self.btn_run, enable=False, style=style_button_disable)
            self.update_widget(self.btn_abort, enable=True, style=style_button_enable)
            self.update_widget(self.label_status, style=style_status_blue, text="Running")
        elif scenario == "run_done":
            self.update_widget(self.group_test_item, enable=True)
            self.update_widget(self.group_bandwidth, enable=True)
            self.update_widget(self.group_settings, enable=True)
            self.update_widget(self.checkbox_logseq, enable=True)
            self.update_widget(self.btn_load_csv, enable=True, style=style_button_enable)
            self.update_widget(self.btn_save_csv, enable=True, style=style_button_enable)
            self.update_widget(self.btn_run, enable=False, style=style_button_disable)
            self.update_widget(self.btn_abort, enable=False, style=style_button_disable)
            self.update_widget(self.checkbox_lo_double, enable=False)
            if self._sync.catr_abort is True:
                pass
            elif self._sync.catr_pass is True:
                self.update_widget(self.label_status, style=style_status_lightgreen, text="PASS")
            elif self._sync.catr_pass is False:
                self.update_widget(self.label_status, style=style_status_red, text="FAIL")
            self.timer_stop()
        elif scenario == "ready":
            self.update_widget(self.btn_run, enable=True, style=style_button_enable)
            self.update_widget(self.btn_abort, enable=False, style=style_button_disable)
            self.update_widget(self.label_status, style=style_status_lightblue, text="Ready")
        elif scenario == "init":
            self.update_widget(self.btn_run, enable=False, style=style_button_disable)
            self.update_widget(self.btn_abort, enable=False, style=style_button_disable)
            self.update_widget(self.label_status, style=style_status_lightgrey, text="Offline")
        elif scenario == "abort":
            self.update_widget(self.group_test_item, enable=False)
            self.update_widget(self.group_bandwidth, enable=False)
            self.update_widget(self.group_settings, enable=False)
            self.update_widget(self.checkbox_logseq, enable=False)
            self.update_widget(self.btn_load_csv, enable=False, style=style_button_disable)
            self.update_widget(self.btn_save_csv, enable=False, style=style_button_disable)
            self.update_widget(self.btn_run, enable=False, style=style_button_disable)
            self.update_widget(self.btn_abort, enable=False, style=style_button_disable)
            self.update_widget(self.label_status, style=style_status_orange, text="Aborting")
            self.timer_stop()
        elif scenario == "abort_done":
            self.update_widget(self.group_test_item, enable=True)
            self.update_widget(self.group_bandwidth, enable=True)
            self.update_widget(self.group_settings, enable=True)
            self.update_widget(self.checkbox_logseq, enable=True)
            self.update_widget(self.btn_load_csv, enable=True, style=style_button_enable)
            self.update_widget(self.btn_save_csv, enable=True, style=style_button_enable)
            self.update_widget(self.btn_run, enable=True, style=style_button_enable)
            self.update_widget(self.btn_abort, enable=False, style=style_button_disable)
            self.update_widget(self.label_status, style=style_status_orange, text="Abort")

    def device_check(self):
        if self.aim_connected is True and self.sg_connected is True and self.sa_connected is True:
            self.ui_behavior("ready")
        else:
            self.ui_behavior("init")

    def extra_setting_check(self):
        if self.checkbox_pol_h.isChecked() is False and self.checkbox_pol_v.isChecked() is False:
            popup_message_box("Error", "pol setting error")
            return False
        elif self.line_lo.text() == "":
            popup_message_box("Error", "LO setting error")
            return False
        elif self.line_sn.text() == "":
            popup_message_box("Error", "SN setting error")
            return False
        elif self.line_angle_interval.text() == "":
            popup_message_box("Error", "angle interval setting error")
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







