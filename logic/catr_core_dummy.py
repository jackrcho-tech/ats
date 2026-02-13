import time
import datetime
import math
from tool.logger import logger
from device.ats_ats1800c import ats_1800c
from device.ats_osp220 import ats_osp220
from device.ats_m9384b import ats_m9384b
from device.ats_n9042b import ats_n9042b
from device.ats_gelato import ats_gelato

AIM_COM = 5
TEMP = 60
# FREQ_DUT = "26" # for gelato
FREQ_DUT = "28" # for iris 
fe40_v = "(@F01M01(0116), F01M02(0011), F01M02(0012))"
fe40_h = "(@F01M01(0115), F01M01(0016), F01M02(0011), F01M02(0012))"


INSTRUMENT_CONFIG = [
    {"sa":{"freq":"26.7"}, "dut_v":{"sg":{"freq":"5.3", "amp":"-10"}, "power":""}, "dut_h":{"sg":{"freq":"5.3", "amp":"-10"}, "power":""}, "loss":{"osp_v":"63.58", "osp_h":"65.95"}}, # for iris
    {"sa":{"freq":"28"}, "dut_v":{"sg":{"freq":"4", "amp":"-10"}, "power":""}, "dut_h":{"sg":{"freq":"4", "amp":"-10"}, "power":""}, "loss":{"osp_v":"64.39", "osp_h":"66.9"}},
    {"sa":{"freq":"29.3"}, "dut_v":{"sg":{"freq":"2.7", "amp":"-10"}, "power":""}, "dut_h":{"sg":{"freq":"2.7", "amp":"-10"}, "power":""}, "loss":{"osp_v":"64.59", "osp_h":"66.86"}},
    # {"sa":{"freq":"24.5"}, "dut_v":{"sg":{"freq":"2.9", "amp":"-10"}, "power":""}, "dut_h":{"sg":{"freq":"2.9", "amp":"-10"}, "power":""}, "loss":{"osp_v":"61.95", "osp_h":"66.49"}}, # for gelato
    # {"sa":{"freq":"26"}, "dut_v":{"sg":{"freq":"4.4", "amp":"-10"}, "power":""}, "dut_h":{"sg":{"freq":"4.4", "amp":"-10"}, "power":""}, "loss":{"osp_v":"62.54", "osp_h":"64.95"}},
    # {"sa":{"freq":"27.3"}, "dut_v":{"sg":{"freq":"5.7", "amp":"-10"}, "power":""}, "dut_h":{"sg":{"freq":"5.7", "amp":"-10"}, "power":""}, "loss":{"osp_v":"63.52", "osp_h":"66.17"}}
]

ACTION_CONFIG = [
    {"dut":{"polv":"1", "polh":"0"}, "osp":fe40_v},
    {"dut":{"polv":"1", "polh":"0"}, "osp":fe40_h},
    {"dut":{"polv":"0", "polh":"1"}, "osp":fe40_h},
    {"dut":{"polv":"0", "polh":"1"}, "osp":fe40_v},
]

SCAN_CONFIG = [
            {"azim":"-180", "elev":"0", "beam":"1"},
            {"azim":"-180", "elev":"15", "beam":"2"},
            {"azim":"-180", "elev":"30", "beam":"10"},
            {"azim":"-180", "elev":"45", "beam":"22"},
            {"azim":"-180", "elev":"60", "beam":"42"},
            {"azim":"-180", "elev":"-15", "beam":"6"},
            {"azim":"-180", "elev":"-30", "beam":"16"},
            {"azim":"-180", "elev":"-45", "beam":"32"},
            {"azim":"-180", "elev":"-60", "beam":"54"},
            {"azim":"-90", "elev":"15", "beam":"4"},
            {"azim":"-90", "elev":"30", "beam":"13"},
            {"azim":"-90", "elev":"45", "beam":"27"},
            {"azim":"-90", "elev":"60", "beam":"48"},
            {"azim":"-90", "elev":"-15", "beam":"8"},
            {"azim":"-90", "elev":"-30", "beam":"19"},
            {"azim":"-90", "elev":"-45", "beam":"37"},
            {"azim":"-90", "elev":"-60", "beam":"60"},
        ]

WAVEFORM_CONFIG = [
            # {"bandwidth":"100M", "waveform":"TM3.1"}, 
            # {"bandwidth":"400M", "waveform":"TM3.1"}, # for measuring power dynamic range 
            # {"bandwidth":"100M", "waveform":"TM3.1a"}, 
            # {"bandwidth":"400M", "waveform":"TM3.1a"}, 
            {"bandwidth":"400M", "waveform":"TM1.1"} # for scan eirp beam
        ]


