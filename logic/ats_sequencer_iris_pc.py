import threading
import time
import re
import numpy as np
import math 
from device.ats_n9021b_eth import ats_n9021b_eth
from device.ats_m9384b import ats_m9384b
from device.ats_switch import ats_switch
from logic.ats_sequencer import ats_sequencer
from device.ats_iris import ats_iris

dummy = False


COM_IRIS = 14
FREQ_MIN = 26.55
FREQ_MAX = 29.45
AMP_MIN = -35.0
AMP_MAX = -15.0
FREQ_STEP = 0.1
AMP_STEP = 1.0
GAIN_COMENSATION = 67
TARGET_FILE = "D:\\test8.sgen"

def truncate6(num):
    return re.sub(r'^(\d+\.\d{,6})\d*$',r'\1',str(num))

class ats_sequencer_iris_pc(ats_sequencer):
    def __init__(self, config):
        super().__init__(config)
        if dummy is False:
            try:
                self._sa = ats_n9021b_eth()
                self._sg = ats_m9384b()
            except:
                print("offline")
    
    def _write_result(self):
        csv_path = self._csv_path + self.config._result_file_name
        csv_file = open(csv_path, "w", newline='')
        csvwriter = csv.writer(csv_file)
        row_to_write = ["test_item", "EVM(%)", "EIRP(dBm)", "sg_config(GHz)", "sa_config(GHz)", "input_power_config(dBm)"]
        csvwriter.writerow(row_to_write)
        for k,v in self.result_to_write.items():
            row_to_write = []
            row_to_write.append(k)
            for k2,v2 in v.items():
                row_to_write.append(v2)
            if len(row_to_write):
                csvwriter.writerow(row_to_write)

        csv_file.close()

    def _determine_result(self, result, test_config, scale):
        print("\n====Power Calibration====")
        print("config={}".format(test_config))
        print("gain scale={}".format(scale))
        print("result={}".format(result))
        title = test_config + "_" + str(scale)
        self.result_to_write[title] = {}
        for key in result.keys():
            self.result_to_write[title][key] = result[key]

    def perform_sa_test(self, nr5g_test, test_config, freq_config):
        result = {}
        amp_range = np.arange(AMP_MIN, AMP_MAX + 1, AMP_STEP)
        for amp in amp_range:
            print("\nsg = {}GHz, amp = {}dBm".format(freq_config, amp))
            self._sg.generate({"freq": freq_config, "amp": amp})
            result = self._sa.measure({})
            result["Channel Power (Total)"] = result["Channel Power (Total)"] + GAIN_COMENSATION
            result["Sg Config"] = freq_config
            result["Sa config"] = int(self.output_radio_frequency) / math.pow(10, 9)
            result["Input Power Config"] = amp
            if len(result):
                self._determine_result(result, test_config, amp)
            if result["Channel Power (Total)"] > 50:
                break

    def run_test_sgsa(self):
        print("Start time:" + self._write_timestamp())
        if self.iris_preparation(COM_IRIS):
            self.result_to_write = {}
            self._sa.prepare()
            self._sg.prepare({"sgen_path": TARGET_FILE})
            self.config_sync()
            
            for test_config in self.config.test_config:
                sa_config_title = test_config["sa_config"]
                input_radio_frequency = test_config["Input Radio Frequency"]
                for sa_config in self.config.sa_config:
                    if sa_config["sa_config"] == sa_config_title:
                        self.output_radio_frequency = sa_config["Output Radio Frequency"]
                        self._sa.ccar_ref(self.output_radio_frequency)
                self.perform_sa_test(test_config["5gnr_config"], test_config["test_config"], input_radio_frequency)
            self._sg.end()
            self._write_result()
            print("Stop time:" + self._write_timestamp())
        else:
            print("Stop time:" + self._write_timestamp())
            return
    
    def config_sync(self):
        target_file = "G:\\test8.sgen"
        self._sa.query("MMEM:LOAD:EVM:SET CC0,'{}';*OPC?".format(target_file))

    def iris_preparation(self, com):
        self._iris = ats_iris("COM" + str(com))
        if self._iris.open() is True:
            self._iris.set_fw_mode()
            self._iris.initialize()
            self._iris.set_phase_beam(28.7, 1, 28.7, 1)
            self._iris.set_hs_mode("v", "high")
            self._iris.set_hs_mode("h", "high")
            return True
        else:
            print("\n [IRIS] serial open fail")
            return False
        
    def _write_timestamp(self):
        import datetime
        _time = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        return _time