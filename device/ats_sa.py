from device.ats_instrument import ats_instrument
import time


class ats_sa(ats_instrument):
    def __init__(self, resource_name):
        super().__init__(resource_name)
        self._sgen_path = None

    def prepare(self, config):
        self.query("INST:SEL NR5G; *OPC?")
        self.query("CONF:EVM; *OPC?")
        if len(config["sgen_path"]) and self._sgen_path != config["sgen_path"]:
            self.query("MMEM:LOAD:EVM:SET CC0,'{}';*OPC?".format(config["sgen_path"]))
            self._sgen_path = config["sgen_path"]

    def prepare_catr(self, config):
        self.query("INST:SEL NR5G; *OPC?")
        self.query("CONF:EVM; *OPC?")
        if len(config["sgen_path"]) and self._sgen_path != config["sgen_path"]:
            self.query("MMEM:LOAD:STAT '{}';*OPC?".format(config["sgen_path"]))
            self.set_dc_punctured(config)

    def prepare_evm(self, config):
        # self.query("INST:SEL NR5G; *OPC?")
        # self.query("CONF:EVM; *OPC?")
        if len(config["sgen_path"]) and self._sgen_path != config["sgen_path"]:
            self.query("MMEM:LOAD:STAT '{}';*OPC?".format(config["sgen_path"]))
            self._sgen_path = config["sgen_path"]

    def ccar_ref(self, config):
        self.query("CCAR:REF {}GHZ;*OPC?".format(config["freq"]))

    def measure_evm(self, config):
        return self.measure(config)

    def restart(self, config):
        self.write("INIT:IMM")
        self.write("INIT:REST")

    def fetch_evm_cc(self, cc):
        # self.set_mech_atten(8)
        result_evm = self.query("FETC:EVM0{}0001?".format(cc))
        result_evm = result_evm.strip()
        list_evm = result_evm.split(",")
        results = {"evm":(float)(list_evm[1]),
                   "power":(float)(list_evm[22]),
                   "freq_error":(float)(list_evm[3])}
        return results

    def measure(self, config):
        self.query("*CLS;*OPC?")
        if "freq" in config.keys() and config["freq"] is not None:
            self.ccar_ref(config)
        self.query("EVM:OPT;*OPC?")
        result_evm = self.query("FETC:EVM?")
        result_evm = result_evm.strip()
        list_evm = result_evm.split(",")
        results = {"evm":(float)(list_evm[1]),
                   "power":(float)(list_evm[22]),
                   "freq_error":(float)(list_evm[3])}
        return results

    def measure_channel_power(self, config):
        results = self.measure(config)
        return results["power"]


    def load_screen(self, path):
        self.query("MMEM:LOAD:SCON '{}';*OPC?".format(path))

    def fetch_evm(self):
        # self.query("EVM:OPT;*OPC?")
        result_evm = self.query("FETC:EVM?")
        result_evm = result_evm.strip()
        list_evm = result_evm.split(",")
        return {"EVM (RMS)":(float)(list_evm[1]),
                "Channel Power (Total)":(float)(list_evm[0])}

    def measure_acp(self, config):
        self.query("*CLS;*OPC?")
        if "freq" in config.keys() and config["freq"] is not None:
            self.ccar_ref(config)
        result_acp = self.query("FETC:ACP?")
        result_acp = result_acp.strip()
        list_acp = result_acp.split(",")
        results = {"ref_power":(float)(list_acp[3]),
                   "abs_lower_acp":(float)(list_acp[5]),
                   "abs_upper_acp":(float)(list_acp[7])}
        return results

    def measure_transmit_pwr(self, config):
        self.query("*CLS;*OPC?")
        if "freq" in config.keys() and config["freq"] is not None:
            self.ccar_ref(config)
        self.write("POW:RANG:OPT IMM")
        result_chan_pwr = self.query("FETC:CHP:CHP?")
        return (float)(result_chan_pwr)

    def measure_physical_downlink_shared_channel_pwr(self, config):
        self.query("*CLS;*OPC?")
        if "freq" in config.keys() and config["freq"] is not None:
            self.ccar_ref(config)
        self.query("EVM:OPT;*OPC?")
        result_power = self.query("FETC:EVM2102?")
        result_power = result_power.strip()
        list_power = result_power.split(",")
        result = list_power[1]
        return (float)(result)

    def measure_transient_period(self, config): 
        self.query("*CLS;*OPC?")
        if "freq" in config.keys() and config["freq"] is not None:
            self.ccar_ref(config)
        self.restart(config)
        list_result = self.query("FETC:PVT?")
        list_result = list_result.strip()
        list_offpwr = list_result.split(",")
        results = {"on_pwr":(float)(list_offpwr[2]),
                   "off_pwr":(float)(list_offpwr[7]), 
                   "ramp_up":(float)(list_offpwr[5]),
                   "ramp_down":(float)(list_offpwr[6])}
        return results
    
    def measure_freq_error(self, config):
        results = self.measure(config)
        return results["freq_error"]

    def measure_modulation_quality(self, config):
        results = self.measure(config)
        return results["evm"]

    def measure_occupied_bandwidth(self, config):
        self.query("*CLS;*OPC?")
        if "freq" in config.keys() and config["freq"] is not None:
            self.ccar_ref(config)
        self.restart(config)
        list_result = self.query("FETC:OBW?")
        list_result = list_result.strip()
        list_obw = list_result.split(",")
        result = (float)(list_obw[0])
        return result

    def measure_off_power(self, config):
        results = self.measure_transient_period(config)
        return results["off_pwr"]
    
    def set_dc_punctured(self, config):
        self.write("EVM:CCAR0:DC:PUNC 1")

    def align_now_all(self):
        self.query("*CAL?")
    
    def measure_sem(self, config): #spectrum emission mask 
        self.query("*CLS;*OPC?")
        if "freq" in config.keys() and config["freq"] is not None:
            self.ccar_ref(config) 
        self.write("POW:RANG:OPT IMM")  
        rtn = self.query("FETC:SEM?")
        rtn = rtn.strip()
        list_rtn = rtn.split(",")
        return {"ref_power": list_rtn[0],
                "lower_a": (float)(list_rtn[13]),
                "lower_location_a": list_rtn[14],
                "upper_a": (float)(list_rtn[18]),
                "upper_location_a": list_rtn[19],
                "lower_b": (float)(list_rtn[23]),
                "lower_location_b": list_rtn[24],
                "upper_b": (float)(list_rtn[28]), 
                "upper_location_b": list_rtn[29]}
    
    def measure_sem_power(self, config):
        ref_power = self.measure_sem(config)
        return ref_power["ref_power"]
    
    def measure_sem_status(self): #pass fail reults, pass = 0, fail = 1 
        rtn = self.query("FETC:SEM7?")
        rtn = rtn.strip()
        list_obue = rtn.split(",")
        return {"lower_status_a": (float)(list_obue[2]),
                "upper_status_a": (float)(list_obue[3]),
                "lower_status_b": (float)(list_obue[4]),
                "upper_status_b": (float)(list_obue[5])}

    def set_gate_delay(self, gate_delay = 1): # from 1.000ms 
        self.write("SWE:EGAT:DEL {}ms".format(gate_delay))
        
    def set_gate_length(self, gate_length = "0.0003"):
        self.write("SWE:EGAT:LENG {}".format(gate_length))

    def set_external_gain(self, gain):
        self.write("CORR:BTS:GAIN {}".format(gain))
    
    def set_mech_atten(self, attenuation):
        self.write("SENS:POW:RF:ATT {}".format(attenuation))

    def measure_spurious_emissions(self):
        result_spur = self.query("FETC:SPUR1?")
        result_spur = result_spur.strip()
        list_spur = result_spur.split(",")
        return list_spur

    # TBR bellow items

    def preparation(func):
        def warp(self):
            while self._sync.waveform_ready is False:
                # print("waiting for waveform ready")
                time.sleep(1)
            self.write("INST:SEL NR5G")
            time.sleep(1)
            result = func(self)
            self._sync.waveform_stop = True
            return result
        return warp

    def pc_prepare(self):
        self.query("INST:SEL NR5G;*OPC?")
        # time.sleep(3)
        self.query("CONF:EVM;*OPC?")

    def pc_config_ccar_ref(self, output_radio_frequency):
        self.query("CCAR:REF {};*OPC?".format(output_radio_frequency))

    def pc_fetch(self):
        # self.write("POW:RANG:OPT IMM")
        self.query("EVM:OPT;*OPC?")
        # time.sleep(3)
        result_evm = self.query("FETC:EVM?")
        result_evm = result_evm.strip()
        list_evm = result_evm.split(",")
        return {"EVM (RMS)":(float)(list_evm[1]),
                "Channel Power (Total)":(float)(list_evm[0])}

    @preparation
    def modulation_analysis(self):
        self.write("CONF:EVM")
        # print("CONF:EVM")
        time.sleep(2)
        # self.inst_ready()
        self.write("MMEM:LOAD:SCON 'D:/Robert/FR1-TM31-SCS60-BW100-SPCoff-1ms.screen'")
        # print("MMEM:LOAD:SCON 'D:/Robert/FR1-TM31-SCS60-BW100-SPCoff-1ms.screen'")
        time.sleep(5)
        # self.inst_ready()
        self.write("POW:RANG:OPT IMM")
        # print("POW:RANG:OPT IMM")
        time.sleep(1)
        # self.inst_ready()
        # to do: confirm Output Radio Frequency timing in all test types
        output_radio_frequency = self.config["Output Radio Frequency"]
        self.write("CCAR:REF {}".format(output_radio_frequency))
        # print("CCAR:REF {}".format(output_radio_frequency))
        time.sleep(1)
        result_evm = self.query("FETC:EVM?")
        # print("RAW:{}".format(result_evm))
        result_evm = result_evm.strip()
        list_evm = result_evm.split(",")

        # return {"Channel Power (Active)":(float)(list_evm[22]),
        #         "Channel Power (Total)":(float)(list_evm[0]),
        #         "EVM (RMS)":(float)(list_evm[1]),
        #         "EVM (Peak)":(float)(list_evm[2]),
        #         "Frequency Error (RMS)":(float)(list_evm[3]),
        #         "Frequency Error (Worst)":(float)(list_evm[28]),
        #         "Symbol Clock Error":(float)(list_evm[4]),
        #         "IQ Offset":(float)(list_evm[5])}
        return {"EVM (RMS)":(float)(list_evm[1]),
                "Frequency Error (RMS)":(float)(list_evm[3])}

    @preparation
    def channel_power(self):
        self.write("CONF:CHP")
        self.inst_ready()
        time.sleep(2)
        result_chp = self.query("FETC:CHP?")
        # print("RAW:{}".format(result_chp))
        result_chp = result_chp.strip()
        list_chp = result_chp.split(",")
        # print("Channel Power = {} dBm".format((float)(list_chp[0])))
        # print("Power Spectral Density = {} dBm/Hz".format((float)(list_chp[1])))
        
        # return {"Channel Power":(float)(list_chp[0]),
        #         "Power Spectral Density":(float)(list_chp[1])}
        return {"Channel Power":(float)(list_chp[0])}

    @preparation
    def occupied_bw(self):
        self.write("CONF:OBW")
        self.inst_ready()
        time.sleep(5)
        result_obw = self.query("FETC:OBW?")
        # print("RAW:{}".format(result_obw))
        result_obw = result_obw.strip()
        list_obw = result_obw.split(",")
        print("Occupied Bandwidth = {} Hz".format((float)(list_obw[0])))
        print("Total Power = {} dBm".format((float)(list_obw[1])))
        print("Span = {} Hz".format((float)(list_obw[2])))
        print("Spectrum Trace Points = {} point(s)".format((float)(list_obw[3])))
        print("Res BW = {} Hz".format((float)(list_obw[4])))
        print("Transmit Frequency Error = {} Hz".format((float)(list_obw[5])))
        print("x DB Bandwidth = {} Hz".format((float)(list_obw[6])))
    
        # return {"Occupied Bandwidth":(float)(list_obw[0]),
        #         "Total Power":(float)(list_obw[1]),
        #         "Span":(float)(list_obw[2]),
        #         "Spectrum Trace Points":(float)(list_obw[3]),
        #         "Res BW":(float)(list_obw[4]),
        #         "Transmit Frequency Error":(float)(list_obw[5]),
        #         "x DB Bandwidth":(float)(list_obw[6])}
        return {"Occupied Bandwidth":(float)(list_obw[0])}

    @preparation
    def acp(self):
        self.write("CONF:ACP")
        self.inst_ready()
        time.sleep(5)
        result_acp = self.query("FETC:ACP?")
        # print("RAW:{}".format(result_acp))
        result_acp = result_acp.strip()
        list_acp = result_acp.split(",")
        
        print("Lower ACP A = {} dBc".format((float)(list_acp[4])))
        print("Upper ACP A = {} dBc".format((float)(list_acp[6])))
        print("Lower ACP B = {} dBc".format((float)(list_acp[8])))
        print("Upper ACP B = {} dBc".format((float)(list_acp[10])))
        
        return {"Lower ACP A":(float)(list_acp[4]),
                "Upper ACP A":(float)(list_acp[6]),
                "Lower ACP B":(float)(list_acp[8]),
                "Upper ACP B":(float)(list_acp[10])}

    @preparation
    def sem(self):
        self.write("CONF:SEM")
        self.inst_ready()
        time.sleep(5)
        result_sem = self.query("FETC:SEM?")
        # print("RAW:{}".format(result_sem))
        result_sem = result_sem.strip()
        list_sem = result_sem.split(",")


        for i in range(len(list_sem)):
            print("list_sem[{}] = {}".format(i, (float)(list_sem[i])))

        print("absolute peak power negative offset A = {}".format((float)(list_sem[13])))
        print("minimum margin from limit line negative offset A = {}".format((float)(list_sem[70])))
        print("absolute peak power positive offset A = {}".format((float)(list_sem[18])))
        print("minimum margin from limit line positive offset A = {}".format((float)(list_sem[71])))
        print("absolute peak power negative offset B = {}".format((float)(list_sem[23])))
        print("minimum margin from limit line negative offset B = {}".format((float)(list_sem[72])))
        print("absolute peak power positive offset B = {}".format((float)(list_sem[28])))
        print("minimum margin from limit line positive offset B = {}".format((float)(list_sem[73])))
        print("absolute peak power negative offset C = {}".format((float)(list_sem[33])))
        print("minimum margin from limit line negative offset C = {}".format((float)(list_sem[74])))
        print("absolute peak power positive offset C = {}".format((float)(list_sem[38])))
        print("minimum margin from limit line positive offset C = {}".format((float)(list_sem[75])))
        print("absolute peak power negative offset D = {}".format((float)(list_sem[43])))
        print("minimum margin from limit line negative offset D = {}".format((float)(list_sem[76])))
        print("absolute peak power positive offset D = {}".format((float)(list_sem[48])))
        print("minimum margin from limit line positive offset D = {}".format((float)(list_sem[77])))

        
        return {"absolute peak power negative offset A":(float)(list_sem[13]),
                "minimum margin from limit line negative offset A":(float)(list_sem[70]),
                "absolute peak power positive offset A":(float)(list_sem[18]),
                "minimum margin from limit line positive offset A":(float)(list_sem[71]),
                "absolute peak power negative offset B":(float)(list_sem[23]),
                "minimum margin from limit line negative offset B":(float)(list_sem[72]),
                "absolute peak power positive offset B":(float)(list_sem[28]),
                "minimum margin from limit line positive offset B":(float)(list_sem[73]),
                "absolute peak power negative offset C":(float)(list_sem[33]),
                "minimum margin from limit line negative offset C":(float)(list_sem[74]),
                "absolute peak power positive offset C":(float)(list_sem[38]),
                "minimum margin from limit line positive offset C":(float)(list_sem[75]),
                "absolute peak power negative offset D":(float)(list_sem[43]),
                "minimum margin from limit line negative offset D":(float)(list_sem[76]),
                "absolute peak power positive offset D":(float)(list_sem[48]),
                "minimum margin from limit line positive offset D":(float)(list_sem[77])}
