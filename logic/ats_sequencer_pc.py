import threading
import time
import re
import numpy as np
from device.ats_oru import ats_oru
from device.ats_n9021b import ats_n9021b
from logic.ats_sequencer import ats_sequencer

dummy = False

def truncate6(num):
    return re.sub(r'^(\d+\.\d{,6})\d*$',r'\1',str(num))

class ats_sequencer_pc(ats_sequencer):
    def __init__(self, config):
        super().__init__(config)

    def _determine_result(self, result, test_config, scale):

        print("\n====Power Calibration====")
        print("config={}".format(test_config))
        print("gain scale={}".format(scale))
        print("result={}".format(result))
        
        title = test_config + "_" + str(scale)
        self.result_to_write[title] = {}
        for key in result.keys():
            self.result_to_write[title][key] = result[key]

    def perform_sa_test(self, nr5g_test, test_config):
        result = {}
        start = 0.01
        end = 0.5 + 0.00001
        point = 64
        step = (end - start) / point
        for scale in np.arange(start, end, step):
            scale = truncate6(scale)
            self._oru.config_scale(scale)
            self.perform_waveform()
            time.sleep(3)
            result = self._sa.pc_fetch()
            self.disperform_waveform()
            # time.sleep(0.3)
            if len(result):
                self._determine_result(result, test_config, scale)
            if result["Channel Power (Total)"] > 48:
                break

    def run_test_oru(self):
        self.result_to_write = {}
        self._sa.pc_prepare()
        for test_config in self.config.test_config:
            oru_config_title = test_config["oru_config"]
            for oru_config in self.config.oru_config:
                if oru_config["oru_config"] == oru_config_title:
                    self._oru.config = oru_config
            sa_config_title = test_config["sa_config"]
            for sa_config in self.config.sa_config:
                if sa_config["sa_config"] == sa_config_title:
                    output_radio_frequency = sa_config["Output Radio Frequency"]
                    self._sa.pc_config_ccar_ref(output_radio_frequency)
            self.perform_sa_test(test_config["5gnr_config"], test_config["test_config"])
        self._write_result()