class catr_core_dummy(object):
    def __init__(self):
        pass

    def initiate(self):
        self._logger = logger
        self._catr.reset()
        self._the_aim.initialize_catr()
        self.aim_check_temp(TEMP)
        if (self.tune_power() == 0):
            print("EVM is out of range")
            self.stop_instrument()
            return False
        return True

    def aim_connect(self, com):
        self._the_aim = ats_gelato("COM" + str(com))
        if self._the_aim.open() is True:
            return True
        return False
    
    def aim_measure_temp(self):
        rtn = self._the_aim.write_and_read("aim_r_awmf_temp")
        rtn = rtn.split("\r\n")
        result = rtn[6].replace(":", " ").split()
        return (float)(result[4]) 
    
    def aim_check_temp(self, temp):
        aim_temp = self.aim_measure_temp()
        print("aim_temp: {}".format(aim_temp))
        while aim_temp < temp:
            aim_temp = self.aim_measure_temp()
            print("aim_temp: {}\n wait for aim get to 60 Celcius".format(aim_temp))
            time.sleep(10)
    
    def sgsa_init(self, filename_sg = "FR2_400M_TM3.1_120k", filename_sa = "FR2_400M_TM3.1_120k"):
        sg_path_config = {}
        sa_path_config = {}
        sg_path_config["sgen_path"] = "D:\\CATR\\{}.sgen".format(filename_sg)
        sa_path_config["sgen_path"] = "D:\\Users\\Instrument\\Documents\\NR5G\\state\\{}.state".format(filename_sa)
        self._sg.prepare(sg_path_config)
        self._sa.prepare_catr(sa_path_config)
    
    def tune_power(self, bandwidth = "400M", waveform = "TM3.1", beam_scan = None, power_evm_sacn = None): #"FR2_400M_TM3.1_120k"
        rtn = {}
        dict_rtn = {}
        evm_min = 0
        if waveform == "TM3.1" or waveform == "TM1.1":
            evm_max = 6
        elif waveform == "TM3.1a" or waveform == "TM1.1a":
            evm_max = 3.5
        if beam_scan is None:
            power_reduce = 1
        elif beam_scan is True:
            power_reduce = 2
        if power_evm_sacn is None:
            power_max = "1"
        elif power_evm_sacn is True:
            power_max = "3"  

        filename_sg = "FR2_{}_{}_120k".format(bandwidth, waveform)
        filename_sa = "FR2_{}_{}_120k".format(bandwidth, waveform)
        self.reset_catr_pos()
        self.sgsa_init(filename_sg, filename_sa)
        for config in ACTION_CONFIG:
            dict_rtn["osp"] = config["osp"]
            dict_rtn["dut_v"] = config["dut"]["polv"]
            dict_rtn["dut_h"] = config["dut"]["polh"]
            self._osp.set_path(dict_rtn["osp"])
            self._the_aim.set_phase_beam(FREQ_DUT, dict_rtn["dut_v"], FREQ_DUT,  dict_rtn["dut_h"])
            
            if config["osp"] == fe40_v and config["dut"]["polv"] == "1":
                for instru_config in INSTRUMENT_CONFIG:
                    dict_rtn["sa"] = instru_config["sa"]
                    instru_config["dut_v"]["sg"]["amp"] = "-10"
                    self._sg.generate(instru_config["dut_v"]["sg"])
                    rtn = self._sa.measure(dict_rtn["sa"])
                    print("SA measure: {}".format(rtn))
                    if rtn["evm"] > evm_max or rtn["evm"] < evm_min:
                        print("EVM range: {} ~ {}%".format(evm_min, evm_max))
                        return 0
                    while rtn["evm"] < evm_max:
                        if instru_config["dut_v"]["sg"]["amp"] == power_max:
                            print("SG: {}, amp range: -10 ~ +1 dBm".format(instru_config["dut_v"]["sg"]))
                            break
                        instru_config["dut_v"]["sg"]["amp"] = (str)((int)(instru_config["dut_v"]["sg"]["amp"]) + 1)
                        self._sg.generate(instru_config["dut_v"]["sg"])
                        rtn = self._sa.measure(instru_config["sa"])
                        print("SG: {}, SA measure: {}".format(instru_config["dut_v"]["sg"], rtn))
                    instru_config["dut_v"]["sg"]["amp"] = (str)((int)(instru_config["dut_v"]["sg"]["amp"]) - power_reduce)
                    dict_rtn["sg"] = instru_config["dut_v"]["sg"]
                    self._sg.generate(dict_rtn["sg"])
                    rtn = self._sa.measure(dict_rtn["sa"])
                    instru_config["dut_v"]["power"] = (str)(rtn["power"])
                    
            elif config["osp"] == fe40_h and config["dut"]["polh"] == "1":
                for instru_config in INSTRUMENT_CONFIG:
                    dict_rtn["sa"] = instru_config["sa"]
                    instru_config["dut_h"]["sg"]["amp"] = "-10"
                    self._sg.generate(instru_config["dut_h"]["sg"])
                    rtn = self._sa.measure(dict_rtn["sa"])
                    print("SA measure: {}".format(rtn))
                    if rtn["evm"] > evm_max or rtn["evm"] < evm_min:
                        print("EVM range: {} ~ {}%".format(evm_min, evm_max))
                        return 0
                    while rtn["evm"] < evm_max:
                        if instru_config["dut_h"]["sg"]["amp"] == power_max:
                            print("SG: {}, amp range: -10 ~ +1 dBm".format(instru_config["dut_h"]["sg"]))
                            break
                        instru_config["dut_h"]["sg"]["amp"] = (str)((int)(instru_config["dut_h"]["sg"]["amp"]) + 1)
                        self._sg.generate(instru_config["dut_h"]["sg"])
                        rtn = self._sa.measure(dict_rtn["sa"])
                        print("SG: {}, SA measure: {}".format(instru_config["dut_h"]["sg"], rtn))
                    instru_config["dut_h"]["sg"]["amp"] = (str)((int)(instru_config["dut_h"]["sg"]["amp"]) - power_reduce)
                    dict_rtn["sg"] = instru_config["dut_h"]["sg"]
                    self._sg.generate(dict_rtn["sg"])
                    rtn = self._sa.measure(dict_rtn["sa"])
                    instru_config["dut_h"]["power"] = (str)(rtn["power"])
            else:
                continue
        self._sg.end()
        print("Freq Config:{}".format(INSTRUMENT_CONFIG))

    def reset_catr_pos(self):
        self._catr.set_elev_pos(0)
        time.sleep(45)
        self._catr.set_azim_pos(-180)
        time.sleep(45)
        
    def gen_azi_ele_seq(self):
        self.azi_seq = []
        self.ele_seq = []
        for azi in range(-180, 165+1, 15):
            self.azi_seq.append(azi)
        for ele in range(0, 180+1, 15):
            self.ele_seq.append(ele)
    
    def write_csv_result(self):
        self._logger.csv(self.csv_info, self.csv_time, self._list_csv)

    def stop_instrument(self):
        self.reset_catr_pos()
        self._the_aim.set_phase_beam(FREQ_DUT, 0, FREQ_DUT, 0)
        self._sg.end()

    def power_calculator(self, array_input):
        power_list = []
        for instru_index in range(len(INSTRUMENT_CONFIG)):
            point_cnt = 0
            power_sum_by_freq = 0
            for azim_index, azim_config in enumerate(array_input):
                if azim_index == 1:
                    elev_start = 1 + instru_index * len(self.ele_seq)
                    elev_end = (instru_index + 1) * len(self.ele_seq)
                    for elev_index in range(elev_start, elev_end + 1):
                        point_cnt += 1
                        power = 10 ** (azim_config[elev_index] / 10)
                        power_sum_by_freq = power_sum_by_freq + power
                elif azim_index > 1: 
                    elev_start = 2 + instru_index * len(self.ele_seq)
                    elev_end = instru_index * len(self.ele_seq) + len(self.ele_seq) -1
                    for elev_index in range(elev_start, elev_end + 1):
                        point_cnt += 1
                        power = 10 ** (azim_config[elev_index] / 10)
                        power_sum_by_freq = power_sum_by_freq + power
            
            power = 10 * (math.log10((power_sum_by_freq) / point_cnt))
            power_list.append([INSTRUMENT_CONFIG[instru_index]["sa"]["freq"], power])
        return power_list
    
    def measure_ota_base_station_output_pwr(self): 
        self.gen_azi_ele_seq()
        start_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")

        if (self.tune_power() == 0):
            print("EVM is out of range")
            self.stop_instrument()
            end_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
            print("start: {}, end: {}".format(start_time, end_time))
            return
        self.sgsa_init(filename_sg="FR2_400M_TM1.1_120k", filename_sa="ChanPwr_400M_TM1.1")
        for config in ACTION_CONFIG:
            rtn_dict = {}
            rtn_dict["osp"] = config["osp"]
            rtn_dict["dut_polv"] = config["dut"]["polv"]
            rtn_dict["dut_polh"] = config["dut"]["polh"]
            if rtn_dict["osp"] == fe40_v:
                osp = "v"
            elif rtn_dict["osp"] == fe40_h:
                osp = "h"
            current_time = datetime.datetime.now()
            csv_time = current_time.strftime("%Y_%m_%d_%H_%M_%S")
            self.csv_info = "TM1.1_osp_{}_dut_polv_{}_polh_{}".format(osp, rtn_dict["dut_polv"], rtn_dict["dut_polh"])
            self.csv_time = csv_time
            self._list_csv = []
            self._list_csv.append(["EIRP"])
            self._list_csv[0].extend(self.ele_seq * len(INSTRUMENT_CONFIG))
            
            self._osp.set_path(rtn_dict["osp"])
            self._the_aim.set_phase_beam(FREQ_DUT, rtn_dict["dut_polv"], FREQ_DUT, rtn_dict["dut_polh"])
            self.reset_catr_pos()
            
            for index_azim, pos_azim in enumerate(self.azi_seq):
                self._catr.set_azim_pos(pos_azim)
                time.sleep(20)
                if index_azim % 2 == 0: 
                    list_elev = [pos_azim] + [None] * len(INSTRUMENT_CONFIG) * len(self.ele_seq)
                    for index_elev, pos_elev in enumerate(self.ele_seq):
                        self._catr.set_elev_pos(pos_elev)
                        time.sleep(20)
                        # print("azim:{}, elev:{}".format(pos_azim, pos_elev))
                        for instru_index, instru_config in enumerate(INSTRUMENT_CONFIG):
                            if rtn_dict["osp"] == fe40_v:
                                rtn_dict["loss"] = (float)(instru_config["loss"]["osp_v"])
                            elif rtn_dict["osp"] == fe40_h:
                                rtn_dict["loss"] = (float)(instru_config["loss"]["osp_h"])
                            if rtn_dict["dut_polv"] == "1":
                                rtn_dict["amp"] = instru_config["dut_v"]["sg"]
                            elif rtn_dict["dut_polv"] == "0":
                                rtn_dict["amp"] = instru_config["dut_h"]["sg"]
                            rtn_dict["sa"] = instru_config["sa"]
                            self._sg.generate(rtn_dict["amp"])
                            result = self._sa.measure_transmit_pwr(rtn_dict["sa"])
                            result = result + rtn_dict["loss"]
                            insert_index = instru_index * len(self.ele_seq) + index_elev
                            list_elev[insert_index + 1] = result        
                elif index_azim % 2 == 1:
                    list_elev = [pos_azim]
                    rev_list_elev = [None] * len(INSTRUMENT_CONFIG) * len(self.ele_seq)
                    for index_elev, pos_elev in enumerate(self.ele_seq[::-1]):
                        self._catr.set_elev_pos(pos_elev)
                        time.sleep(20)
                        # print("azim:{}, elev:{}".format(pos_azim, pos_elev))
                        for instru_index, instru_config in enumerate(INSTRUMENT_CONFIG[::-1]):
                            if rtn_dict["osp"] == fe40_v:
                                rtn_dict["loss"] = (float)(instru_config["loss"]["osp_v"])
                            elif rtn_dict["osp"] == fe40_h:
                                rtn_dict["loss"] = (float)(instru_config["loss"]["osp_h"])
                            if rtn_dict["dut_polv"] == "1":
                                rtn_dict["amp"] = instru_config["dut_v"]["sg"]
                            elif rtn_dict["dut_polv"] == "0":
                                rtn_dict["amp"] = instru_config["dut_h"]["sg"]
                            rtn_dict["sa"] = instru_config["sa"]
                            self._sg.generate(rtn_dict["amp"])
                            result = self._sa.measure_transmit_pwr(rtn_dict["sa"])
                            result = result + rtn_dict["loss"]
                            insert_index = instru_index * len(self.ele_seq) + index_elev
                            rev_list_elev[insert_index] = result
                    rev_list_elev = rev_list_elev[::-1]
                    list_elev.extend(rev_list_elev)
                # print("list elev:{}".format(list_elev))
                self._list_csv.append(list_elev)
            trp_rtn = self.power_calculator(self._list_csv)
            self._list_csv.extend(trp_rtn)
            self.write_csv_result()
        end_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
        print("start: {}, end: {}".format(start_time, end_time))
        self.stop_instrument()

    def measure_ota_adjacent_channel_leakage_pwr_ratio(self): 
        self.initiate()
        self.gen_azi_ele_seq()
        start_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
        self.result_list_acp = []
        if (self.tune_power() == 0):
            print("EVM is out of range")
            self.stop_instrument()
            end_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
            print("start: {}, end: {}".format(start_time, end_time))
            return
        self.sgsa_init(filename_sg="FR2_400M_TM1.1_120k", filename_sa="ACP_400M_LNA_TM1.1")
        
        for index_config, config in enumerate(ACTION_CONFIG):
            rtn_dict = {}
            rtn_dict["osp"] = config["osp"]
            rtn_dict["dut_polv"] = config["dut"]["polv"]
            rtn_dict["dut_polh"] = config["dut"]["polh"]

            if rtn_dict["osp"] == fe40_v:
                osp = "v"
            elif rtn_dict["osp"] == fe40_h:
                osp = "h"
            current_time = datetime.datetime.now()
            csv_time = current_time.strftime("%Y_%m_%d_%H_%M_%S")
            self.csv_info = "TM1.1_osp_{}_dut_polv_{}_polh_{}".format(osp, rtn_dict["dut_polv"], rtn_dict["dut_polh"])
            self.csv_time = csv_time
            self._list_csv = []
            list_eirp = []
            list_eirp.append(["EIRP"])
            list_eirp[0].extend(self.ele_seq * len(INSTRUMENT_CONFIG))
            list_lower_acp = []
            list_lower_acp.append(["Lower_ACP"])
            list_lower_acp[0].extend(self.ele_seq * len(INSTRUMENT_CONFIG))
            list_upper_acp = []
            list_upper_acp.append(["Upper_ACP"])
            list_upper_acp[0].extend(self.ele_seq * len(INSTRUMENT_CONFIG))
            
            list_result = [config]
            list_result.append(["TRP", "Lower_ACP", "Upper_ACP"])

            self._osp.set_path(rtn_dict["osp"])
            self._the_aim.set_phase_beam(FREQ_DUT, rtn_dict["dut_polv"], FREQ_DUT, rtn_dict["dut_polh"])
            self.reset_catr_pos()
            
            for index_azim, pos_azim in enumerate(self.azi_seq):
                self._catr.set_azim_pos(pos_azim)
                print("azim pos:{}".format(pos_azim))
                time.sleep(20)
                if index_azim % 2 == 0: 
                    list_elev_eirp = [pos_azim] + [None] * len(INSTRUMENT_CONFIG) * len(self.ele_seq)
                    list_elev_lower_acp = [pos_azim] + [None] * len(INSTRUMENT_CONFIG) * len(self.ele_seq)
                    list_elev_upper_acp = [pos_azim] + [None] * len(INSTRUMENT_CONFIG) * len(self.ele_seq)
                    for index_elev, pos_elev in enumerate(self.ele_seq):
                        print("elev pos:{}".format(pos_elev))
                        self._catr.set_elev_pos(pos_elev)
                        time.sleep(20)
                        for instru_index, instru_config in enumerate(INSTRUMENT_CONFIG):
                            if rtn_dict["osp"] == fe40_v:
                                rtn_dict["loss"] = (float)(instru_config["loss"]["osp_v"])
                            elif rtn_dict["osp"] == fe40_h:
                                rtn_dict["loss"] = (float)(instru_config["loss"]["osp_h"])
                            self._sg.generate(instru_config["sg"])
                            result = self._sa.measure_acp(instru_config["sa"])
                            result["ref_power"] = result["ref_power"] + rtn_dict["loss"]
                            result["abs_lower_acp"] = result["abs_lower_acp"] + rtn_dict["loss"]
                            result["abs_upper_acp"] = result["abs_upper_acp"] + rtn_dict["loss"]
                    
                            insert_index = instru_index * len(self.ele_seq) + index_elev
                            list_elev_eirp[insert_index + 1] = result["ref_power"]
                            list_elev_lower_acp[insert_index + 1] = result["abs_lower_acp"]
                            list_elev_upper_acp[insert_index + 1] = result["abs_upper_acp"]
                            

                elif index_azim % 2 == 1:
                    list_elev_eirp = [pos_azim]
                    list_elev_lower_acp = [pos_azim]
                    list_elev_upper_acp = [pos_azim]
                    rev_list_elev_eirp = [None] * len(INSTRUMENT_CONFIG) * len(self.ele_seq)
                    rev_list_elev_lower_acp = [None] * len(INSTRUMENT_CONFIG) * len(self.ele_seq)
                    rev_list_elev_upper_acp = [None] * len(INSTRUMENT_CONFIG) * len(self.ele_seq)

                    for index_elev, pos_elev in enumerate(self.ele_seq[::-1]):
                        self._catr.set_elev_pos(pos_elev)
                        time.sleep(20)
                        for instru_index, instru_config in enumerate(INSTRUMENT_CONFIG[::-1]):
                            if rtn_dict["osp"] == fe40_v:
                                rtn_dict["loss"] = (float)(instru_config["loss"]["osp_v"])
                            elif rtn_dict["osp"] == fe40_h:
                                rtn_dict["loss"] = (float)(instru_config["loss"]["osp_h"])
            
                            self._sg.generate(instru_config["sg"])
                            result = self._sa.measure_acp(instru_config["sa"])
                            result["ref_power"] = result["ref_power"] + rtn_dict["loss"]
                            result["abs_lower_acp"] = result["abs_lower_acp"] + rtn_dict["loss"]
                            result["abs_upper_acp"] = result["abs_upper_acp"] + rtn_dict["loss"]
                            
                            insert_index = instru_index * len(self.ele_seq) + index_elev
                            rev_list_elev_eirp[insert_index] = result["ref_power"]
                            rev_list_elev_lower_acp[insert_index] = result["abs_lower_acp"]
                            rev_list_elev_upper_acp[insert_index] = result["abs_upper_acp"]

                    rev_list_elev_eirp = rev_list_elev_eirp[::-1]
                    rev_list_elev_lower_acp = rev_list_elev_lower_acp[::-1]
                    rev_list_elev_upper_acp = rev_list_elev_upper_acp[::-1]
                    
                    list_elev_eirp.extend(rev_list_elev_eirp)
                    list_elev_lower_acp.extend(rev_list_elev_lower_acp)
                    list_elev_upper_acp.extend(rev_list_elev_lower_acp)

                list_eirp.append(list_elev_eirp)
                list_lower_acp.append(list_elev_lower_acp)
                list_upper_acp.append(list_elev_upper_acp)

            rtn_trp = self.power_calculator(list_eirp)
            rtn_lower_acp = self.power_calculator(list_lower_acp)
            rtn_upper_acp = self.power_calculator(list_upper_acp)
            self._list_csv = list_eirp + rtn_trp + list_lower_acp + rtn_lower_acp + list_upper_acp + rtn_upper_acp

            self.result_list_acp.append({"config": config})
            self.result_list_acp[index_config]["trp"] = {str(pair[0]): str(pair[1]) for pair in rtn_trp}
            self.result_list_acp[index_config]["lower_acp"] = {str(pair[0]): str(pair[1]) for pair in rtn_lower_acp}
            self.result_list_acp[index_config]["upper_acp"] = {str(pair[0]): str(pair[1]) for pair in rtn_upper_acp}
            
            self.write_csv_result()
        self.calculate_aclr_result()
        end_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
        print("start: {}, end: {}".format(start_time, end_time))
        self.stop_instrument()

    def calculate_aclr_result(self):
        csv_list = [["config"] + ["lower_acp", "trp", "upper_acp"] * len(INSTRUMENT_CONFIG)]
        for acp_index, acp_config in enumerate(self.result_list_acp): 
            _list = [acp_config["config"]]
            for instru_index in range(len(INSTRUMENT_CONFIG)):
                freq = INSTRUMENT_CONFIG[instru_index]["sa"]["freq"]
                _list.extend([self.result_list_acp[acp_index]["lower_acp"][freq], self.result_list_acp[acp_index]["trp"][freq], self.result_list_acp[acp_index]["upper_acp"][freq]])
            csv_list.append(_list)
        print("self.result_list_acp:{}".format(self.result_list_acp))
        for instru_index in range(len(INSTRUMENT_CONFIG)):
            freq = INSTRUMENT_CONFIG[instru_index]["sa"]["freq"]

            print("freq:{}".format(freq))
            print("lower acp[0]:{}".format(self.result_list_acp[0]["lower_acp"][freq]))
            print("lower acp[1]:{}".format(self.result_list_acp[1]["lower_acp"][freq]))

            dutv_lower_acp = 10 * math.log10(10 ** (float(self.result_list_acp[0]["lower_acp"][freq]) / 10) + 10 ** (float(self.result_list_acp[1]["lower_acp"][freq]) / 10))
            dutv_trp = 10 * math.log10(10 ** (float(self.result_list_acp[0]["trp"][freq]) / 10) + 10 ** (float(self.result_list_acp[1]["trp"][freq]) / 10))
            dutv_upper_acp = 10 * math.log10(10 ** (float(self.result_list_acp[0]["upper_acp"][freq]) / 10) + 10 ** (float(self.result_list_acp[1]["upper_acp"][freq]) / 10))
            
            duth_lower_acp = 10 * math.log10(10 ** (self.result_list_acp[2]["lower_acp"][freq] / 10) + 10 ** (self.result_list_acp[3]["lower_acp"][freq] / 10))
            duth_trp = 10 * math.log10(10 ** (self.result_list_acp[2]["trp"][freq] / 10) + 10 ** (self.result_list_acp[3]["trp"][freq] / 10))
            duth_upper_acp = 10 * math.log10(10 ** (self.result_list_acp[2]["upper_acp"][freq] / 10) + 10 ** (self.result_list_acp[3]["upper_acp"][freq] / 10))
            
            lower_aclr_v = dutv_trp - dutv_lower_acp
            upper_aclr_v = dutv_trp - dutv_upper_acp
            lower_aclr_h = duth_trp - duth_lower_acp
            upper_aclr_h = duth_trp - duth_upper_acp
            _list = [[str(INSTRUMENT_CONFIG[instru_index]["sa"]["freq"]), "lower_acp", "trp", "upper_acp"], 
                     ["dutv", dutv_lower_acp, dutv_trp, dutv_upper_acp],
                     ["duth", duth_lower_acp, duth_trp, duth_upper_acp],
                     ["aclrv", lower_aclr_v, "", upper_aclr_v], 
                     ["aclrh", lower_aclr_h, "", upper_aclr_h], 
                    ]
            csv_list.extend(_list)
        self.write_aclr_summary_csv(csv_list)

    def write_aclr_summary_csv(self, csv_list):
        csv_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
        csv_title = "ACLR_summary"
        self._logger.csv(csv_title, csv_time, csv_list)

    def measure_radiated_transmit_pwr(self): 
        self._logger.seq("measure radiated transmit power")
        self.initiate()
        start_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
        if (self.tune_power() == 0):
            print("EVM is out of range")
            self.stop_instrument()
            end_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
            print("start: {}, end: {}".format(start_time, end_time))
            return
        
        self.sgsa_init(filename_sg="FR2_400M_TM1.1_120k", filename_sa="ChanPwr_400M_TM1.1")
        for config in ACTION_CONFIG:
            rtn_dict = {}
            rtn_dict["osp"] = config["osp"]
            rtn_dict["dut_polv"] = config["dut"]["polv"]
            rtn_dict["dut_polh"] = config["dut"]["polh"]
            self._osp.set_path(rtn_dict["osp"])
            self._the_aim.set_phase_beam(FREQ_DUT, rtn_dict["dut_polv"], FREQ_DUT, rtn_dict["dut_polh"])
            for instru_config in INSTRUMENT_CONFIG:
                self._sg.generate(instru_config["sg"])
                transmit_pwr = self._sa.measure_transmit_pwr(instru_config["sa"])
                print("config:{}\r\nfreq:{}\r\ntransmit power:{}".format(config, instru_config["sa"]["freq"], transmit_pwr))
                self._logger.seq("config:{}\r\nfreq:{}\r\ntransmit power:{}".format(config, instru_config["sa"]["freq"], transmit_pwr))
        end_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
        print("start: {}, end: {}".format(start_time, end_time))
        self.stop_instrument()

    def measure_ota_transmitter_transient_period(self):
        self._logger.seq("measure OTA transmitter transient period")
        self.initiate()
        start_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
        if (self.tune_power() == 0):
            print("EVM is out of range")
            self.stop_instrument()
            end_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
            print("start: {}, end: {}".format(start_time, end_time))
            return
        
        self.sgsa_init(filename_sg="FR2_400M_TM1.1_120k", filename_sa="OnOff_400M_TM1.1")
        for config in ACTION_CONFIG:
            rtn_dict = {}
            rtn_dict["osp"] = config["osp"]
            rtn_dict["dut_polv"] = config["dut"]["polv"]
            rtn_dict["dut_polh"] = config["dut"]["polh"]
            if (config["osp"] == fe40_v and config["dut"]["polv"] == "1") or (config["osp"] == fe40_h and config["dut"]["polh"] == "1"): 
                self._osp.set_path(rtn_dict["osp"])
                self._the_aim.set_phase_beam(FREQ_DUT, rtn_dict["dut_polv"], FREQ_DUT, rtn_dict["dut_polh"])
                for instru_config in INSTRUMENT_CONFIG:
                    self._sg.generate(instru_config["sg"])
                    transient_result = self._sa.measure_transient_period(instru_config["sa"])
                    print("config:{}\r\nfreq:{}".format(config, instru_config["sa"]["freq"]))
                    print("off power:{}, ramp up:{}, ramp down:{}".format(transient_result["off_pwr"], transient_result["ramp_up"], transient_result["ramp_down"]))
                    self._logger.seq("config:{}\r\nfreq:{}".format(config, instru_config["sa"]["freq"]))
                    self._logger.seq("off power:{}, ramp up:{}, ramp down:{}".format(transient_result["off_pwr"], transient_result["ramp_up"], transient_result["ramp_down"]))
        end_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
        print("start: {}, end: {}".format(start_time, end_time))
        self.stop_instrument()

    def measure_ota_freq_error(self):
        self._logger.seq("measure OTA frequency error")
        self.initiate()
        start_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
        if (self.tune_power() == 0):
            print("EVM is out of range")
            self.stop_instrument()
            end_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
            print("start: {}, end: {}".format(start_time, end_time))
            return
        
        self.sgsa_init(filename_sg="FR2_400M_TM3.1_120k", filename_sa="FR2_400M_TM3.1_120k")
        for config in ACTION_CONFIG:
            rtn_dict = {}
            rtn_dict["osp"] = config["osp"]
            rtn_dict["dut_polv"] = config["dut"]["polv"]
            rtn_dict["dut_polh"] = config["dut"]["polh"]
            if (config["osp"] == fe40_v and config["dut"]["polv"] == "1") or (config["osp"] == fe40_h and config["dut"]["polh"] == "1"): 
                self._osp.set_path(rtn_dict["osp"])
                self._the_aim.set_phase_beam(FREQ_DUT, rtn_dict["dut_polv"], FREQ_DUT, rtn_dict["dut_polh"])
                for instru_config in INSTRUMENT_CONFIG:
                    self._sg.generate(instru_config["sg"])
                    freq_error = self._sa.measure_freq_error(instru_config["sa"])
                    print("config:{}\r\nfreq:{}".format(config, instru_config["sa"]["freq"]))
                    print("freq error:{}".format(freq_error))
                    self._logger.seq("config:{}\r\nfreq:{}".format(config, instru_config["sa"]["freq"]))
                    self._logger.seq("freq error:{}".format(freq_error))
        end_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
        print("start: {}, end: {}".format(start_time, end_time))
        self.stop_instrument()
                    
    def measure_ota_modulation_quality(self):
        self._logger.seq("measure OTA modulation quality")
        self.initiate()
        start_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
        if (self.tune_power() == 0):
            print("EVM is out of range")
            self.stop_instrument()
            end_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
            print("start: {}, end: {}".format(start_time, end_time))
            return
        
        self.sgsa_init(filename_sg="FR2_400M_TM3.1_120k", filename_sa="FR2_400M_TM3.1_120k")
        for config in ACTION_CONFIG:
            rtn_dict = {}
            rtn_dict["osp"] = config["osp"]
            rtn_dict["dut_polv"] = config["dut"]["polv"]
            rtn_dict["dut_polh"] = config["dut"]["polh"]
            if (config["osp"] == fe40_v and config["dut"]["polv"] == "1") or (config["osp"] == fe40_h and config["dut"]["polh"] == "1"): 
                self._osp.set_path(rtn_dict["osp"])
                self._the_aim.set_phase_beam(FREQ_DUT, rtn_dict["dut_polv"], FREQ_DUT, rtn_dict["dut_polh"])
                for instru_config in INSTRUMENT_CONFIG:
                    self._sg.generate(instru_config["sg"])
                    modulation_quality = self._sa.meausure_modulation_quality(instru_config["sa"])
                    print("config:{}\r\nfreq:{}".format(config, instru_config["sa"]["freq"]))
                    print("modulation qualuty:{}".format(modulation_quality))
                    self._logger.seq("config:{}\r\nfreq:{}".format(config, instru_config["sa"]["freq"]))
                    self._logger.seq("modulation qualuty:{}".format(modulation_quality))
        end_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
        print("start: {}, end: {}".format(start_time, end_time))
        self.stop_instrument()

    def meausre_ota_occupied_bandwidth(self):
        self._logger.seq("measure OTA occupied bandwidth")
        self.initiate()
        start_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
        if (self.tune_power() == 0):
            print("EVM is out of range")
            self.stop_instrument()
            end_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
            print("start: {}, end: {}".format(start_time, end_time))
            return
        
        self.sgsa_init(filename_sg="FR2_400M_TM1.1_120k", filename_sa="OBW_400M_TM1.1")
        for config in ACTION_CONFIG:
            rtn_dict = {}
            rtn_dict["osp"] = config["osp"]
            rtn_dict["dut_polv"] = config["dut"]["polv"]
            rtn_dict["dut_polh"] = config["dut"]["polh"]
            if (config["osp"] == fe40_v and config["dut"]["polv"] == "1") or (config["osp"] == fe40_h and config["dut"]["polh"] == "1"): 
                self._osp.set_path(rtn_dict["osp"])
                self._the_aim.set_phase_beam(FREQ_DUT, rtn_dict["dut_polv"], FREQ_DUT, rtn_dict["dut_polh"])
                for instru_config in INSTRUMENT_CONFIG:
                    self._sg.generate(instru_config["sg"])
                    obw = self._sa.measure_occupied_bandwidth(instru_config["sa"])
                    print("config:{}\r\nfreq:{}".format(config, instru_config["sa"]["freq"]))
                    print("occupied bandwidth:{}".format(obw))
                    self._logger.seq("config:{}\r\nfreq:{}".format(config, instru_config["sa"]["freq"]))
                    self._logger.seq("occupied bandwidth:{}".format(obw))
        end_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
        print("start: {}, end: {}".format(start_time, end_time))
        self.stop_instrument()

    def scan_eirp_beam(self):
        start_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
        for config_waveform in WAVEFORM_CONFIG: 
            rtn_dict = {}
            csv_list = [["Frequency", "dut_v", "dut_h"]]
            freq_colname = []
            for instru_config in INSTRUMENT_CONFIG:
                rtn_dict["sa"] = instru_config["sa"]["freq"]
                rtn_dict["amp_dutv"] = instru_config["dut_v"]["sg"]["amp"]
                rtn_dict["amp_duth"] = instru_config["dut_h"]["sg"]["amp"]
                list_amp = ["{}GHz".format(rtn_dict["sa"]), rtn_dict["amp_dutv"], rtn_dict["amp_duth"]]
                freq_colname.extend(["{}GHz Power".format(rtn_dict["sa"])])
                csv_list.append(list_amp)
            csv_colname = ["BW", "Beam", "DUT", "OSP", "Azimuth", "Elevation"]
            csv_colname.extend(freq_colname)
            csv_list.append(csv_colname)
            
            csv_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
            csv_title = "FR2_{}_{}_120k_EIRP_beam_scan".format(config_waveform["bandwidth"], config_waveform["waveform"])
            filename_sg = "FR2_{}_{}_120k".format(config_waveform["bandwidth"], config_waveform["waveform"])
            filename_sa = "ChanPwr_{}_{}".format(config_waveform["bandwidth"], config_waveform["waveform"])
            self.sgsa_init(filename_sg, filename_sa)
            for config in SCAN_CONFIG:
                rtn_dict = {}
                rtn_dict["azim"] = config["azim"]
                rtn_dict["elev"] = config["elev"]
                rtn_dict["beam"] = config["beam"]
                self._catr.set_azim_pos(rtn_dict["azim"])
                time.sleep(20)
                print("azim:{}".format(rtn_dict["azim"]))
                self._catr.set_elev_pos(rtn_dict["elev"])
                time.sleep(20)
                print("elev:{}".format(rtn_dict["elev"]))

                if rtn_dict["azim"] == "-180": # (dut-v osp-v, dut-h osp-h)
                    list_rtn1 = [config_waveform["bandwidth"], rtn_dict["beam"], "dut_v", "osp_v", rtn_dict["azim"], rtn_dict["elev"]]
                    self._the_aim.set_phase_beam(FREQ_DUT, rtn_dict["beam"], FREQ_DUT, "0")
                    self._osp.set_path(fe40_v)
                    for instru_config in INSTRUMENT_CONFIG:
                        rtn_dict["sg"] = instru_config["dut_v"]["sg"]
                        rtn_dict["sa"] = instru_config["sa"]
                        rtn_dict["loss"] = (float)(instru_config["loss"]["osp_v"])
                        self._sg.generate(rtn_dict["sg"])
                        rtn = self._sa.measure_transmit_pwr(rtn_dict["sa"])
                        rtn = rtn + rtn_dict["loss"]
                        list_rtn1.extend([rtn])
                    list_rtn2 = [config_waveform["bandwidth"], rtn_dict["beam"], "dut_h", "osp_h", rtn_dict["azim"], rtn_dict["elev"]]
                    self._the_aim.set_phase_beam(FREQ_DUT, "0", FREQ_DUT, rtn_dict["beam"])
                    self._osp.set_path(fe40_h)
                    for instru_config in INSTRUMENT_CONFIG:
                        rtn_dict["sg"] = instru_config["dut_h"]["sg"]
                        rtn_dict["sa"] = instru_config["sa"]
                        rtn_dict["loss"] = (float)(instru_config["loss"]["osp_h"])
                        self._sg.generate(rtn_dict["sg"])
                        rtn = self._sa.measure_transmit_pwr(rtn_dict["sa"])
                        rtn = rtn + rtn_dict["loss"]
                        list_rtn2.extend([rtn])
                    csv_list.append(list_rtn1)
                    csv_list.append(list_rtn2)
                    print("list_rtn1:{}".format(list_rtn1))
                    print("list_rtn2:{}".format(list_rtn2))
                elif rtn_dict["azim"] == "-90": # (dut-v osp-h, dut-h osp-v)
                    list_rtn1 = [config_waveform["bandwidth"], rtn_dict["beam"], "dut_v", "osp_h", rtn_dict["azim"], rtn_dict["elev"]]
                    self._the_aim.set_phase_beam(FREQ_DUT, rtn_dict["beam"], FREQ_DUT, "0")
                    self._osp.set_path(fe40_h)
                    for instru_config in INSTRUMENT_CONFIG:
                        rtn_dict["sg"] = instru_config["dut_v"]["sg"]
                        rtn_dict["sa"] = instru_config["sa"]
                        rtn_dict["loss"] = (float)(instru_config["loss"]["osp_h"])
                        self._sg.generate(rtn_dict["sg"])
                        rtn = self._sa.measure_transmit_pwr(rtn_dict["sa"])
                        rtn = rtn + rtn_dict["loss"]
                        list_rtn1.extend([rtn])
                    list_rtn2 = [config_waveform["bandwidth"], rtn_dict["beam"], "dut_h", "osp_v", rtn_dict["azim"], rtn_dict["elev"]]
                    self._the_aim.set_phase_beam(FREQ_DUT, "0", FREQ_DUT, rtn_dict["beam"])
                    self._osp.set_path(fe40_v)
                    for instru_config in INSTRUMENT_CONFIG:
                        rtn_dict["sg"] = instru_config["dut_h"]["sg"]
                        rtn_dict["sa"] = instru_config["sa"]
                        rtn_dict["loss"] = (float)(instru_config["loss"]["osp_v"])
                        self._sg.generate(rtn_dict["sg"])
                        rtn = self._sa.measure_transmit_pwr(rtn_dict["sa"])
                        rtn = rtn + rtn_dict["loss"]
                        list_rtn2.extend([rtn])
                    csv_list.append(list_rtn1)
                    csv_list.append(list_rtn2)
                    print("list_rtn1:{}".format(list_rtn1))
                    print("list_rtn2:{}".format(list_rtn2))
            self._logger.csv(csv_title, csv_time, csv_list)
        end_time = datetime.datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
        print("start: {}, end: {}".format(start_time, end_time))
        self.stop_instrument()
