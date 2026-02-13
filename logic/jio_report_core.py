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
from device.ats_iqgig_5g import ats_iqgig_5g
from device.ats_iqxel_mx_v2 import ats_iqxel_mx_v2

#sg+6 
#sa+56

class jio_report_core(object):
    def __init__(self, aim_type=None):
        self._sync = ats_sync()
        self._logger = logger
        self._aim_type = aim_type
        self._aim_connect = False

        try:
            self._iqxel_mx = ats_iqxel_mx_v2()
        except:
            self._logger.print("iqxel_mx offline")
        
        try:
            self._iqgig_5g = ats_iqgig_5g()
        except:
            self._logger.print("iqgig_5g offline")
        

    def teardown(self):
        self.finish()

        try:
            self._aim.close()
        except:
            self._logger.seq("AiM close failed")

        try:
            self._iqxel_mx.close()
        except:
            self._logger.print("iqxel_mx close failed")
        
        try:
            self._iqgig_5g.close()
        except:
            self._logger.print("iqgig_5g close failed")


    def finish(self):
        try:
            self._sg.sg_disable()
        except:
            self._logger.print("sg disable failed")

    def setup(self, gui_params):
        self._gui_params = gui_params
        self._logger.print("[core] gui_params={}".format(gui_params))
        self._freq_list = gui_params["freq_list"]

        return True

    def action_aim_direction(self, direction):
        assert direction in ["tx", "rx"]
        self._aim.set_direction(direction)

    def action_inst_prepare(self):
        self._sg = None
        self._sa = None

        if self._current_test_item in ["6t", "7", "6t_p1db"]:
            self._sg = self._iqxel_mx
            self._sa = self._iqgig_5g
        elif self._current_test_item in ["6r", "6r_ip1"]:
            self._sg = self._iqgig_5g
            self._sa = self._iqxel_mx
        elif self._current_test_item in ["es"]:
            self._sg = self._iqgig_5g
            self._sa = self._iqgig_5g

        if self._sg is None or self._sa is None:
            return False

        if self._current_test_item in ["6t_p1db", "6r_ip1"]:
            self._sg.config_sg_cw()
            self._sa.config_sa_cw()
        elif self._current_test_item in ["es"]:
            self._sg.config_sg_es()
            self._sa.config_sa_es()
        else:
            self._sg.config_sg()
            self._sa.config_sa()
        return True

    def action_sg_freq(self, sg_freq):
        self._sg.config_sg_freq(sg_freq)

    def action_sa_freq(self, sa_freq):
        self._sa.config_sa_freq(sa_freq)

    def action_sg_power(self, sg_power, cable_loss):
        self._sg.config_sg_power(sg_power + cable_loss)

    def action_sa_measure(self, cable_loss):
        if self._current_test_item in ["6t_p1db", "6r_ip1"]:
            self._sa.measure_cw()
        elif self._current_test_item in ["6t", "7"]:
            self._sa.measure_twice()
        elif self._current_test_item in ["6r"]:
            self._sa.measure()
        else:
            self._logger.print("action_sa_measure exception")
            return None
        tx_power = self._sa.tx_power()
        if tx_power is not None:
            cali_tx_power = round(tx_power - cable_loss, 2) # loss: config["instru"]["eirp_offset"][direction][freq]
        if self._current_test_item in ["6t_p1db", "6r_ip1"]:
            evm = None
            evm_db = None
        else:
            evm = self._sa.evm()
            evm_db = self._sa.evmdb()
        rtn = {"evm": evm, "eirp": cali_tx_power, "evm_db": evm_db}
        if self._current_test_item == "6r":
            sfl = self._sa.sfl()
            rtn["sfl"] = sfl
        return rtn

    def action_aim_warmup(self, target_temp, timeout=300):
        time_start = time.time()
        while time.time() - time_start < timeout:
            if self._sync.jr_abort is True:
                break
            aim_temp = self._aim.get_temperature()
            self._logger.print("aim warmup temp={}".format(aim_temp))
            if aim_temp >= target_temp:
                return True
            time.sleep(5)
        return False

    def action_aim_attenuation(self, direction, atten):
        self._aim.set_attenuation(direction, atten)

    def action_aim_lo(self, lo):
        self._aim.set_lo(lo)

    def prerun(self, callback_info, target_temp=52):
        if self._current_test_item in ["6t", "7", "6t_p1db"]:
            self._current_dirrection = "tx"
            self.action_aim_direction("tx")
            callback_info("AiM warmup Start")
            if self.action_aim_warmup(target_temp) is False:
                callback_info("AiM warmup failed")
                return False
            self._logger.print("AiM warmup passed")
            callback_info("AiM warmup passed")
        elif self._current_test_item in ["es"]:
            pass
        else:
            self._current_dirrection = "rx"
            self.action_aim_direction("rx")
        return self.action_inst_prepare()

    def tune_eirp(self, if_freq, rf_freq, pol, sg_base_power, target_eirp):
        eirp = 0
        sg_power = round(sg_base_power, 2)
        while True:
            self.action_sg_power(sg_power, self._gui_params["cable_loss"][if_freq])
            rtn = self.action_sa_measure(self._gui_params["cable_loss"][rf_freq][pol])
            eirp = rtn["eirp"]
            self._logger.print("tune eirp up: sg={}, eirp={}".format(sg_power, eirp))
            if eirp > target_eirp:
                break
            else:
                sg_power = sg_power + 0.9
            if sg_power + self._gui_params["cable_loss"][if_freq] > 5:
                self._logger.print("tune eirp failed: sg={}, eirp={}".format(sg_power, eirp))
                return round(sg_power, 2)
        while eirp > (target_eirp + 0.1):
            sg_power = sg_power - 0.1
            self.action_sg_power(sg_power, self._gui_params["cable_loss"][if_freq])
            rtn = self.action_sa_measure(self._gui_params["cable_loss"][rf_freq][pol])
            eirp = rtn["eirp"]
            self._logger.print("tune eirp down: sg={}, eirp={}".format(sg_power, eirp))
        self._logger.print("tune eirp final: sg={}, eirp={}".format(sg_power, eirp))
        return round(sg_power, 2)
                        
    def run_6t_p1db(self, callback_info):
        self._current_test_item = "6t_p1db"
        if self.prerun(callback_info) is False:
            return None
        atten_list = self._gui_params["6t"]["atten_list"]      
        self.results6t_p1db = {}
        for freq_index in range(len(self._freq_list)):
            if_freq = self._freq_list[freq_index]["if"]
            rf_freq = self._freq_list[freq_index]["rf"]
            lo = self._freq_list[freq_index]["lo"]
            self.action_aim_lo(lo)
            self.results6t_p1db[rf_freq] = {}
            self.action_sg_freq(if_freq)
            self.action_sa_freq(rf_freq)
            for pol in self._gui_params["pol_list"]:
                self.results6t_p1db[rf_freq][pol] = {}
                b_over_module_range = False
                for atten in atten_list:
                    self.results6t_p1db[rf_freq][pol][atten] = {}
                    if b_over_module_range is True:
                        p1db = "NA"
                        info_line = "rf_freq={}, pol={}, atten={}, p1db={}".format(rf_freq, pol, atten, p1db)
                        self._logger.seq(info_line)
                        callback_info(info_line)
                        self.results6t_p1db[rf_freq][pol][atten]["p1db"] = p1db
                        continue

                    self.action_aim_attenuation(self._current_dirrection, atten)
                    sg_power_base = -15
                    sg_power_act = sg_power_base + self._gui_params["cable_loss"][if_freq]
                    self.action_sg_power(sg_power_base, self._gui_params["cable_loss"][if_freq])
                    rtn = self.action_sa_measure(self._gui_params["cable_loss"][rf_freq][pol])
                    eirp_base = rtn["eirp"]
                    gain_base = round(eirp_base - sg_power_base, 2)
                    self._logger.print("running p1db sg_power_base={}, sg_power_act={}, eirp_base={}, gain_base={}".format(sg_power_base, sg_power_act, eirp_base, gain_base))
                    
                    index = 1
                    p1db = -999
                    while True:
                        if self._sync.jr_abort is True:
                            return
                        sg_power = sg_power_base + index
                        sg_power_act = sg_power + self._gui_params["cable_loss"][if_freq]
                        if sg_power >= -5:
                            callback_info("[over_module_range]")
                            b_over_module_range = True
                            p1db = "NA"
                            self._logger.print("running p1db over module range, sg_power={}".format(sg_power))
                            self.action_sg_power(sg_power_base, self._gui_params["cable_loss"][if_freq])
                            break
                        if sg_power_act > 5:
                            p1db = "NA"
                            self._logger.print("running p1db over Inst range")
                            break
                        
                        self.action_sg_power(sg_power, self._gui_params["cable_loss"][if_freq])
                        rtn = self.action_sa_measure(self._gui_params["cable_loss"][rf_freq][pol])
                        eirp = rtn["eirp"]
                        gain = round(eirp - sg_power, 2)
                        self._logger.print("running p1db sg_power={}, sg_power_act={}, eirp={}, gain={}".format(sg_power, sg_power_act, eirp, gain))
                        gain_drop = gain_base - gain
                        if gain_drop >= 1:
                            p1db = eirp
                            self._logger.print("running p1db result={}".format(p1db))
                            break
                        index = index + 1
                    info_line = "rf_freq={}, pol={}, atten={}, p1db={}".format(rf_freq, pol, atten, p1db)
                    self._logger.seq(info_line)
                    callback_info(info_line)
                    self.results6t_p1db[rf_freq][pol][atten]["p1db"] = p1db
                    self.action_sg_power(sg_power_base, self._gui_params["cable_loss"][if_freq])
        self.finish()
        return self.results6t_p1db

    
        

    def run_6t(self, callback_info):
        self._current_test_item = "6t"
        if self.prerun(callback_info) is False:
            return None
        



        # return None





        atten_list = self._gui_params["6t"]["atten_list"]      
        self.results6t = {}
        for freq_index in range(len(self._freq_list)):
            if_freq = self._freq_list[freq_index]["if"]
            rf_freq = self._freq_list[freq_index]["rf"]
            callback_info("\n----6t freq={}----\n".format(rf_freq))
            lo = self._freq_list[freq_index]["lo"]
            self.action_aim_lo(lo)
            self.results6t[rf_freq] = {}
            self.action_sg_freq(if_freq)
            self.action_sa_freq(rf_freq)
            for pol in self._gui_params["pol_list"]:
                self.results6t[rf_freq][pol] = {}
                for atten in atten_list:
                    self.results6t[rf_freq][pol][atten] = {}
                    self.action_aim_attenuation(self._current_dirrection, atten)
                    sg_power_base = self.tune_eirp(if_freq, rf_freq, pol, -20, self._gui_params["6t"]["eirp_base"])
                    self.results6t[rf_freq][pol][atten]["sg_power_base"] = sg_power_base
                    index = 0
                    for sg_power in [sg_power_base - i for i in range(self._gui_params["6t"]["eirp_count"])]:
                        if self._sync.jr_abort is True:
                            return
                        self.action_sg_power(sg_power, self._gui_params["cable_loss"][if_freq])
                        rtn = self.action_sa_measure(self._gui_params["cable_loss"][rf_freq][pol])
                        rtn["gain"] = round(rtn["eirp"] - sg_power, 2)
                        self.results6t[rf_freq][pol][atten][index] = rtn
                        info_line = "index={}, rf_freq={}, pol={}, atten={}, sg_power={}, result={}".format(index, rf_freq, pol, atten, sg_power, rtn)
                        self._logger.seq(info_line)
                        callback_info(info_line)
                        index = index + 1
        self.finish()
        return self.results6t

    def run_6r(self, callback_info):
        self._current_test_item = "6r"
        if self.prerun(callback_info) is False:
            return None

        # return None
        
        atten_list = self._gui_params["6r"]["atten_list"]      
        self.results6r = {}
        for freq_index in range(len(self._freq_list)):
            if_freq = self._freq_list[freq_index]["if"]
            rf_freq = self._freq_list[freq_index]["rf"]
            callback_info("\n----6r freq={}----\n".format(rf_freq))
            lo = self._freq_list[freq_index]["lo"]
            self.action_aim_lo(lo)
            self.results6r[rf_freq] = {}
            self.action_sg_freq(rf_freq)
            self.action_sa_freq(if_freq)
            for pol in self._gui_params["pol_list"]:
                self.results6r[rf_freq][pol] = {}
                evm_min = 999
                sg_power_evm_min = 999
                for atten in atten_list:
                    self.results6r[rf_freq][pol][atten] = {}
                    self.action_aim_attenuation(self._current_dirrection, atten)
                    over_sg = False
                    for eis in self._gui_params["6r"]["eis_list"]:
                        if self._sync.jr_abort is True:
                            return
                        if over_sg is True:
                            self.results6r[rf_freq][pol][atten][eis] = {"mop": None, "gain": None, "evm": None, "sfl": None, "snr": None, "sg_power": None}
                            continue
                        sg_power = eis - self._gui_params["cable_loss"][rf_freq][pol]

                        if sg_power > 5:
                            self._logger.print("sg limit reached eis={}, atten={}, sg_power={}".format(eis, atten, sg_power))
                            self.results6r[rf_freq][pol][atten][eis] = {"mop": None, "gain": None, "evm": None, "sfl": None, "snr": None, "sg_power": None}
                            over_sg = True
                            continue



                        self.action_sg_power(eis, -self._gui_params["cable_loss"][rf_freq][pol])
                        rtn = self.action_sa_measure(-self._gui_params["cable_loss"][if_freq])
                        rtn["mop"] = rtn["eirp"]
                        rtn.pop("eirp")
                        rtn["gain"] = round(rtn["mop"] - eis, 2)
                        if rtn["evm"] is not None and rtn["evm"] < evm_min:
                            evm_min = rtn["evm"]
                            sg_power_evm_min = round(sg_power, 2)

                        rtn["snr"] = round(eis - (10 * math.log(320 * (10**6), 10)) + 22 - 6 +174, 2)
                        rtn["sg_power"] = round(sg_power, 2)
                        
                        self.results6r[rf_freq][pol][atten][eis] = rtn
                        info_line = "rf_freq={}, pol={}, atten={}, eis={}, result={}".format(rf_freq, pol, atten, eis, rtn)
                        self._logger.seq(info_line)
                        callback_info(info_line)
                if evm_min is None or sg_power_evm_min is None:
                    info_line = "Fatal Error, evm_min={}, sg_power_evm_min={}".format(evm_min, sg_power_evm_min)
                    self._logger.seq(info_line)
                    callback_info(info_line)
                    self._sync.jr_abort = True
                    continue

                callback_info("\n----6r nf freq={}----\n".format(rf_freq))
                evm_sg = self.find_evm(sg_power_evm_min, rf_freq)
                dcn = math.sqrt((evm_min/100)**2 - (evm_sg/100)**2)
                self.results6r[rf_freq][pol]["dcn"] = dcn
                self.results6r[rf_freq][pol]["evm_sg"] = evm_sg
                info_line = "rf_freq={}, pol={}, atten={}, evm_sg={}, dcn={}".format(rf_freq, pol, atten, evm_sg, dcn)
                self._logger.print(info_line)
                callback_info(info_line)
                for atten in atten_list:
                    for eis in self._gui_params["6r"]["eis_list"]:
                        snr = self.results6r[rf_freq][pol][atten][eis]["snr"]
                        mop = self.results6r[rf_freq][pol][atten][eis]["mop"]
                        info_line = "nf check1: rf_freq={}, pol={}, atten={}, eis={}, mop={}, snr={}".format(rf_freq, pol, atten, eis, mop, snr)
                        self._logger.print(info_line)
                        callback_info(info_line)
                        if self._sync.jr_abort is True:
                            return
                        if self.results6r[rf_freq][pol][atten][eis]["snr"] is None:
                            self.results6r[rf_freq][pol][atten][eis]["nf"] = None
                            info_line = "nf check1 continue, nf=none"
                            self._logger.print(info_line)
                            callback_info(info_line)
                            continue
                        found_evm = self.find_evm(self.results6r[rf_freq][pol][atten][eis]["sg_power"], rf_freq)
                        sg_snr = round(-20 * math.log(found_evm / 100, 10), 2)
                        snr = self.results6r[rf_freq][pol][atten][eis]["snr"]
                        # if snr < sg_snr and self.results6r[rf_freq][pol][atten][eis]["mop"] > -30 and self.results6r[rf_freq][pol][atten][eis]["evm_db"] is not None:
                        info_line = "nf check2: rf_freq={}, pol={}, atten={}, eis={}, mop={}, snr={}, found_evm={}, sg_snr={}".format(rf_freq, pol, atten, eis, mop, snr, found_evm, sg_snr)
                        self._logger.print(info_line)
                        callback_info(info_line)
                        if snr < sg_snr and self.results6r[rf_freq][pol][atten][eis]["evm_db"] is not None:
                            eevm = 20 * math.log((10**(-self.results6r[rf_freq][pol][atten][eis]["snr"]/20) + self.results6r[rf_freq][pol]["dcn"]), 10)
                            delta_nf = eevm - self.results6r[rf_freq][pol][atten][eis]["evm_db"]
                            nf = 6 - delta_nf
                            self.results6r[rf_freq][pol][atten][eis]["nf"] = round(nf, 2)
                            info_line = "nf calculation: rf_freq={}, pol={}, atten={}, eis={}, mop={}, snr={}, found_evm={}, sg_snr={}, eevm={}, delta_nf={}, nf={}".format(rf_freq, pol, atten, eis, mop, snr, found_evm, sg_snr, eevm, delta_nf, nf)
                            self._logger.print(info_line)
                            callback_info(info_line)
                        else:
                            info_line = "nf check2 continue, nf=none"
                            self._logger.print(info_line)
                            callback_info(info_line)
                            self.results6r[rf_freq][pol][atten][eis]["nf"] = None

                        info_line = "nf final: rf_freq={}, pol={}, atten={}, eis={}, mop={}, snr={}, nf={}".format(rf_freq, pol, atten, eis, mop, snr, nf)
                        self._logger.print(info_line)
                        callback_info(info_line)
                    nf_max = -9999
                    self.results6r[rf_freq][pol][atten]["nf_max"] = None
                    for eis in self._gui_params["6r"]["eis_list"]:
                        if self.results6r[rf_freq][pol][atten][eis]["nf"] is None:
                            continue
                        if self.results6r[rf_freq][pol][atten][eis]["nf"] > nf_max:
                            nf_max = self.results6r[rf_freq][pol][atten][eis]["nf"]
                            self.results6r[rf_freq][pol][atten]["nf_max"] = nf_max
                    info_line = "nf max: rf_freq={}, pol={}, atten={}, nf_max={}".format(rf_freq, pol, atten, nf_max)
                    self._logger.print(info_line)
                    callback_info(info_line)

                        


                
        self.finish()
        return self.results6r

    def find_evm(self, sg_power_target, freq):
        es_table = self._gui_params["6r"]["es_table"]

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
        
    def run_es(self, callback_info):
        self._current_test_item = "es"
        if self.prerun(callback_info) is False:
            return None

        
        self.results_es = {}
        for freq_index in range(len(self._freq_list)):
            rf_freq = self._freq_list[freq_index]["rf"]
            self.results_es[rf_freq] = {}
            self.action_sg_freq(rf_freq)
            self.action_sa_freq(rf_freq)
            for sg_power in self._gui_params["es"]["sg_power_list"]:
                if self._sync.jr_abort is True:
                    return
                self.action_sg_power(sg_power, 0)
                rtn = self.action_sa_measure(0)
                self.results_es[rf_freq][sg_power] = rtn
                info_line = "rf_freq={}, sg_power={}, result={}".format(rf_freq, sg_power, rtn)
                self._logger.seq(info_line)
                callback_info(info_line)
        self.finish()
        return self.results_es

    def run_6r_ip1(self, callback_info):
        self._current_test_item = "6r_ip1"
        if self.prerun(callback_info) is False:
            return None

        atten_list = self._gui_params["6r"]["atten_list"]      
        self.results6r_ip1 = {}
        for freq_index in range(len(self._freq_list)):
            if_freq = self._freq_list[freq_index]["if"]
            rf_freq = self._freq_list[freq_index]["rf"]
            lo = self._freq_list[freq_index]["lo"]
            self.action_aim_lo(lo)
            self.results6r_ip1[rf_freq] = {}
            self.action_sg_freq(rf_freq)
            self.action_sa_freq(if_freq)
            for pol in self._gui_params["pol_list"]:
                self.results6r_ip1[rf_freq][pol] = {}
                for atten in atten_list:
                    self.results6r_ip1[rf_freq][pol][atten] = {}
                    self.action_aim_attenuation(self._current_dirrection, atten)
                    sg_power_base = -60
                    sg_power_act = sg_power_base - self._gui_params["cable_loss"][rf_freq][pol]
                    self.action_sg_power(sg_power_base, -self._gui_params["cable_loss"][rf_freq][pol])
                    rtn = self.action_sa_measure(-self._gui_params["cable_loss"][if_freq])
                    eirp_base = rtn["eirp"]
                    gain_base = round(eirp_base - sg_power_base, 2)
                    self._logger.print("running ip1 sg_power_base={}, sg_power_act={}, eirp_base={}, gain_base={}".format(sg_power_base, sg_power_act, eirp_base, gain_base))
                    
                    index = 1
                    ip1 = -999
                    while True:
                        if self._sync.jr_abort is True:
                            return

                        sg_power = sg_power_base + index
                        sg_power_act = sg_power - self._gui_params["cable_loss"][rf_freq][pol]
                        if sg_power_act > 10:
                            ip1 = "NA"
                            self._logger.print("running ip1 over range")
                            break
                        
                        self.action_sg_power(sg_power, -self._gui_params["cable_loss"][rf_freq][pol])
                        rtn = self.action_sa_measure(-self._gui_params["cable_loss"][if_freq])
                        eirp = rtn["eirp"]
                        gain = round(eirp - sg_power, 2)
                        self._logger.print("running ip1 sg_power={}, sg_power_act={}, eirp={}, gain={}".format(sg_power, sg_power_act, eirp, gain))
                        gain_drop = gain_base - gain
                        if gain_drop >= 1:
                            ip1 = sg_power
                            self._logger.print("running ip1 result={}".format(ip1))
                            break
                        index = index + 1
                    info_line = "rf_freq={}, pol={}, atten={}, ip1={}".format(rf_freq, pol, atten, ip1)
                    self._logger.seq(info_line)
                    callback_info(info_line)
                    self.results6r_ip1[rf_freq][pol][atten]["ip1"] = ip1
                    self.action_sg_power(sg_power_base, self._gui_params["cable_loss"][if_freq])

        self.finish()
        return self.results6r_ip1

    def run_7(self, callback_info):
        self._current_test_item = "7"
        if self.prerun(callback_info, 52) is False:
            return None
        
        atten_list = self._gui_params["7"]["atten_list"]
        sg_power_list = self._gui_params["7"]["sg_power_list"]
        self.action_inst_prepare()
        self.results7 = {}
        for freq_index in range(len(self._freq_list)):
            if_freq = self._freq_list[freq_index]["if"]
            rf_freq = self._freq_list[freq_index]["rf"]
            callback_info("\n----7 freq={}----\n".format(rf_freq))
            lo = self._freq_list[freq_index]["lo"]
            self.action_aim_lo(lo)
            self.results7[rf_freq] = {}
            self.action_sg_freq(if_freq)
            self.action_sa_freq(rf_freq)
            for pol in self._gui_params["pol_list"]:
                self.results7[rf_freq][pol] = {}
                for atten in atten_list:
                    self.results7[rf_freq][pol][atten] = {}
                    self.action_aim_attenuation(self._current_dirrection, atten)
                    oep = False
                    for sg_power in sg_power_list:
                        if self._sync.jr_abort is True:
                            return
                        if oep is True:
                            self.results7[rf_freq][pol][atten][sg_power] = {"eirp": None, "gain": None, "evm": None}
                            continue
                        self.action_sg_power(sg_power, self._gui_params["cable_loss"][if_freq])
                        rtn = self.action_sa_measure(self._gui_params["cable_loss"][rf_freq][pol])
                        if rtn["evm"] is not None and rtn["evm"] > 4:
                            oep = True
                            self.results7[rf_freq][pol][atten][sg_power] = {"eirp": None, "gain": None, "evm": None}
                            continue
                        rtn["gain"] = round(rtn["eirp"] - sg_power, 2)
                        self.results7[rf_freq][pol][atten][sg_power] = rtn
                        info_line = "rf_freq={}, pol={}, atten={}, sg_power={}, result={}".format(rf_freq, pol, atten, sg_power, rtn)
                        self._logger.print(info_line)
                        callback_info(info_line)
        self.finish()
        return self.results7

    def aim_connect(self, com, type="nova"):
        self._aim = None
        self._aim_type = type
        if self._aim_type == "nova":
            self._aim = ats_nova("COM" + str(com), 115200, 180)
        if self._aim.open() is True:
            self._aim.jr_init()
            self._aim_connect = True
        else:
            self._aim_connect = False
        return self._aim_connect

    def aim_disconnect(self):
        self._aim.close()
        self._aim_connect = False

