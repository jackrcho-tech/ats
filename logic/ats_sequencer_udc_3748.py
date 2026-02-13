import threading
import time
import numpy as np
import csv
import datetime
from device.ats_oru import ats_oru
from device.ats_n9021b import ats_n9021b
from device.ats_udc import ats_udc
from device.ats_m9384b import ats_m9384b

from logic.ats_sequencer import ats_sequencer

RF_MIN = 37.0
RF_MAX = 50.0
IF_MIN = 2.0
IF_MAX = 7.0
LO_MIN = 36.0
LO_MAX = 46.0
AMP_MIN = -65.0
AMP_MAX = -45.0
AMP_STEP = 1.0
RF_STEP = 1.0
IF_STEP = 1.0
LO_STEP = 1.0

RF_STEP_CALI = 0.1
IF_STEP_CALI = 0.1

MAGIC_OVERHEAD = 0.001

ATS_BASE_AMP = -30

UDC_CHANNEL = {"tx1": "udc_s_ch 1 tx",
               "tx2": "udc_s_ch 2 tx",
               "tx3": "udc_s_ch 3 tx",
               "tx4": "udc_s_ch 4 tx",
               "rx1": "udc_s_ch 1 rx",
               "rx2": "udc_s_ch 2 rx",
               "rx3": "udc_s_ch 3 rx",
               "rx4": "udc_s_ch 4 rx",
               "rx2tx1": ["udc_s_ch 2 rx", "udc_s_ch 1 tx"],
               "rx3tx4": ["udc_s_ch 3 rx", "udc_s_ch 4 tx"]}

UDC_MODE = { "none": 0,
             "gps": 1,
             "exter": 2,
             "inter": 3}


