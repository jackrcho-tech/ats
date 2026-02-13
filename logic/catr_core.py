import time
import datetime
import math
from tool.logger import logger
from tool.pather import pather

from device.ats_ats1800c import ats_1800c
from device.ats_osp220 import ats_osp220
from device.ats_m9384b import ats_m9384b
from device.ats_n9042b import ats_n9042b
from device.ats_gelato import ats_gelato
from config.ats_params_catr import ats_params_catr
from device.ats_gelato_hoya import ats_gelato_hoya
from device.ats_unicorn import ats_unicorn
from device.ats_unicorn_jio import ats_unicorn_jio

from logic.ats_sync import ats_sync

fe40_v = "(@F01M01(0116), F01M02(0011), F01M02(0012))"
fe40_h = "(@F01M01(0115), F01M01(0016), F01M02(0011), F01M02(0012))"

POL_CONFIG = [
    {"dut": "dut_v", "osp": "osp_v"},
    {"dut": "dut_v", "osp": "osp_h"},
    {"dut": "dut_h", "osp": "osp_h"},
    {"dut": "dut_h", "osp": "osp_v"},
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


class catr_core(object):
    def __init__(self):
        super().__init__()
        try:
            self._catr = ats_1800c()
        except:
            print("catr offline")
        try:
            self._osp = ats_osp220()
        except:
            print("osp offline")
        
        self._logger = logger
        self._params = ats_params_catr()
        self._sync = ats_sync()

    def catr_initiate(self, params):
        self._catr.reset()
        self._catr.set_system_power(1)
        params = {}
        params["band"] = self._params.nvm_band
        params["lo"] = self._params.lo
        params["side"] = self._params.side
        params["common_port"] = self._params.common_port
        params["mode"] = self._params.mode
        params["freq_dut"] = self._params.freq_dut
        params["lo_double"] = self._params.lo_double
        self.the_aim.initialize_catr(params)
        self._catr.set_fesw_pos(1)
        temp_result = self.aim_check_temp()
        if temp_result is False:
            return False
        if self.tune_power() == False:
            print("EVM is out of range")
            self.teardown()
            return False
        return True
    
    def sg_connect(self, resource_ip):
        resource_name = "TCPIP0::{}::inst0::INSTR".format(resource_ip)
        try:
            self._sg = ats_m9384b(resource_name)
            return True
        except:
            print("sg offline")
            return False
        
    def sa_connect(self, resource_ip):
        resource_name = "TCPIP0::{}::inst0::INSTR".format(resource_ip)
        try:
            self._sa = ats_n9042b(resource_name)
            # self._sa.align_now_all()
            return True
        except:
            print("sa offline")
            return False
        else:
            return True

    def aim_connect(self, com, product = "gelato"):
        if product == "gelato":
            self.the_aim = ats_gelato("COM" + str(com))
        elif product == "gelato (hoya)":
            self.the_aim = ats_gelato_hoya("COM" + str(com))
        elif product == "unicorn":
            self.the_aim = ats_unicorn( "COM{}".format(com))
        elif product == "unicorn for jio":
            self.the_aim = ats_unicorn_jio("COM" + str(com))
        return self.the_aim.open()
    
    def aim_disconnect(self):
        if self.the_aim is None:
            return
        elif self.the_aim is not None:
            self.the_aim.close()
    
    def aim_check_temp(self, timeout=120, target=None):
        product = self._params.product
        if target is None:
            if product.lower() == "unicorn":
                target_temp = 40
            else:
                target_temp = 60
        else:
            target_temp = target
        aim_temp = self.the_aim.get_temperature()
        print("aim_temp: {}".format(aim_temp))
        time_start = time.time()
        while time.time() - time_start < timeout:
            if self.abort_check() is True:
                break
            
            aim_temp = self.the_aim.get_temperature()
            print("aim_temp: {}, wait for aim get to {} Celcius".format(aim_temp, target_temp))
            time.sleep(5)
            if aim_temp >= target_temp:
                return True
        return False
    
    def instrument_init(self, filename_sg = "FR2_400M_TM3.1_120k", filename_sa = "FR2_400M_TM3.1_120k"):
        sg_path_config = {}
        sa_path_config = {}
        sg_path_config["sgen_path"] = "D:\\CATR\\{}.sgen".format(filename_sg)
        sa_path_config["sgen_path"] = "D:\\Users\\Instrument\\Documents\\NR5G\\state\\{}.state".format(filename_sa)
        self._sg.prepare(sg_path_config)
        self._sa.prepare_catr(sa_path_config)
    
    def tune_power(self, bandwidth = "400", power_evm_scan = None): 
        POL_CONFIG = self.set_pol_config()
        freq_dut = self._params.freq_dut
        rtn = {}
        evm_min = 0
        power_reduce = 1
        
        if power_evm_scan is None:
            power_max = "1"
        elif power_evm_scan is True:
            power_max = "3"
          
        evm_max = (float)(self._params.evm_spec)
        waveform = self.set_test_model()
        
        self.reset_catr_pos()

        self._params.amp_sg_v = {}
        self._params.amp_sg_h = {}
        for pol_config in POL_CONFIG:
            dut = pol_config["dut"]
            osp = pol_config["osp"]
            self.set_pol(dut, osp)

            if osp == "osp_v" and dut == "dut_v" and "v" in self._params.pol:
                for bw in self._params.bandwidth:
                    bandwidth = (str)(bw) + "M"
                    filename_sg = self.set_recall_file_sg(bandwidth, waveform)
                    filename_sa = "FR2_{}_{}_120k".format(bandwidth, waveform)
                    self.instrument_init(filename_sg, filename_sa)
                    self._params.amp_sg_v[bw] = {}
                    for freq in self._params.bw_rf_map[bw]:
                        sg_freq = self.calc_sg_freq(freq)
                        self._params.amp_sg_v[bw][freq] = "-10"
                        sg_param = {"freq": sg_freq, "amp": self._params.amp_sg_v[bw][freq]}
                        sa_param = {"freq": freq}
                        self._sg.generate(sg_param)
                        rtn = self._sa.measure(sa_param)

                        if rtn["evm"] > evm_max or rtn["evm"] < evm_min:
                            print("EVM range: {} ~ {}%".format(evm_min, evm_max))
                            return False
                        while rtn["evm"] < evm_max:
                            if self.abort_check() is True:
                                break
                            if self._params.amp_sg_v[bw][freq] == power_max:
                                print("SG: {}, amp range: -10 ~ +1 dBm".format(self._params.amp_sg_v[bw][freq]))
                                break
                            self._params.amp_sg_v[bw][freq] = (str)((int)(self._params.amp_sg_v[bw][freq]) + 1)
                            sg_param = {"freq": sg_freq, "amp": self._params.amp_sg_v[bw][freq]}
                            self._sg.generate(sg_param)
                            rtn = self._sa.measure(sa_param)
                            print("SG: {}, SA measure: {}".format(sg_param["amp"], rtn))
                        if self.abort_check() is True:
                            break
                        self._params.amp_sg_v[bw][freq] = (str)((int)(self._params.amp_sg_v[bw][freq]) - power_reduce)

            elif osp == "osp_h" and dut == "dut_h" and "h" in self._params.pol:
                for bw in self._params.bandwidth:
                    bandwidth = (str)(bw) + "M"
                    filename_sg = self.set_recall_file_sg(bandwidth, waveform)
                    filename_sa = "FR2_{}_{}_120k".format(bandwidth, waveform)
                    self.instrument_init(filename_sg, filename_sa)
                    self._params.amp_sg_h[bw] = {}
                    for freq in self._params.bw_rf_map[bw]:
                        if self.abort_check() is True:
                            break
                        sg_freq = self.calc_sg_freq(freq)
                        self._params.amp_sg_h[bw][freq] = "-10"
                        sg_param = {"freq": sg_freq, "amp": self._params.amp_sg_h[bw][freq]}
                        sa_param = {"freq": freq}
                        self._sg.generate(sg_param)
                        rtn = self._sa.measure(sa_param)
                        
                        if rtn["evm"] > evm_max or rtn["evm"] < evm_min:
                            print("EVM range: {} ~ {}%".format(evm_min, evm_max))
                            return False
                        while rtn["evm"] < evm_max:
                            if self.abort_check() is True:
                                break
                            
                            if self._params.amp_sg_h[bw][freq] == power_max:
                                print("SG: {}, amp range: -10 ~ +1 dBm".format(self._params.amp_sg_h[bw][freq]))
                                break
                            self._params.amp_sg_h[bw][freq] = (str)((int)(self._params.amp_sg_h[bw][freq]) + 1)
                            sg_param = {"freq": sg_freq, "amp": self._params.amp_sg_h[bw][freq]}
                            self._sg.generate(sg_param)
                            rtn = self._sa.measure(sa_param)
                            print("SG: {}, SA measure: {}".format(sg_param["amp"], rtn))
                        if self.abort_check() is True:
                            break
                        self._params.amp_sg_h[bw][freq] = (str)((int)(self._params.amp_sg_h[bw][freq]) - power_reduce)
            else:
                continue
        self._sg.end()
        return True
    
    def reset_catr_pos(self):
        self._catr.set_elev_pos(0)
        self._catr.set_azim_pos(-180)
        
    def generate_catr_position_sequence(self):
        angle_interval = self._params.angle_interval
        list_azimuth_seq = []
        list_elevation_seq = []
        for azim in range(-180, 180+1, angle_interval): 
            list_azimuth_seq.append(azim)
        for elev in range(0, 180+1, angle_interval):
            list_elevation_seq.append(elev)
        return [list_azimuth_seq, list_elevation_seq]
    
    def teardown(self):
        if hasattr(self._params, "freq_dut"):
            print("[teardown] close AiM")
            freq_dut = self._params.freq_dut
            self.the_aim.set_phase_beam(freq_dut, 0, freq_dut, 0)
        if hasattr(self, '_sg'):
            print("[teardown] close SG")
            self._sg.end()
        if hasattr(self, '_catr'):
            print("[teardown] close CATR")
            self.reset_catr_pos()
        
    def eirp_beam_pos(self, params):
        azim = params["azim"]
        elev = params["elev"]
        beam = params["beam"]
        
        self._catr.set_azim_pos(azim)
        self._catr.set_elev_pos(elev)

    def eirp_beam_measure(self, params):
        azim = params["azim"]
        elev = params["elev"]
        beam = params["beam"]
        freq_dut = params["freq_dut"]
        freq_sa = params["freq_sa"]
        freq_sg = params["freq_sg"]
        
        if 'v' in self._params.pol and 'h' in self._params.pol:
            amp_sg_v = params["amp_sg_v"]
            amp_sg_h = params["amp_sg_h"]
            loss_v = params["loss_v"]
            loss_h = params["loss_h"]
            if azim == "-180": # (dut-v osp-v, dut-h osp-h)
                self.the_aim.set_phase_beam(freq_dut, beam, freq_dut, "0")
                self._osp.set_path(fe40_v)
                self._sg.generate({"freq": freq_sg, "amp": amp_sg_v})
                rtn1 = self._sa.measure({"freq": freq_sa})
                rtn1["power"] = rtn1["power"] + loss_v
                self.the_aim.set_phase_beam(freq_dut, "0", freq_dut, beam)
                self._osp.set_path(fe40_h)
                self._sg.generate({"freq": freq_sg, "amp": amp_sg_h})
                rtn2 = self._sa.measure({"freq": freq_sa})
                rtn2["power"] = rtn2["power"] + loss_h
                
            elif azim == "-90": # (dut-v osp-h, dut-h osp-v)
                self.the_aim.set_phase_beam(freq_dut, beam, freq_dut, "0")
                self._osp.set_path(fe40_h)
                self._sg.generate({"freq": freq_sg, "amp": amp_sg_v})
                rtn1 = self._sa.measure({"freq":freq_sa})
                rtn1["power"] = rtn1["power"] + loss_h
                self.the_aim.set_phase_beam(freq_dut, "0", freq_dut, beam)
                self._osp.set_path(fe40_v)
                self._sg.generate({"freq": freq_sg, "amp": amp_sg_h})
                rtn2 = self._sa.measure({"freq":freq_sa})
                rtn2["power"] = rtn2["power"] + loss_v
            return [rtn1["evm"], rtn1["power"], rtn2["evm"], rtn2["power"]]
        
        elif 'v' in self._params.pol:
            amp_sg_v = params["amp_sg_v"]
            loss_v = params["loss_v"]
            loss_h = params["loss_h"]
            if azim == "-180": #(dut-v osp-v)
                self.the_aim.set_phase_beam(freq_dut, beam, freq_dut, "0")
                self._osp.set_path(fe40_v)
                self._sg.generate({"freq": freq_sg, "amp": amp_sg_v})
                rtn1 = self._sa.measure({"freq": freq_sa})
                rtn1["power"] = rtn1["power"] + loss_v
            elif azim == "-90":  #(dut-v osp-h)
                self.the_aim.set_phase_beam(freq_dut, beam, freq_dut, "0")
                self._osp.set_path(fe40_h)
                self._sg.generate({"freq": freq_sg, "amp": amp_sg_v})
                rtn1 = self._sa.measure({"freq":freq_sa})
                rtn1["power"] = rtn1["power"] + loss_h
            return [rtn1["evm"], rtn1["power"]]

        elif 'h' in self._params.pol:
            amp_sg_h = params["amp_sg_h"]
            loss_v = params["loss_v"]
            loss_h = params["loss_h"]
            if azim == "-180": #(dut-h osp-h)
                self.the_aim.set_phase_beam(freq_dut, "0", freq_dut, beam)
                self._osp.set_path(fe40_h)
                self._sg.generate({"freq": freq_sg, "amp": amp_sg_h})
                rtn2 = self._sa.measure({"freq": freq_sa})
                rtn2["power"] = rtn2["power"] + loss_h    
            elif azim == "-90": #(dut-h osp-v)
                self.the_aim.set_phase_beam(freq_dut, "0", freq_dut, beam)
                self._osp.set_path(fe40_h)
                self._sg.generate({"freq": freq_sg, "amp": amp_sg_h})
                rtn2 = self._sa.measure({"freq": freq_sa})
                rtn2["power"] = rtn2["power"] + loss_h
            return [rtn2["evm"], rtn2["power"]]
        return []

    def channel_pwr_diff(self, waveform_config, amp, freq_sg, freq_sa):
        channel_pwr_diff = 0
        pdsch_pwr = {}
        channel_pwr = {}
        # recall test_model: tm3.1
        # measure pdsch power 
        filename_sg = self.set_recall_file_sg(waveform_config["bandwidth"], waveform_config["test_model"][0])
        filename_sa = "FR2_{}_{}_120k".format(waveform_config["bandwidth"], waveform_config["test_model"][0])
        self.instrument_init(filename_sg, filename_sa)
        self._sg.generate({"freq": freq_sg, "amp": amp})
        pdsch_pwr["TM3.1"] = self._sa.measure_physical_downlink_shared_channel_pwr({"freq": freq_sa})
        channel_pwr["TM3.1"] = self._sa.measure_channel_power({"freq": freq_sa})

        # recall test_model: tm2
        # measure pdsch power
        filename_sg = self.set_recall_file_sg(waveform_config["bandwidth"], waveform_config["test_model"][1])
        filename_sa = "FR2_{}_{}_120k".format(waveform_config["bandwidth"], waveform_config["test_model"][1])
        self.instrument_init(filename_sg, filename_sa)
        self._sg.generate({"freq": freq_sg, "amp": amp})
        pdsch_pwr["TM2"] = self._sa.measure_physical_downlink_shared_channel_pwr({"freq": freq_sa})
        
        dif_pwr = (int)(pdsch_pwr["TM3.1"] - pdsch_pwr["TM2"])
        amp = (str)(int(amp) + dif_pwr)
        self._sg.generate({"freq": freq_sg, "amp": amp})
        pdsch_pwr["TM2"] = self._sa.measure_physical_downlink_shared_channel_pwr({"freq": freq_sa})

        while int(pdsch_pwr["TM2"]) != int(pdsch_pwr["TM3.1"]):
            if self._sync.catr_abort is True:
                break
            
            if int(pdsch_pwr["TM2"]) < int(pdsch_pwr["TM3.1"]):
                amp = (str)(int(amp) + 1)
                self._sg.generate({"freq": freq_sg, "amp": amp})
                pdsch_pwr["TM2"] = self._sa.measure_physical_downlink_shared_channel_pwr({"freq": freq_sa})
        
            elif int(pdsch_pwr["TM2"]) > int(pdsch_pwr["TM3.1"]):
                amp = (str)(int(amp) - 1)
                self._sg.generate({"freq": freq_sg, "amp": amp})
                pdsch_pwr["TM2"] = self._sa.measure_physical_downlink_shared_channel_pwr({"freq": freq_sa})
                
        channel_pwr["TM2"] = self._sa.measure_channel_power({"freq": freq_sa})
        channel_pwr_diff = channel_pwr["TM3.1"] - channel_pwr["TM2"]
        return channel_pwr_diff

    def calc_sg_freq(self, sa_freq):
        side = self._params.side
        lo = self._params.lo
        if side.lower() == "high":
            sg_freq = lo * 4 - sa_freq
        elif side.lower() == "low":
            sg_freq = sa_freq - lo * 4
        return sg_freq
    
    def get_config_info(self, sa_freq): #return [side, lo, if]
        side = self._params.side
        lo = self._params.lo
        if side.lower() == "high":
            sg_freq = lo * 4 - sa_freq #rf = lo - if 
            value_if = sa_freq
        elif side.lower() == "low":
            sg_freq = sa_freq - lo * 4 #if = rf - lo
            value_if = sg_freq
        value_lo = lo
        return [side, value_lo, value_if]
    
    def set_pol(self, dut, osp):
        freq_dut = self._params.freq_dut
        if osp == "osp_v":
            self._osp.set_path(fe40_v)
        else:
            self._osp.set_path(fe40_h)
        if dut == "dut_v":
            self.the_aim.set_phase_beam(freq_dut, 1, freq_dut, 0)
        else:
            self.the_aim.set_phase_beam(freq_dut, 0, freq_dut, 1)

    def sg_gen(self, freq, amp):
        self._sg.generate({"freq": freq, "amp": amp})

    def sa_physical_downlink_shared_channel_pwr(self, freq):
        return self._sa.measure_physical_downlink_shared_channel_pwr({"freq": freq})

    def sa_channel_power(self, freq):
        return self._sa.measure_channel_power({"freq": freq})

    def set_test_model(self):
        if str(self._params.evm_spec) == "3.5":
            test_model = "TM3.1a"
        elif str(self._params.evm_spec) == "6.0":
            test_model = "TM3.1"
        return test_model
    
    def set_recall_file_sg(self, bandwidth, waveform):
        if self._params.side.lower() == "high":
            filename_sg = "FR2_{}_{}_120k_HS".format(bandwidth, waveform)
        elif self._params.side.lower() == "low":
            filename_sg = "FR2_{}_{}_120k".format(bandwidth, waveform)
        return filename_sg
    
    def power_and_evm_measure(self, params):
        bandwidth = params["bandwidth"]
        dut = params["dut"]
        osp = params["osp"]
        freq_sg = params["freq_sg"]
        freq_sa = params["freq_sa"]
        amp = params["amp"]
        loss = params["loss"]
        list_rtn = []

        for cnt in range(10):
            self._sg.generate({"freq":freq_sg, "amp": amp})
            rtn = self._sa.measure({"freq": freq_sa})
            rtn["power"] = rtn["power"] + loss
            list_rtn.append([bandwidth, dut, osp, freq_sa, amp, rtn["evm"], rtn["power"]])    
            amp = str(int(amp) - 1)
        return list_rtn    
    
    def trp_power_measure(self, params):
        test_item = params["test_item"]
        bw = params["bandwidth"]

        freq_num = len(self._params.bw_rf_map[bw])
        rtn_position_sequence = self.generate_catr_position_sequence()
        list_azimuth_seq = rtn_position_sequence[0]
        list_elevation_seq = rtn_position_sequence[1]
        list_rtn = []
        csv_colname = []
        csv_colname.append("EIRP")
        csv_colname.extend(list_elevation_seq * freq_num)
        list_rtn.append(csv_colname)
        
        for index_azim in range(len(list_azimuth_seq)): 
            if self.abort_check() is True:
                break
            azim = list_azimuth_seq[index_azim]
            self._catr.set_azim_pos(azim)
            if index_azim % 2 == 0:
                list_elev = [azim] + [None] * freq_num * len(list_elevation_seq)

                for index_elev in range(len(list_elevation_seq)):
                    if self.abort_check() is True:
                        break
                    elev = list_elevation_seq[index_elev]
                    self._catr.set_elev_pos(elev)

                    for index_freq in range(len(self._params.bw_rf_map[bw])):
                        if self.abort_check() is True:
                            break
                    
                        freq = self._params.bw_rf_map[bw][index_freq]
                        if params["osp"] == "osp_v":
                            loss = self._params.rf_compensation[str(bw) + "M"][freq]["v"]
                        else:
                            loss = self._params.rf_compensation[str(bw) + "M"][freq]["h"]
                        if params["dut"] == "dut_v":
                            amp = self._params.amp_sg_v[bw][freq]
                        else:
                            amp = self._params.amp_sg_h[bw][freq]    
                            
                        channel_power = self.power_measure(test_item, freq, amp)
                        channel_power = channel_power + loss
                        insert = index_freq * len(list_elevation_seq) + index_elev
                        list_elev[insert+1] = channel_power

            elif index_azim % 2 == 1:
                list_elev = [azim]
                revers_list_elev = [None] * freq_num * len(list_elevation_seq)

                for index_elev in reversed(range(len(list_elevation_seq[::-1]))):
                    if self.abort_check() is True:
                        break
                    elev = list_elevation_seq[index_elev]
                    self._catr.set_elev_pos(elev)

                    for index_freq in range(len(self._params.bw_rf_map[bw][::-1])):
                        if self.abort_check() is True:
                            break
                        
                        freq = self._params.bw_rf_map[bw][index_freq]
                        if params["osp"] == "osp_v":
                            loss = self._params.rf_compensation[str(bw) + "M"][freq]["v"]
                        else:
                            loss = self._params.rf_compensation[str(bw) + "M"][freq]["h"]
                        if params["dut"] == "dut_v":
                            amp = self._params.amp_sg_v[bw][freq]
                        else:
                            amp = self._params.amp_sg_h[bw][freq]                        
                            
                        channel_power = self.power_measure(test_item, freq, amp)
                        channel_power = channel_power + loss
                        insert = index_freq * len(list_elevation_seq) + index_elev
                        revers_list_elev[insert] = channel_power
                if self.abort_check() is True:
                    break
                list_elev.extend(revers_list_elev)
            if self.abort_check() is True:
                break
            list_rtn.append(list_elev)
        return list_rtn

    def calc_power(self, bw, array_input):
        rtn_position_sequence = self.generate_catr_position_sequence()
        list_azimuth_seq = rtn_position_sequence[0]
        list_elevation_seq = rtn_position_sequence[1]
        freq_num = len(self._params.bw_rf_map[bw])
        
        rtn_calc_trp = []
        
        for index_freq in range(freq_num):
            if self.abort_check() is True:
                break
            point_cnt = 0
            power_sum_by_freq = 0

            for index_azim in range(len(array_input)):
                if self.abort_check() is True:
                    break
                config_azim = array_input[index_azim]

                if index_azim == 1:
                    elev_start = 1 + index_freq * len(list_elevation_seq)
                    elev_end = (index_freq + 1) * len(list_elevation_seq)

                    for index_elev in range(elev_start, elev_end + 1):
                        if self.abort_check() is True:
                            break
                        point_cnt += 1
                        power = 10 ** (config_azim[index_elev] / 10)
                        power_sum_by_freq = power_sum_by_freq + power

                elif index_azim > 1:
                    elev_start = 2 + index_freq * len(list_elevation_seq)
                    elev_end = index_freq * len(list_elevation_seq) + len(list_elevation_seq) - 1

                    for index_elev in range(elev_start, elev_end + 1):
                        if self.abort_check() is True:
                            break
                        point_cnt += 1
                        power = 10 ** (config_azim[index_elev] / 10)
                        power_sum_by_freq = power_sum_by_freq + power  
            if self.abort_check() is True:
                break
            power = 10 * (math.log10((power_sum_by_freq) / point_cnt))
            rtn_calc_trp.append([self._params.bw_rf_map[bw][index_freq], power])
        return rtn_calc_trp
    
    def calc_power_result(self, bw, input_array):
        rtn_dict = {}
        rtn_result_list = []

        for index_freq in range(len(self._params.bw_rf_map[bw])):
            if self.abort_check() is True:
                break
            rtn_dict["freq"] = (str)(self._params.bw_rf_map[bw][index_freq])
            
            if "v" in self._params.pol and "h" in self._params.pol:
                rtn_dict["dutv_ospv"] = (float)(input_array[0]["power"][rtn_dict["freq"]])
                rtn_dict["dutv_osph"] = (float)(input_array[1]["power"][rtn_dict["freq"]])
                dutv_power = 10 * math.log10(10 ** (rtn_dict["dutv_ospv"] / 10) + 10 ** (rtn_dict["dutv_osph"] / 10))
                rtn_dict["duth_osph"] = (float)(input_array[2]["power"][rtn_dict["freq"]])
                rtn_dict["duth_ospv"] = (float)(input_array[3]["power"][rtn_dict["freq"]])
                duth_power = 10 * math.log10(10 ** (rtn_dict["duth_osph"] / 10) + 10 ** (rtn_dict["duth_ospv"] / 10))
                result_list = [["DUT", "{}GHz Power".format(rtn_dict["freq"])],
                                   ["dut_v", dutv_power],
                                   ["dut_h", duth_power]
                                   ]
                
            elif "v" in self._params.pol:
                rtn_dict["dutv_ospv"] = (float)(input_array[0]["power"][rtn_dict["freq"]])
                rtn_dict["dutv_osph"] = (float)(input_array[1]["power"][rtn_dict["freq"]])
                dutv_power = 10 * math.log10(10 ** (rtn_dict["dutv_ospv"] / 10) + 10 ** (rtn_dict["dutv_osph"] / 10))
                result_list = [["DUT", "{}GHz Power".format(rtn_dict["freq"])],
                                   ["dut_v", dutv_power],
                                   ]
            elif "h" in self._params.pol:
                rtn_dict["duth_osph"] = (float)(input_array[0]["power"][rtn_dict["freq"]])
                rtn_dict["duth_ospv"] = (float)(input_array[1]["power"][rtn_dict["freq"]])
                duth_power = 10 * math.log10(10 ** (rtn_dict["duth_osph"] / 10) + 10 ** (rtn_dict["duth_ospv"] / 10))
                result_list = [["DUT", "{}GHz Power".format(rtn_dict["freq"])],
                                   ["dut_h", duth_power],
                                   ]
            rtn_result_list.extend(result_list)

        return rtn_result_list

    def radiated_transmit_power_measure(self, freq, amp, loss):
        freq_sg = self.calc_sg_freq(freq)
        freq_sa = freq
        self._sg.generate({"freq": freq_sg, "amp": amp})
        transmit_power = self._sa.measure_transmit_pwr({"freq": freq_sa})
        transmit_power = transmit_power + loss
        return transmit_power
                
    def transmitter_transient_period_measure(self, freq, amp):
        freq_sg = self.calc_sg_freq(freq)
        freq_sa = freq
        self._sg.generate({"freq": freq_sg, "amp": amp})
        transient_period = self._sa.measure_transient_period({"freq": freq_sa})
        list_transient_period = [transient_period["off_pwr"], transient_period["ramp_up"], transient_period["ramp_down"]]
        return list_transient_period

    def frequency_error_measure(self, freq, amp):
        freq_sg = self.calc_sg_freq(freq)
        freq_sa = freq
        self._sg.generate({"freq": freq_sg, "amp": amp})
        frequency_error = self._sa.measure_freq_error({"freq": freq_sa})
        return frequency_error

    def modulation_quality_measure(self, freq, amp):
        freq_sg = self.calc_sg_freq(freq)
        freq_sa = freq
        self._sg.generate({"freq": freq_sg, "amp": amp})
        modulation_quality = self._sa.measure_modulation_quality({"freq": freq_sa})
        return modulation_quality

    def aclr_measure(self, bw, dut, osp):
        rtn_position_sequence = self.generate_catr_position_sequence()
        list_azimuth_seq = rtn_position_sequence[0]
        list_elevation_seq = rtn_position_sequence[1]
        freq_num = len(self._params.bw_rf_map[bw])
        list_rtn = []
        
        list_eirp = []
        list_lower_acp = []
        list_upper_acp = []
        list_eirp.append(["EIRP"])
        list_eirp[0].extend(list_elevation_seq * freq_num)
        list_lower_acp.append(["LowerACP"]) 
        list_lower_acp[0].extend(list_elevation_seq * freq_num)
        list_upper_acp.append(["UpperACP"])
        list_upper_acp[0].extend(list_elevation_seq * freq_num)

        for index_azim in range(len(list_azimuth_seq)):
            if self.abort_check() is True:
                break
            azim = list_azimuth_seq[index_azim]
            self._catr.set_azim_pos(azim)

            if index_azim % 2 == 0:
                list_elev_eirp = [azim] + [None] * freq_num * len(list_elevation_seq)
                list_elev_lower = [azim] + [None] * freq_num * len(list_elevation_seq)
                list_elev_upper = [azim] + [None] * freq_num * len(list_elevation_seq)

                for index_elev in range(len(list_elevation_seq)):
                    if self.abort_check() is True:
                        break
                    elev = list_elevation_seq[index_elev]
                    self._catr.set_elev_pos(elev)

                    for index_freq in range(freq_num):
                        if self.abort_check() is True:
                            break

                        freq = self._params.bw_rf_map[bw]
                        freq = self._params.bw_rf_map[bw][index_freq]
                        if osp == "osp_v":
                            loss = self._params.rf_compensation[str(bw) + "M"][freq]["v"]
                        else:
                            loss = self._params.rf_compensation[str(bw) + "M"][freq]["h"]
                        if dut == "dut_v":
                            amp = self._params.amp_sg_v[bw][freq]
                        else:
                            amp = self._params.amp_sg_h[bw][freq]
                        
                        freq_sa = freq
                        freq_sg = self.calc_sg_freq(freq)

                        self._sg.generate({"freq": freq_sg, "amp": amp})
                        rtn_acp = self._sa.measure_acp({"freq": freq_sa})

                        rtn_acp["ref_power"] = rtn_acp["ref_power"] + loss
                        rtn_acp["abs_lower_acp"] = rtn_acp["abs_lower_acp"] + loss
                        rtn_acp["abs_upper_acp"] = rtn_acp["abs_upper_acp"] + loss

                        insert = index_freq * len(list_elevation_seq) + index_elev
                        list_elev_eirp[insert+1] = rtn_acp["ref_power"]
                        list_elev_lower[insert+1] = rtn_acp["abs_lower_acp"]
                        list_elev_upper[insert+1] = rtn_acp["abs_upper_acp"]
                
            elif index_azim % 2 == 1:
                list_elev_eirp = [azim]
                list_elev_lower = [azim]
                list_elev_upper = [azim]
                rev_list_elev_eirp = [None] * freq_num * len(list_elevation_seq)
                rev_list_elev_lower = [None] * freq_num * len(list_elevation_seq)
                rev_list_elev_upper = [None] * freq_num * len(list_elevation_seq)

                for index_elev in reversed(range(len(list_elevation_seq[::-1]))):
                    if self.abort_check() is True:
                        break
                    elev = list_elevation_seq[index_elev]
                    self._catr.set_elev_pos(elev)

                    for index_freq in range(len(self._params.bw_rf_map[bw][::-1])):
                        if self.abort_check() is True:
                            break
                        
                        freq = self._params.bw_rf_map[bw][index_freq]
                        if osp == "osp_v":
                            loss = self._params.rf_compensation[str(bw) + "M"][freq]["v"]
                        else:
                            loss = self._params.rf_compensation[str(bw) + "M"][freq]["h"]
                        if dut == "dut_v":
                            amp = self._params.amp_sg_v[bw][freq]
                        else:
                            amp = self._params.amp_sg_h[bw][freq]
                        
                        freq_sa = freq
                        freq_sg = self.calc_sg_freq(freq)

                        self._sg.generate({"freq": freq_sg, "amp": amp})
                        rtn_acp = self._sa.measure_acp({"freq": freq_sa})

                        rtn_acp["ref_power"] = rtn_acp["ref_power"] + loss
                        rtn_acp["abs_lower_acp"] = rtn_acp["abs_lower_acp"] + loss
                        rtn_acp["abs_upper_acp"] = rtn_acp["abs_upper_acp"] + loss

                        insert = index_freq * len(list_elevation_seq) + index_elev
                        rev_list_elev_eirp[insert] = rtn_acp["ref_power"]
                        rev_list_elev_lower[insert] = rtn_acp["abs_lower_acp"]
                        rev_list_elev_upper[insert] = rtn_acp["abs_upper_acp"]
                if self.abort_check() is True:
                    break
                list_elev_eirp.extend(rev_list_elev_eirp)
                list_elev_lower.extend(rev_list_elev_lower)
                list_elev_upper.extend(rev_list_elev_upper)
            if self.abort_check() is True:
                break
            list_eirp.append(list_elev_eirp)
            list_lower_acp.append(list_elev_lower)
            list_upper_acp.append(list_elev_upper)
            
        list_rtn.append(list_eirp)
        list_rtn.append(list_lower_acp)
        list_rtn.append(list_upper_acp)

        return list_rtn
    
    def calc_aclr_result(self, bw, input_array):
        freq_num = len(self._params.bw_rf_map[bw])
        rtn_result_list = []

        for index_freq in range(freq_num):
            if self.abort_check() is True:
                break
            freq = (str)(self._params.bw_rf_map[bw][index_freq])

            if "v" in self._params.pol and "h" in self._params.pol:
                dutv_lower = 10 * math.log10(10 ** (float(input_array[0]["lower_acp"][freq]) / 10) + 10 ** (float(input_array[1]["lower_acp"][freq]) / 10))
                dutv_trp = 10 * math.log10(10 ** (float(input_array[0]["trp"][freq]) / 10) + 10 ** (float(input_array[1]["trp"][freq]) / 10))
                dutv_upper = 10 * math.log10(10 ** (float(input_array[0]["upper_acp"][freq]) / 10) + 10 ** (float(input_array[1]["upper_acp"][freq]) / 10))
                
                duth_lower = 10 * math.log10(10 ** (float(input_array[2]["lower_acp"][freq]) / 10) + 10 ** (float(input_array[3]["lower_acp"][freq]) / 10))
                duth_trp = 10 * math.log10(10 ** (float(input_array[2]["trp"][freq]) / 10) + 10 ** (float(input_array[3]["trp"][freq]) / 10))
                duth_upper = 10 * math.log10(10 ** (float(input_array[2]["upper_acp"][freq]) / 10) + 10 ** (float(input_array[3]["upper_acp"][freq]) / 10))

                dutv_lower_aclr = dutv_trp - dutv_lower
                dutv_upper_aclr = dutv_trp - dutv_upper
                duth_lower_aclr = duth_trp - duth_lower
                duth_upper_aclr = duth_trp - duth_upper

                result_list = [["{}GHz Power".format(freq), "Lower ACP", "TRP", "Upper ACP"],
                               ["dut_v", dutv_lower, dutv_trp, dutv_upper],
                               ["dut_h", duth_lower, duth_trp, duth_upper],
                               ["aclr_v", dutv_lower_aclr, "", dutv_upper_aclr],
                               ["aclr_h", duth_lower_aclr, "", duth_upper_aclr],
                               ]
            
            elif "v" in self._params.pol:
                dutv_lower = 10 * math.log10(10 ** (float(input_array[0]["lower_acp"][freq]) / 10) + 10 ** (float(input_array[1]["lower_acp"][freq]) / 10))
                dutv_trp = 10 * math.log10(10 ** (float(input_array[0]["trp"][freq]) / 10) + 10 ** (float(input_array[1]["trp"][freq]) / 10))
                dutv_upper = 10 * math.log10(10 ** (float(input_array[0]["upper_acp"][freq]) / 10) + 10 ** (float(input_array[1]["upper_acp"][freq]) / 10))
                
                dutv_lower_aclr = dutv_trp - dutv_lower
                dutv_upper_aclr = dutv_trp - dutv_upper

                result_list = [["{}GHz Power".format(freq), "Lower ACP", "TRP", "Upper ACP"],
                               ["dut_v", dutv_lower, dutv_trp, dutv_upper],
                               ["aclr_v", dutv_lower_aclr, "", dutv_upper_aclr],
                               ]
                
            elif "h" in self._params.pol:
                duth_lower = 10 * math.log10(10 ** (float(input_array[0]["lower_acp"][freq]) / 10) + 10 ** (float(input_array[1]["lower_acp"][freq]) / 10))
                duth_trp = 10 * math.log10(10 ** (float(input_array[0]["trp"][freq]) / 10) + 10 ** (float(input_array[1]["trp"][freq]) / 10))
                duth_upper = 10 * math.log10(10 ** (float(input_array[0]["upper_acp"][freq]) / 10) + 10 ** (float(input_array[1]["upper_acp"][freq]) / 10))
                
                duth_lower_aclr = duth_trp - duth_lower
                duth_upper_aclr = duth_trp - duth_upper

                result_list = [["{}GHz Power".format(freq), "Lower ACP", "TRP", "Upper ACP"],
                               ["dut_h", duth_lower, duth_trp, duth_upper],
                               ["aclr_h", duth_lower_aclr, "", duth_upper_aclr],
                               ]
            rtn_result_list.extend(result_list)
        
        return rtn_result_list
    
    def occupied_bandwidth_measure(self, freq, amp):
        freq_sg = self.calc_sg_freq(freq)
        freq_sa = freq
        self._sg.generate({"freq": freq_sg, "amp": amp})
        obw = self._sa.measure_occupied_bandwidth({"freq": freq_sa})
        return obw

    def power_measure(self, test_item, freq, amp):
        freq_sa = freq
        freq_sg = self.calc_sg_freq(freq)
        self._sg.generate({"freq": freq_sg, "amp": amp})

        if test_item == "OTA base station output power":
            power = self._sa.measure_transmit_pwr({"freq": freq_sa})
        elif test_item == "OTA transmitter OFF power":
            power = self._sa.measure_off_power({"freq": freq_sa})
        return power

    def tune_gate_delay(self, params):
        diff = 1.5
        bandwidth = params["bandwidth"]
        waveform = params["waveform"]
        loss = (float)(params["loss"]) * (-1)

        filename_sg = self.set_recall_file_sg(bandwidth, waveform)
        filename_sa = "FR2_{}_{}_120k".format(bandwidth, waveform)
        self.instrument_init(filename_sg, filename_sa)
        self._sa.set_external_gain(loss)
        
        amp = params["amp"]
        freq_sg = params["freq_sg"]
        freq_sa = params["freq_sa"]
        self._sg.generate({"freq": freq_sg, "amp":amp})
        channel_power = (float)(self._sa.measure_channel_power({"freq": freq_sa}))

        filename_sa = "OBUE_{}_{}".format(bandwidth, waveform)
        self.instrument_init(filename_sg, filename_sa)
        self._sa.set_external_gain(loss)

        self._sg.generate({"freq": freq_sg, "amp":amp})
        ref_power = (float)(self._sa.measure_sem_power({"freq": freq_sa}))

        delay = 1.000 # (ms)
        self._sa.set_gate_delay()

        timeout = 20
        start_time = time.time()
        
        while abs(channel_power - ref_power) > diff:
            if self.abort_check() is True:
                break
            delay += 0.1
            self._sa.set_gate_delay(delay)
            ref_power = (float)(self._sa.measure_sem_power({"freq": freq_sa}))

            elapsed_time = time.time() - start_time
            if elapsed_time > timeout:
                print("Timeout: Tune gate delay")
                return False
        return True

    def obue_measure(self, params):
        bandwidth = params["bandwidth"]
        dut = params["dut"]
        osp = params["osp"]
        freq_sg = params["freq_sg"]
        freq_sa = params["freq_sa"]
        amp = params["amp"]

        list_rtn = []
        result_sem_status = "fail"
        self._sa.set_gate_length()

        rtn_tune_gate_delay = self.tune_gate_delay(params)
        if rtn_tune_gate_delay == False:
            return False
        
        limit_a = -2.3
        limit_b = -13

        for cnt in range(10):
            if self.abort_check() is True:
                break
            if result_sem_status == "pass":
                return list_rtn
            self._sg.generate({"freq": freq_sg, "amp": amp})
            amp = str(int(amp) - 1)

            for cnt_sem in range(3):
                if self.abort_check() is True:
                    break
                rtn = self._sa.measure_sem({"freq": freq_sa})
                rtn_sem_power = self._sa.measure_sem_power({"freq": freq_sa})
                rtn_sem_status = self._sa.measure_sem_status()

                lower_status_a = "pass" if rtn_sem_status["lower_status_a"] == 0 else "fail"
                upper_status_a = "pass" if rtn_sem_status["upper_status_a"] == 0 else "fail"
                lower_status_b = "pass" if rtn_sem_status["lower_status_b"] == 0 else "fail"
                upper_status_b = "pass" if rtn_sem_status["upper_status_b"] == 0 else "fail"

                if rtn_sem_status["lower_status_a"] == 1 or rtn_sem_status["upper_status_a"] == 1 or rtn_sem_status["lower_status_b"] == 1 or rtn_sem_status["upper_status_b"] == 1:
                    result_sem_status = "fail"
                    list_rtn.append([bandwidth, dut, osp, freq_sa, amp, rtn_sem_power,
                                     rtn["lower_a"]-limit_a, rtn["lower_location_a"], lower_status_a, rtn["upper_a"]-limit_a, rtn["upper_location_a"], upper_status_a, 
                                     rtn["lower_b"]-limit_b, rtn["lower_location_b"], lower_status_b, rtn["upper_b"]-limit_b, rtn["upper_location_b"], upper_status_b
                                     ])
                    break
                if cnt_sem == 2:
                    result_sem_status = "pass"
                    list_rtn.append([bandwidth, dut, osp, freq_sa, amp, rtn_sem_power,
                                     rtn["lower_a"]-limit_a, rtn["lower_location_a"], lower_status_a, rtn["upper_a"]-limit_a, rtn["upper_location_a"], upper_status_a, 
                                     rtn["lower_b"]-limit_b, rtn["lower_location_b"], lower_status_b, rtn["upper_b"]-limit_b, rtn["upper_location_b"], upper_status_b
                                     ])
        return list_rtn
    
    def read_csv_spurem_compensation(self, compensation_file):
        import csv 
        self.spurem_compensation = {}
        csv_path = pather.gen_config_path(compensation_file)
        with open(csv_path, mode='r', newline='') as csv_file:
            csv_reader = csv.reader(csv_file)
            header = next(csv_reader)
            for row in csv_reader:
                self.spurem_compensation[row[0]] = {}
                self.spurem_compensation[row[0]]["dut_v"] = (float)(row[2])
                self.spurem_compensation[row[0]]["dut_h"] = (float)(row[1])
        

    def spurious_emissions_measure(self, params):
        antenna_config = [
            {"ant":1, "recall_file":"spur_29_43.5", "freq_range":"23_43.5", "compensation_file":"PL_23_435_0910.csv"}, 
            {"ant":2, "recall_file":"spur_18_22.5", "freq_range":"18_26", "compensation_file":"PL_18_26_0910.csv"}, 
            {"ant":3, "recall_file":"spur_40_50", "freq_range":"40_60", "compensation_file":"PL_40_60_0910.csv"}, 
        ]

        cnt_info_spur = 6

        rtn = []
        bandwidth = params["bandwidth"]
        waveform = params["waveform"]
        dut = params["dut"]
        osp = params["osp"]
        freq_sg = params["freq_sg"]
        freq_sa = params["freq_sa"]
        amp = params["amp"]
        loss = -65
        
        filename_sg = self.set_recall_file_sg(bandwidth, waveform)

        for config in antenna_config:
            if self.abort_check() is True:
                break
            # print("config={}".format(config)) #dev
            filename_compensation = config["compensation_file"]
            filename_sa = config["recall_file"]
            self.read_csv_spurem_compensation(filename_compensation)
            self._catr.set_fesw_pos(config["ant"])
            self.instrument_init(filename_sg, filename_sa)
            # print("Recall SG={}".format(filename_sg)) #dev
            # print("Recall SA={}".format(filename_sa)) #dev
            self._sa.set_external_gain(loss)

            ant = config["ant"]
            freq_range = config["freq_range"]

            self._sg.generate({"freq":freq_sg, "amp":amp})
            list_rtn = self._sa.measure_spurious_emissions()
            len_rtn = len(list_rtn)
            num_group = (int)((len_rtn-1)/cnt_info_spur)

            list_spurm = []

            for group in range(num_group):
                if self.abort_check() is True:
                    break
                spurm = []
                for index in range(cnt_info_spur):
                    if self.abort_check() is True:
                        break
                    value = list_rtn[group * cnt_info_spur + index + 1]
                    spurm.append(value)
                list_spurm.append(spurm)

            for config_spurm in list_spurm:
                if self.abort_check() is True:
                    break
                params_spurm = {}
                params_spurm["dut"] = dut
                params_spurm["osp"] = osp
                params_spurm["freq_sa"] = freq_sa
                params_spurm["ant"] = ant
                params_spurm["freq_range"] = freq_range
                params_spurm["freq"] = (str)((int)(round((float)(config_spurm[2])/1000000, -1)))
                params_spurm["amp"] = (float)(config_spurm[3])
                params_spurm["limit"] = (float)(config_spurm[4])
                params_spurm["delta_limit"] = params_spurm["amp"] - params_spurm["limit"]
                processed_spur = self.spurious_emissions_result(params_spurm)
                rtn.append(processed_spur)
        
        return rtn
    
    def spurious_emissions_result(self, params):
        external_gain_set = 65
        compensation = self.spurem_compensation[params["freq"]][params["dut"]]
        compensation = compensation - (external_gain_set)
        processed_amp = params["delta_limit"] - compensation
        determined_result = "pass"
        if processed_amp > params["limit"]:
            determined_result = "fail"
        list_processed_spurm = [
            params["dut"], params["osp"], params["freq_sa"], params["ant"], params["freq_range"], params["freq"], 
            params["amp"], params["limit"], params["delta_limit"], processed_amp, determined_result
            ]
        return list_processed_spurm

    def set_pol_config(self):
        if "v" in self._params.pol and "h" in self._params.pol:
            list_pol_config = [
                {"dut": "dut_v", "osp": "osp_v"},
                {"dut": "dut_v", "osp": "osp_h"},
                {"dut": "dut_h", "osp": "osp_h"},
                {"dut": "dut_h", "osp": "osp_v"},
            ]
        elif "v" in self._params.pol:
            list_pol_config = [
                {"dut": "dut_v", "osp": "osp_v"},
                {"dut": "dut_v", "osp": "osp_h"},
            ]
        elif "h" in self._params.pol:
            list_pol_config = [
                {"dut": "dut_h", "osp": "osp_h"},
                {"dut": "dut_h", "osp": "osp_v"},
            ]
        return list_pol_config

    def abort_check(self):
        return self._sync.catr_abort
