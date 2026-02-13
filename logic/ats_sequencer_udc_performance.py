import threading
import time
import datetime
import re
import numpy as np
from device.ats_m9384b import ats_m9384b
from device.ats_n9042b import ats_n9042b
from device.ats_udc_3748 import ats_udc_3748
from tool.logger import logger
from logic.ats_sync import ats_sync
from device.ats_sg_dummy import ats_sg_dummy
from device.ats_sa_dummy import ats_sa_dummy
from device.ats_udc_dummy import ats_udc_dummy

class ats_sequencer_udc_performance(object):
    def __init__(self):
        self._sync = ats_sync()
        self._logger = logger

        self._udc = ats_udc_dummy()

        try:
            resource_name = "TCPIP0::192.168.17.6::INSTR"
            # resource_name = "TCPIP0::192.168.17.xxx::INSTR"
            self._sg = ats_m9384b(resource_name)
        except:
            self._logger.print("SG offline")
            self._sg = ats_sg_dummy()
        
        try:
            resource_name = "TCPIP0::192.168.17.68::INSTR"
            # resource_name = "TCPIP0::192.168.17.xxx::INSTR"
            self._sa = ats_n9042b(resource_name)
        except:
            self._logger.print("SA offline")
            self._sa = ats_sa_dummy()

        self.test_mode_list = ["tx_400mhz", "tx_800mhz", "tx_800mhz_atten", "rx_400mhz", "rx_800mhz", "loopback_800mhz"]
        self.test_mode_config = {
            "tx_400mhz": ["Power detection (dBm)", "EVM (%)", "RF Output (dBm)"],
            "tx_800mhz": ["CC0", "CC1", "CC2", "CC3", "CC4", "CC5", "CC6", "CC7"],
            "tx_800mhz_atten": ["CC0", "CC1", "CC2", "CC3", "CC4", "CC5", "CC6", "CC7"],
            "rx_400mhz": ["Power detection (dBm)", "EVM (%)", "RF Output (dBm)"],
            "rx_800mhz": ["CC0", "CC1", "CC2", "CC3", "CC4", "CC5", "CC6", "CC7"],
            "loopback_800mhz": ["CC0", "CC1", "CC2", "CC3", "CC4", "CC5", "CC6", "CC7"]
        }

    def status_sg(self):
        return False if self._sg is None else True

    def status_sa(self):
        return False if self._sa is None else True

    def set_gui_params(self, gui_params):
        self._gui_params = gui_params
        if gui_params["udc_type"] == "3748":
            try:
                self._udc.set_monitor("off")
            except:
                pass
    
    def pre_run(self, direction, channel, mode):
        

        test_mode = "{}_{}".format(direction, mode)
        config = self._gui_params["json_config"]["test_mode"][test_mode]
        # print("self._gui_params[json_config]={}".format(self._gui_params["json_config"]))
        # print("direction={}".format(direction))
        # print("channel={}".format(channel))
        # print("mode={}".format(mode))
        # print("config={}".format(config))
        self._sg.prepare_evm({"sgen_path": config["sg_recall_file"]})
        self._sa.prepare_evm({"sgen_path": config["sa_recall_file"]})

        self._direction = direction
        self._channel = channel
        if direction == "loopback":
            if channel == "12":
                self._udc.set_direction_channel("tx", "1")
                self._udc.set_direction_channel("rx", "2")
            else:
                self._udc.set_direction_channel("tx", "3")
                self._udc.set_direction_channel("rx", "4")
        else:
            self._udc.set_direction_channel(direction, channel)

            
        self._lo = config["lo"]
        self._rf = config["rf"]
        self._if = config["if"][0]
        self._sg_amp = config["sg_amp"]
        if "atten" in config.keys():
            self._atten = config["atten"]
            self._udc.set_attenuation(self._channel, self._atten)

    def post_run(self):
        self._sg.end()

    def run(self, callback_info, direction, channel, mode):
        test_mode = "{}_{}".format(direction, mode)
        self.pre_run(direction, channel, mode)
        key_list = self.test_mode_config[test_mode]
        results = {}
        for index, lo in enumerate(self._lo):
            if self._sync.except_notify[0] is True:
                return None
            self._udc.set_lo(lo)
            results[lo] = {}
            rf = self._rf[index]
                
            if test_mode == "tx_400mhz":
                self._sg.generate({"freq": self._if, "amp": self._sg_amp})
                measured_value = self._sa.measure_evm({"freq": rf})
                power_detection = self._udc.read_power_detection(self._direction, self._channel)
                value_list = [power_detection, measured_value["evm"], measured_value["power"]]
            elif test_mode in ["tx_800mhz", "tx_800mhz_atten"]:
                self._sg.generate({"freq": self._if, "amp": self._sg_amp})
                self._sa.measure_evm({"freq": rf})
                self._sa.set_mech_atten(8)
                measured_value = []
                for cc in range(8):
                    measured_value.append(self._sa.fetch_evm_cc(cc)["evm"])
                value_list = measured_value
            elif test_mode == "rx_400mhz":
                self._sg.generate({"freq": rf, "amp": self._sg_amp})
                measured_value = self._sa.measure_evm({"freq": self._if})
                power_detection = self._udc.read_power_detection(self._direction, self._channel)
                value_list = [power_detection, measured_value["evm"], measured_value["power"]]
            elif test_mode == "rx_800mhz":
                self._sg.generate({"freq": rf, "amp": self._sg_amp})
                self._sa.measure_evm({"freq": self._if})
                self._sa.set_mech_atten(8)
                measured_value = []
                for cc in range(8):
                    measured_value.append(self._sa.fetch_evm_cc(cc)["evm"])
                value_list = measured_value
            elif test_mode in ["loopback_800mhz"]:
                self._sg.generate({"freq": self._if, "amp": self._sg_amp})
                self._sa.measure_evm({"freq": self._if})
                self._sa.set_mech_atten(8)
                measured_value = []
                for cc in range(8):
                    measured_value.append(self._sa.fetch_evm_cc(cc)["evm"])
                value_list = measured_value
                
            results[lo][rf] = dict(zip(key_list, value_list))
            info = "test mode={}, channel={}, lo={}, rf={}, result={}".format(test_mode, channel, lo, rf, results[lo][rf])
            callback_info(info)
                
                
                

        return results

    def udc_connect(self, com):
        config_udc = {}
        config_udc["port_name"] = "COM" + str(com)
        config_udc["baudrate"] = 230400
        config_udc["read_timeout"] = 3
        config_udc["lo"] = 35
        self._udc = ats_udc_3748(config_udc)
        if self._udc.open() is True:
            self._udc.init_udc_performance()
            return True
        return False

    def udc_disconnect(self):
        self._udc.close()

    def teardown(self):
        self.finish()

        try:
            self._udc.close()
        except:
            self._logger.seq("UDC close failed")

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