class ats_sequencer_udc_3748(ats_sequencer):
    def __init__(self, config):
        super().__init__(config)
        try:
            self._sg = ats_m9384b()
        except:
            print("sg offline")
        try:
            self._sa = ats_n9021b()
        except:
            print("sa offline")
        config_udc = {}
        config_udc["port_name"] = "COM8"
        config_udc["baudrate"] = 230400
        config_udc["read_timeout"] = 3
        
        try:
            self._udc = ats_udc(config_udc)
        except:
            print("udc offline")
        
    def _write_csv_cable_loss(self, result_to_write, cable_id):
        csv_path = self.py_path + "cable_loss_" + cable_id + ".csv"
        csv_file = open(csv_path, "w")
        
        csvwriter = csv.writer(csv_file)
        
        row_to_write = ["freq", "loss"]
        csvwriter.writerow(row_to_write)
        for k,v in result_to_write.items():
            row_to_write = []
            row_to_write.append(k)
            row_to_write.append(v)
            csvwriter.writerow(row_to_write)
        csv_file.close()

    def _write_csv_results(self, results_to_write, filename):
        csv_path = self.py_path + filename + ".csv"

        with open(csv_path, "a", newline='\n') as csv_file:
            csvwriter = csv.writer(csv_file)
            csvwriter.writerows(results_to_write)

    def _read_csv_cable_loss(self, cable_id):
        csv_path = self.py_path + "cable_loss_" + cable_id + ".csv"
        csv_file = open(csv_path, "r")
        csvreader = csv.reader(csv_file)
        csv_rows = []
        for row in csvreader:
            if len(row):
                csv_rows.append(row)

        # print("csv_rows={}".format(csv_rows))

        rtn_dict = {}
        for row in range(1, len(csv_rows)):
            rtn_dict[csv_rows[row][0]] = csv_rows[row][1]
            
        csv_file.close()

        # print("rtn_dict = {}".format(rtn_dict))
        return rtn_dict

    def cali_cable_loss(self, channel):
        assert channel in UDC_CHANNEL.keys()

        if_range = np.arange(IF_MIN, IF_MAX + MAGIC_OVERHEAD, IF_STEP_CALI)
        rf_range = np.arange(RF_MIN, RF_MAX + MAGIC_OVERHEAD, RF_STEP_CALI)
        freq_loss = {}

        self._sg.query("SYST:PRES;*OPC?")
        self._sg.query("RF1:POW:AMPL 0dBm;*OPC?")
        self._sg.query("RF1:OUTP:STAT ON;*OPC?")
        
        self._sa.query("INST:SEL SA;*OPC?")
        self._sa.query("SYST:PRES;*OPC?")
        self._sa.query("DISP:WIND:TRAC:Y:RLEV 10;*OPC?")
        self._sa.query("FREQ:SPAN 1MHZ;*OPC?")
        
        for freq in if_range:
            self._sg.query("RF1:FREQ:CW {:.1f}GHZ;*OPC?".format(freq))
            self._sa.query("SENS:FREQ:CENT {:.1f}GHZ;*OPC?".format(freq))
            time.sleep(0.5)
            self._sa.query("CALC:MARK:MAX;*OPC?")
            result = self._sa.query("CALC:MARK:Y?")
            print("if_freq {:.1f}, result={:.6f}".format(freq, float(result)))
            freq_loss["{:.1f}".format(freq)] = str(float(result))
        
        for freq in rf_range:
            self._sg.query("RF1:FREQ:CW {:.1f}GHZ;*OPC?".format(freq))
            self._sa.query("SENS:FREQ:CENT {:.1f}GHZ;*OPC?".format(freq))
            time.sleep(0.5)
            self._sa.query("CALC:MARK:MAX;*OPC?")
            result = self._sa.query("CALC:MARK:Y?")
            print("rf_freq {:.1f}, result={:.6f}".format(freq, float(result)))
            freq_loss["{:.1f}".format(freq)] = str(float(result))
        
        self._write_csv_cable_loss(freq_loss, channel)

    def config_udc_mode(self, mode):
        self._udc.write("udc_w_ckg-ref-mode {}".format(mode))

    def config_udc_channel(self, channel):
        if isinstance(channel, list) is True:
            for sub_channel in channel:
                self._udc.write(sub_channel)
        else:
            self._udc.write(channel)

    def config_udc_lo(self, lo):
        self._udc.write("udc_s_lo {}".format(lo))
    
    def generate(self, freq, amp):
        finding = "{:.1f}".format(freq)
        
        if finding in self._cable_loss.keys():
            print("sg cali before={}".format(amp))
            amp = amp - ((float(self._cable_loss[finding]))/2.0)
            print("sg cali after={}".format(amp))
        
        self._sg.generate({"freq": freq, "amp":amp})
        

    def screenshot_sa(self, filename):
        fullpath = "D:\\Users\\Instrument\\Documents\\NR5G\\screen\\{}".format(filename)
        self._sa.write("MMEM:STOR:SCR '{}'".format(filename))
        png_raw = bytes(self._sa.query_bytes('MMEM:DATA? "{}"'.format(fullpath)))
        fullpath = "{}screen\\{}".format(self.py_path, filename)
        png_file = open(fullpath, "wb")
        png_file.write(png_raw)
        png_file.close()

    def measure(self, freq):

        results = self._sa.measure({"freq": freq})

        print("results[power] before:{}".format(results["power"]))
        finding = "{:.1f}".format(freq)
        if finding in self._cable_loss.keys():
            print("sa cali before={}".format(results["power"]))
            results["power"] = results["power"]  - ((float(self._cable_loss[finding]))/2.0)
            print("sa cali after={}".format(results["power"]))
        return results

    def run_test(self, direction, sn):

        # assert direction in ["tx", "rx"]
        
        self.config_udc_mode(3)
        config = {}
        config["sgen_path"] = "D:\\test8.sgen"
        self._sg.prepare(config)
        self._sa.prepare(config)

        current_time = datetime.datetime.now()

        for k, v in UDC_CHANNEL.items():
            if direction != k:
                continue

            # disable cable loss
            # self._cable_loss = self._read_csv_cable_loss(k)
            self._cable_loss = {}

            results_to_write = []
            row = ["udc(GHz)", "sg(GHz)", "sa(GHz)", "amplitude(dBm)", "EVM(%)", "power(dBm)"]
            results_to_write.append(row)

            self.config_udc_channel(v)
        
            if "tx" in direction and "rx" in direction:
                for freq_lo in np.arange(LO_MIN, LO_MAX + MAGIC_OVERHEAD, LO_STEP):
                    for freq_if in np.arange(IF_MIN, IF_MAX + MAGIC_OVERHEAD, IF_STEP):
                        freq_rf = freq_if
                        freq_limit = freq_if + freq_lo
                        if freq_limit >= RF_MIN and freq_limit <= RF_MAX:
                            for amp in np.arange(AMP_MIN, AMP_MAX + MAGIC_OVERHEAD, AMP_STEP):
                                print("\n\n{}, udc={}GHz, sg={}GHz, sa={}.GHz, amp={}dBm".format(k, freq_lo, freq_if, freq_rf, amp))
                                self.config_udc_lo(freq_lo)
                                self.generate(freq_if, amp)
                                results = self.measure(freq_rf)
                                # self.screenshot_sa("{}_udc{}_sg{}_sa{}_amp{}.png".format(k, freq_lo, freq_if, freq_rf, amp))
                                print("EVM={}%, power={}dBm".format(results["evm"], results["power"]))
                                row = [freq_lo, freq_if, freq_rf, amp, results["evm"], results["power"]]
                                results_to_write.append(row)
                    self._write_csv_results(results_to_write, "ats_udc_{}_{}_{}".format(sn, k, current_time.strftime("_%Y_%m_%d_%H_%M_%S")))
                    results_to_write = []
            elif "tx" in direction:
                for freq_lo in np.arange(LO_MIN, LO_MAX + MAGIC_OVERHEAD, LO_STEP):
                    for freq_if in np.arange(IF_MIN, IF_MAX + MAGIC_OVERHEAD, IF_STEP):
                        freq_rf = freq_if + freq_lo
                        if freq_rf >= RF_MIN and freq_rf <= RF_MAX:
                            for amp in np.arange(AMP_MIN, AMP_MAX + MAGIC_OVERHEAD, AMP_STEP):
                                print("\n\n{}, udc={}GHz, sg={}GHz, sa={}.GHz, amp={}dBm".format(k, freq_lo, freq_if, freq_rf, amp))
                                self.config_udc_lo(freq_lo)
                                self.generate(freq_if, amp)
                                results = self.measure(freq_rf)
                                # self.screenshot_sa("{}_udc{}_sg{}_sa{}_amp{}.png".format(k, freq_lo, freq_if, freq_rf, amp))
                                print("EVM={}%, power={}dBm".format(results["evm"], results["power"]))
                                row = [freq_lo, freq_if, freq_rf, amp, results["evm"], results["power"]]
                                results_to_write.append(row)
                    self._write_csv_results(results_to_write, "ats_udc_{}_{}_{}".format(sn, k, current_time.strftime("_%Y_%m_%d_%H_%M_%S")))
                    results_to_write = []
            elif "rx" in direction:
                for freq_lo in np.arange(LO_MIN, LO_MAX + MAGIC_OVERHEAD, LO_STEP):
                    for freq_rf in np.arange(RF_MIN, RF_MAX + MAGIC_OVERHEAD, RF_STEP):
                        freq_if = freq_rf - freq_lo
                        if freq_if >= IF_MIN and freq_if <= IF_MAX:
                            for amp in np.arange(AMP_MIN, AMP_MAX + MAGIC_OVERHEAD, AMP_STEP):
                                print("\n\n{}, udc={}GHz, sg={}GHz, sa={}.GHz, amp={}dBm".format(k, freq_lo, freq_rf, freq_if, amp))
                                self.config_udc_lo(freq_lo)
                                self.generate(freq_rf, amp)
                                results = self.measure(freq_if)
                                # self.screenshot_sa("{}_udc{}_sg{}_sa{}_amp{}.png".format(k, freq_lo, freq_rf, freq_if, amp))
                                print("EVM={}%, power={}dBm".format(results["evm"], results["power"]))
                                row = [freq_lo, freq_rf, freq_if, amp, results["evm"], results["power"]]
                                results_to_write.append(row)
                    self._write_csv_results(results_to_write, "ats_udc_{}_{}_{}".format(sn, k, current_time.strftime("_%Y_%m_%d_%H_%M_%S")))
                    results_to_write = []
        self._sg.end()
        
