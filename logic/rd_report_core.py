import datetime
import os
import csv
import math
import random
import hashlib
import re
import time
import numpy as np
import math
from tool.logger import logger
from tool.pather import pather
from logic.ats_sync import ats_sync
from device.ats_nova import ats_nova
from device.ats_gelato_hoya import ats_gelato_hoya
from device.ats_switch import ats_switch
from device.ats_osp220 import ats_osp220
from device.ats_m9384b import ats_m9384b
from device.ats_n9042b import ats_n9042b


class rd_report_core(object):
    def __init__(self, aim_type=None):
        self._sync = ats_sync()
        self._logger = logger
        self._aim_type = aim_type
        self._aim_connect = False

        eis_n87 = -87
        bandwidth_400 = 400
        self._snr_n87 = round((eis_n87) - (10 * math.log(bandwidth_400 * (10**6), 10)) + 22 - 6 +174, 2)

        try:
            self._osp = ats_osp220()
        except Exception as e:
            self._logger.print("osp offline")

    def teardown(self):
        self.finish()

        try:
            self._aim.close()
        except:
            self._logger.seq("AiM close failed")

        try:
            self._switch.close()
        except:
            self._logger.print("switch close failed")

        try:
            self._osp.close()
        except:
            self._logger.print("OSP close failed")

        try:
            self._sg.close()
        except:
            self._logger.print("SG close failed")
        
        try:
            self._sa.close()
        except:
            self._logger.print("SA close failed")

    def finish(self):
        try:
            self._sg.end()
        except:
            self._logger.print("sg disable failed")

    def setup(self, gui_params):
        self._gui_params = gui_params
        self._logger.print("[core] gui_params={}".format(gui_params))
        self._gc_direction = gui_params["gc_direction"]
        self._tx_pol = gui_params["tx_pol"]
        self._rx_pol = gui_params["rx_pol"]
        self._freq_list = gui_params["freq_list"]
        self._es_table = gui_params["es_table"]
        self._sg_power_list = gui_params["sg_power_list"]
        self._eis_list = gui_params["eis_list"]
        self._atten_list = gui_params["atten_list"]
        self._tt_warmup = gui_params["tt_warmup"]
        self._tt_cooldwon = gui_params["tt_cooldown"]
        return True

    def write_aim_sn(self, sn):
        self._aim.write_aim_sn(sn)

    def action_aim_warmup(self, callback_info, timeout=300):
        target_temp=self._tt_warmup
        time_start = time.time()
        while time.time() - time_start < timeout:
            if self._sync.rr_abort is True:
                break
            aim_temp = self._aim.get_temperature()
            info = "aim warmup temp={}".format(aim_temp)
            self._logger.print(info)
            callback_info(info)
            if aim_temp >= target_temp:
                return True
            time.sleep(5)
        return False

    def action_aim_cooldown(self, callback_info, timeout=300):
        target_temp=self._tt_cooldwon
        time_start = time.time()
        while time.time() - time_start < timeout:
            if self._sync.rr_abort is True:
                break
            aim_temp = self._aim.get_temperature()
            info = "aim cooldown temp={}".format(aim_temp)
            self._logger.print(info)
            callback_info(info)
            if aim_temp <= target_temp:
                return True
            time.sleep(5)
        return False

    def action_aim(self, direction, lo, atten):
        self._aim.set_direction(direction)
        self._aim.set_lo(lo)
        self._aim.set_beam()
        self._aim.set_bfr_atten(direction, atten)

    def action_sg_power(self, sg_power, cable_loss):
        power = sg_power + cable_loss
        self._logger.seq("[SG]power({}) = sg_power({}) + cable_loss({})".format(power, sg_power, cable_loss))
        self._sg.generate({"amp": power})


    def calc_nf(self, freq, evm_db):
        dcn = 0
        snr = self._snr_n87
        found_evm = self.find_evm(None, freq)
        sg_snr = round(-20 * math.log(found_evm / 100, 10), 2)
        if snr < sg_snr and evm_db is not None:
            eevm = 20 * math.log((10**((-snr)/20) + dcn), 10)
            delta_nf = eevm - evm_db
            nf = 6 - delta_nf
            nf = round(nf, 2)
        else:
            nf = None
        return nf

    def action_sa_measure(self, direction, freq, sg_power, cable_loss):
        rtn = self._sa.measure_evm({"freq": freq})
        tx_power = rtn["power"]
        self._logger.seq("[SA]tx_power(actual sa measured value) = {}".format(tx_power))
        
        if tx_power is not None:
            cali_tx_power = round(tx_power - cable_loss, 2)
            self._logger.seq("[SA]cali_tx_power({}) = tx_power({}) - cable_loss({})".format(cali_tx_power, tx_power, cable_loss))
            gain = round(cali_tx_power - sg_power, 2)
            self._logger.seq("[SA]gain({}) = cali_tx_power({}) - sg_power({})".format(gain, cali_tx_power, sg_power))
            
        evm = round(rtn["evm"], 2)
        evm_db = round(20 * math.log10(evm / 100.0), 2)
        self._logger.seq("[SA]eirp = cali_tx_power = {}".format(cali_tx_power))
            
        rtn = {"evm": evm, "eirp": cali_tx_power, "gain": gain, "evm_db": evm_db, "sa_measured_power": round(tx_power, 2)}
        if direction == "rx":
            rtn["mop"] = rtn["eirp"]
            self._logger.seq("[SA]eirp = cali_tx_power = mop = {}".format(cali_tx_power))
            rtn.pop("eirp")
        return rtn

    def prerun(self, callback_info, target_temp=52):
        pass
        
    def run_temperature_sweep(self, callback_info):
        callback_info("Start Temperature Sweep Test")

        # TBC overall
        
        freq = self._freq_list[0]
        index = freq["index"]
        current_band = 1 if freq["rf"] > 26.2 else 0
        self._aim.recall_cal_data(index, current_band)
        self._aim.restart()
        sg_power = -25
        eis = -87
        results = []
        for direction in [self._direction_list[0]]:
            direction = direction.lower()
            self.action_aim(direction, freq["lo"], 0)
            if direction == "tx":
                self._sg.prepare_evm({"sgen_path": "D:\\CATR\\FR2_400M_TM3.1a_120k.sgen"})
                self._sa.prepare_evm({"sgen_path": "D:\\Users\\Instrument\\Documents\\NR5G\\state\\FR2_400M_TM3.1a_120k.state"})
                self._sg.generate({"freq": freq["if"]})
                self.action_aim_warmup(callback_info)
            else:
                self._sg.prepare_evm({"sgen_path": "D:\\CATR\\FR2_400M_TM1.1_120k.sgen"})
                self._sa.prepare_evm({"sgen_path": "D:\\Users\\Instrument\\Documents\\NR5G\\state\\FR2_400M_TM1.1_120k.state"})
                self._sg.generate({"freq": freq["rf"]})
                self.action_aim_cooldown(callback_info)
                    
            
            while self._sync.rr_ts_stop is False and self._sync.rr_abort is False:
                result = {}
                current_time = datetime.datetime.now()
                current_time = current_time.strftime("%Y_%m_%d_%H_%M_%S")
                result["time"] = current_time
                for pol in ["p45", "n45"]:
                    self._osp.path = pol
                    self._switch.port = "3" if pol == "n45" else "4"    
                    if direction == "tx":
                        self.action_sg_power(sg_power, self._gui_params["cable_loss_tx"][pol][str(freq["if"])])
                        result[pol] = self.action_sa_measure("tx", freq["rf"], sg_power, self._gui_params["cable_loss_tx"][pol][str(freq["rf"])])
                    else:
                        self.action_sg_power(eis, -self._gui_params["cable_loss_rx"][pol][str(freq["rf"])])
                        result[pol] = self.action_sa_measure("rx", freq["if"], eis, -self._gui_params["cable_loss_rx"][pol][str(freq["if"])])
                        result[pol]["nf"] = self.calc_nf(freq["rf"], result[pol]["evm_db"])
                result["temp"] = self._aim.get_temperature_all()
                results.append(result)
            self._sg.end()
            callback_info("End Temperature Sweep Test")
            return results


    def run_gain_calibration(self, callback_info):
        callback_info("Start Gain Calibration")
        results = {}
        direction = self._gui_params["gc_direction"]


        if direction == "tx":
            self._sg.prepare_evm({"sgen_path": "D:\\CATR\\FR2_400M_TM3.1a_120k.sgen"})
            self._sa.prepare_evm({"sgen_path": "D:\\Users\\Instrument\\Documents\\NR5G\\state\\FR2_400M_TM3.1a_120k.state"})
        else:
            self._sg.prepare_evm({"sgen_path": "D:\\CATR\\FR2_400M_TM1.1_120k.sgen"})
            self._sa.prepare_evm({"sgen_path": "D:\\Users\\Instrument\\Documents\\NR5G\\state\\FR2_400M_TM1.1_120k.state"})
        sg_power = -25
        eis = -57
        results[direction] = {}
        for pol in ["p45", "n45"]:
            self._osp.path = pol
            self._switch.port = "4" if pol == "n45" else "2"
            self._aim.reset_udc_atten(direction, pol)
        
        current_band = -1
        for freq in self._freq_list:
            if self._sync.rr_abort is True:
                return
            index = freq["index"]
            results[direction][index] = {}
            new_band = 1 if freq["rf"] > 26.2 else 0
            self._aim.recall_cal_data(index, new_band)
            if new_band != current_band:
                self._aim.save_config()
                self._aim.restart()
                current_band = new_band
            self.action_aim(direction, freq["lo"], 0)
            
            for pol in ["p45", "n45"]:
                results[direction][index][pol] = {}
                self._osp.path = pol
                self._switch.port = "4" if pol == "n45" else "2"
                
                if direction == "tx":
                    self._sg.generate({"freq": freq["if"]})
                    self.action_sg_power(sg_power, self._gui_params["cable_loss_tx"][pol][str(freq["if"])])
                    self.action_aim_warmup(callback_info)
                    rtn = self.action_sa_measure("tx", freq["rf"], sg_power, self._gui_params["cable_loss_tx"][pol][str(freq["rf"])])
                else:
                    self._sg.generate({"freq": freq["rf"]})
                    self.action_sg_power(eis, -self._gui_params["cable_loss_tx"][pol][str(freq["rf"])])
                    self.action_aim_cooldown(callback_info)
                    rtn = self.action_sa_measure("rx", freq["if"], eis, -self._gui_params["cable_loss_tx"][pol][str(freq["if"])])
                
                results[direction][index][pol]["gain"] = rtn["gain"]
                callback_info("{}_slot{}_{} = {}\n".format(direction, index, pol, results[direction][index][pol]))

        self._sg.end()

        for freq in self._freq_list:
            index = freq["index"]
            atten = results[direction][index]["n45"]["gain"] - results[direction][index]["p45"]["gain"]
            atten = round(atten)
            if atten > 0:
                self._aim.set_udc_atten(direction, "n45", atten, index)
                results[direction][index]["n45"]["atten"] = atten
                callback_info("{}_slot{}_n45 atten = {}".format(direction, index, atten))
                self._aim.set_udc_atten(direction, "p45", 0, index)
                results[direction][index]["p45"]["atten"] = 0
                callback_info("{}_slot{}_p45 atten = 0\n".format(direction, index))
            elif atten <= 0:
                self._aim.set_udc_atten(direction, "n45", 0, index)
                results[direction][index]["n45"]["atten"] = 0
                callback_info("{}_slot{}_n45 atten = 0".format(direction, index))
                self._aim.set_udc_atten(direction, "p45", -atten, index)
                results[direction][index]["p45"]["atten"] = atten
                callback_info("{}_slot{}_p45 atten = {}\n".format(direction, index, atten))
        self._aim.save_config()
                

        callback_info("End Gain Calibration")
        return results


    def run_tx(self, callback_info):
        callback_info("Start Tx Test")
        self._sg.prepare_evm({"sgen_path": "D:\\CATR\\FR2_400M_TM3.1a_120k.sgen"})
        self._sa.prepare_evm({"sgen_path": "D:\\Users\\Instrument\\Documents\\NR5G\\state\\FR2_400M_TM3.1a_120k.state"})
        results = {}
        current_band = -1
        for freq in self._freq_list:
            if self._sync.rr_abort is True:
                return
            index = freq["index"]
            new_band = 1 if freq["rf"] > 26.2 else 0
            self._aim.recall_cal_data(index, new_band)
            if new_band != current_band:
                self._aim.save_config()
                self._aim.restart()
                current_band = new_band
                
            results[index] = {}
            self._sg.generate({"freq": freq["if"]})
            for pol in self._tx_pol:
                if self._sync.rr_abort is True:
                    return
                results[index][pol] = {}
                self._osp.path = pol
                self._switch.port = "4" if pol == "n45" else "2"
                for atten in self._atten_list:
                    if self._sync.rr_abort is True:
                        return
                    results[index][pol][atten] = {}
                    oep = False
                    for index_p, sg_power in enumerate(self._sg_power_list):
                        callback_info("\n")
                        callback_info("freq={}, pol={}, atten={}, sg power={}".format(freq["rf"], pol, atten, sg_power))
                        
                        if self._sync.rr_abort is True:
                            return
                        
                        if oep is True:
                            results[index][pol][atten][index_p] = {"eirp": None, "gain": None, "evm": None}
                            continue
                        self.action_sg_power(sg_power, self._gui_params["cable_loss_tx"][pol][str(freq["if"])])
                        self.action_aim("tx", freq["lo"], round(atten * 2))
                        self.action_aim_warmup(callback_info)
                        rtn = results[index][pol][atten][index_p] = self.action_sa_measure("tx", freq["rf"], sg_power, self._gui_params["cable_loss_tx"][pol][str(freq["rf"])])
                        if rtn["evm"] is not None and rtn["evm"] > 5:
                            oep = True
                            results[index][pol][atten][index_p] = {"eirp": None, "gain": None, "evm": None}
                            callback_info("evm={} > 4%, skipped".format(rtn["evm"]))
                            continue
                        callback_info("result={}".format(results[index][pol][atten][index_p]))

        self._sg.end()
        callback_info("End Tx Test")
        return results

    def run_rx_gelato_hoya(self, callback_info):
        callback_info("\nStart Rx Test")
        bandwidth = 400
        self._sg.prepare_evm({"sgen_path": "D:\\CATR\\FR2_400M_TM1.1_120k.sgen"})
        self._sa.prepare_evm({"sgen_path": "D:\\Users\\Instrument\\Documents\\NR5G\\state\\FR2_400M_TM1.1_120k.state"})
        results = {}
        current_band = -1
        for freq in self._freq_list:
            if self._sync.rr_abort is True:
                return
            index = freq["index"]
            results[index] = {}
            self._sg.generate({"freq": freq["rf"]})
            for pol in [self._rx_pol]:
                self._logger.print("pol={}".format(pol))
                if self._sync.rr_abort is True:
                    return
                results[index][pol] = {}
                # self._osp.path = pol
                # self._switch.port = "3" if pol == "n45" else "4"
                evm_min = 999
                sg_power_evm_min = 999
                for atten in self._atten_list:
                    self._logger.print("atten={}".format(atten))
                    if self._sync.rr_abort is True:
                        return
                    results[index][pol][atten] = {}
                    over_sg = False
                    for index_p, eis in enumerate(self._eis_list):
                        self._logger.print("eis={}".format(eis))
                        if self._sync.rr_abort is True:
                            return
                        if over_sg is True:
                            results[index][pol][atten][eis] = {"mop": None, "gain": None, "evm": None, "snr": None, "sg_power": None, "sa_measured_power": None}
                            continue
                        # sg_power = eis - self._gui_params["cable_loss_rx"][pol][str(freq["rf"])]
                        sg_power = eis + 65
                        self._logger.print("sg_power={}".format(sg_power))
                        if sg_power > 5:
                            self._logger.print("sg limit reached eis={}, atten={}, sg_power={}".format(eis, atten, sg_power))
                            results[index][pol][atten][eis] = {"mop": None, "gain": None, "evm": None, "snr": None, "sg_power": None, "sa_measured_power": None}
                            over_sg = True
                            continue
                        # self.action_sg_power(eis, -self._gui_params["cable_loss_rx"][pol][str(freq["rf"])])
                        self.action_sg_power(eis, 65)
                        self.action_aim("rx", freq["lo"], round(atten * 2))
                        # rtn = results[index][pol][atten][eis] = self.action_sa_measure("rx", freq["if"], eis, -self._gui_params["cable_loss_rx"][pol][str(freq["if"])])
                        rtn = results[index][pol][atten][eis] = self.action_sa_measure("rx", freq["if"], eis, 0)
                        if rtn["evm"] is not None and rtn["evm"] < evm_min:
                            evm_min = rtn["evm"]
                            sg_power_evm_min = round(sg_power, 2)
                        results[index][pol][atten][eis]["snr"] = round(eis - (10 * math.log(bandwidth * (10**6), 10)) + 22 - 6 +174, 2)
                        results[index][pol][atten][eis]["sg_power"] = round(sg_power, 2)
                        callback_info("\nrf freq={}, pol={}, atten={}, eis={}".format(freq["rf"], pol, atten, eis))
                        callback_info("result={}".format(results[index][pol][atten][eis]))
                
                    

        self._sg.end()
        callback_info("\nEnd Rx Test")
        return results

    def run_rx(self, callback_info):
        if self._aim_type == "gelato_hoya":
            return self.run_rx_gelato_hoya(callback_info)
        callback_info("\nStart Rx Test")
        bandwidth = 400
        self._sg.prepare_evm({"sgen_path": "D:\\CATR\\FR2_400M_TM1.1_120k.sgen"})
        self._sa.prepare_evm({"sgen_path": "D:\\Users\\Instrument\\Documents\\NR5G\\state\\FR2_400M_TM1.1_120k.state"})
        results = {}
        current_band = -1
        for freq in self._freq_list:
            if self._sync.rr_abort is True:
                return
            index = freq["index"]
            new_band = 1 if freq["rf"] > 26.2 else 0
            self._aim.recall_cal_data(index, new_band)
            if new_band != current_band:
                self._aim.save_config()
                self._aim.restart()
                current_band = new_band

            results[index] = {}
            self._sg.generate({"freq": freq["rf"]})
            for pol in [self._rx_pol]:
                self._logger.print("pol={}".format(pol))
                if self._sync.rr_abort is True:
                    return
                results[index][pol] = {}
                self._osp.path = pol
                # self._switch.port = "3" if pol == "n45" else "4"
                evm_min = 999
                sg_power_evm_min = 999
                for atten in self._atten_list:
                    self._logger.print("atten={}".format(atten))
                    if self._sync.rr_abort is True:
                        return
                    results[index][pol][atten] = {}
                    over_sg = False
                    for index_p, eis in enumerate(self._eis_list):
                        self._logger.print("eis={}".format(eis))
                        if self._sync.rr_abort is True:
                            return
                        if over_sg is True:
                            results[index][pol][atten][eis] = {"mop": None, "gain": None, "evm": None, "snr": None, "sg_power": None, "sa_measured_power": None}
                            continue
                        sg_power = eis - self._gui_params["cable_loss_rx"][pol][str(freq["rf"])]
                        self._logger.print("sg_power={}".format(sg_power))
                        if sg_power > 5:
                            self._logger.print("sg limit reached eis={}, atten={}, sg_power={}".format(eis, atten, sg_power))
                            results[index][pol][atten][eis] = {"mop": None, "gain": None, "evm": None, "snr": None, "sg_power": None, "sa_measured_power": None}
                            over_sg = True
                            continue
                        self.action_sg_power(eis, -self._gui_params["cable_loss_rx"][pol][str(freq["rf"])])
                        self.action_aim("rx", freq["lo"], round(atten * 2))
                        self.action_aim_cooldown(callback_info)
                        rtn = results[index][pol][atten][eis] = self.action_sa_measure("rx", freq["if"], eis, -self._gui_params["cable_loss_rx"][pol][str(freq["if"])])
                        if rtn["evm"] is not None and rtn["evm"] < evm_min:
                            evm_min = rtn["evm"]
                            sg_power_evm_min = round(sg_power, 2)
                        results[index][pol][atten][eis]["snr"] = round(eis - (10 * math.log(bandwidth * (10**6), 10)) + 22 - 6 +174, 2)
                        results[index][pol][atten][eis]["sg_power"] = round(sg_power, 2)
                        callback_info("\nrf freq={}, pol={}, atten={}, eis={}".format(freq["rf"], pol, atten, eis))
                        callback_info("result={}".format(results[index][pol][atten][eis]))
                
                if evm_min is None or sg_power_evm_min is None:
                    info_line = "Fatal Error, evm_min={}, sg_power_evm_min={}".format(evm_min, sg_power_evm_min)
                    self._logger.seq(info_line)
                    callback_info(info_line)
                    self._sync.rr_abort = True
                    continue
                evm_sg = self.find_evm(sg_power_evm_min, freq["rf"])
                # evm_sg = 0
                info_line = "evm_min={}, evm_sg={}".format(evm_min, evm_sg)
                self._logger.seq(info_line)
                # callback_info(info_line)
                # dcn = math.sqrt((evm_min/100)**2 - (evm_sg/100)**2)
                # dcn = math.sqrt((evm_min/100)**2)
                dcn = 0
                results[index][pol]["dcn"] = dcn
                results[index][pol]["evm_sg"] = evm_sg
                info_line = "freq={}, pol={}, evm_sg={}, dcn={}".format(freq["rf"], pol, evm_sg, dcn)
                self._logger.print(info_line)
                # callback_info(info_line)
                for atten in self._atten_list:
                    if self._sync.rr_abort is True:
                        return
                    eis = -87
                    snr = results[index][pol][atten][eis]["snr"]
                    mop = results[index][pol][atten][eis]["mop"]
                        

                    found_evm = self.find_evm(results[index][pol][atten][eis]["sg_power"], freq["rf"])
                    sg_snr = round(-20 * math.log(found_evm / 100, 10), 2)
                    snr = results[index][pol][atten][eis]["snr"]
                    info_line = "nf check2: rf_freq={}, pol={}, atten={}, eis={}, mop={}, snr={}, found_evm={}, sg_snr={}".format(freq["rf"], pol, atten, eis, mop, snr, found_evm, sg_snr)
                    self._logger.print(info_line)
                    # callback_info(info_line)
                    if snr < sg_snr and results[index][pol][atten][eis]["evm_db"] is not None:
                        eevm = 20 * math.log((10**(-results[index][pol][atten][eis]["snr"]/20) + results[index][pol]["dcn"]), 10)
                        delta_nf = eevm - results[index][pol][atten][eis]["evm_db"]
                        nf = 6 - delta_nf
                        results[index][pol][atten][eis]["nf"] = round(nf, 2)
                        info_line = "nf calculation: rf_freq={}, pol={}, atten={}, eis={}, mop={}, snr={}, found_evm={}, sg_snr={}, eevm={}, delta_nf={}, nf={}".format(freq["rf"], pol, atten, eis, mop, snr, found_evm, sg_snr, eevm, delta_nf, nf)
                        self._logger.print(info_line)
                        # callback_info(info_line)
                    else:
                        info_line = "nf check2 continue, nf=none"
                        self._logger.print(info_line)
                        # callback_info(info_line)
                        results[index][pol][atten][eis]["nf"] = None

                    info_line = "\nfinal: rf freq={}, pol={}, atten={}, eis={}, mop={}, snr={}, nf={}".format(freq["rf"], pol, atten, eis, mop, snr, nf)
                    self._logger.print(info_line)
                    callback_info(info_line)

                    results[index][pol][atten]["nf_max"] = results[index][pol][atten][eis]["nf"]
                    

        self._sg.end()
        callback_info("\nEnd Rx Test")
        return results

    def find_evm(self, sg_power_target, freq):
        return self._es_table[str(freq)]

        es_table = self._gui_params["es_table"]

        self._logger.print("find_evm sg_power_target={}, freq={}".format(sg_power_target, freq))
                    

        sg_power_start = -31
        sg_power_end = 5
        sg_power_step = 1
        sg_power_list = list(np.arange(sg_power_start, sg_power_end + 0.001, sg_power_step))

        for sg_power in sg_power_list:
            if sg_power > sg_power_target:
                if (sg_power - sg_power_target) < (sg_power_start - sg_power + 1):
                    self._logger.print("find_evm self={}, freq={}, sg_power={}".format(sg_power_start, freq, sg_power))
                    return es_table[freq][sg_power]
                else:
                    self._logger.print("find_evm self={}, freq={}, sg_power={}".format(sg_power_start, freq, sg_power-1))
                    return es_table[freq][sg_power-1]
        

    def aim_connect(self, com, type="nova"):
        self._aim = None
        self._aim_type = type
        if self._aim_type == "nova":
            self._aim = ats_nova("COM" + str(com), 115200, 180)
        elif self._aim_type == "gelato_hoya":
            self._aim = ats_gelato_hoya("COM" + str(com), 115200, 180)
        if self._aim.open() is True:
            self._aim.rr_init()
            self._aim_connect = True
        else:
            self._aim_connect = False
        return self._aim_connect

    def aim_disconnect(self):
        self._aim.close()
        self._aim_connect = False

    def sg_connect(self, resource_ip = "192.168.17.70"):
        resource_name = "TCPIP0::{}::INSTR".format(resource_ip)
        try:
            self._sg = ats_m9384b(resource_name)
        except:
            self._logger.print("sg offline")
            return False
        else:
            return True
        
    def sa_connect(self, resource_ip = "192.168.17.68"):
        resource_name = "TCPIP0::{}::INSTR".format(resource_ip)
        try:
            self._sa = ats_n9042b(resource_name)
        except:
            self._logger.print("sa offline")
            return False
        else:
            return True

    def sg_disconnect(self):
        try:
            self._sg.close()
        except:
            self._logger.print("sg disconnect with errors")

    def sa_disconnect(self):
        try:
            self._sa.close()
        except:
            self._logger.print("sa disconnect with errors")

    def switch_connect(self, com):
        self._logger.print("switch_connect com={}".format(com))
        self._switch = ats_switch("COM" + str(com))
        try:
            self._switch.open()
        except:
            self._logger.print("switch offline")
            return False
        else:
            return True

    def switch_disconnect(self):
        self._switch.close()








