import threading
import time
import numpy as np
import csv
import datetime
from device.ats_n9021b import ats_n9021b
from device.ats_udc0508 import ats_udc0508
from device.ats_udc3748 import ats_udc3748
from device.ats_m9384b import ats_m9384b

from logic.ats_sequencer_udc_3748 import ats_sequencer_udc_3748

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


class ats_sequencer_udc_0508(ats_sequencer_udc_3748):
    def __init__(self, config):
        pass

    def sg_connect(self, resource_ip):
        resource_name = "TCPIP0::{}::inst0::INSTR".format(resource_ip)
        try:
            self._sg = ats_m9384b(resource_name)
            sg_connect = True
        except:
            print("SG offline")
            sg_connect = False
        return sg_connect
        
    def sa_connect(self, resource_ip):
        resource_name = "TCPIP0::{}::inst0::INSTR".format(resource_ip)
        try:
            self._sa = ats_n9021b(resource_name)
            sa_connect = True
        except:
            print("SA offline")
            sa_connect = False
        return sa_connect

    def udc_connect(self, config, product = "udc0508"):
        if product.lower() == "udc0508":
            try:
                self._udc = ats_udc0508(config)
                udc_connect = True
            except:
                print("UDC offline")
                udc_connect = False
        elif product.lower() == "udc3748":
            try:
                self._udc = ats_udc3748(config)
                udc_connect = True
            except:
                print("UDC offline")
                udc_connect = False 
        return udc_connect
    
    def init_instrument(self, config_udc):
        config = {}
        config["sgen_path"] = "D:\\test8.sgen"
        self._sg.prepare(config)
        self._sa.prepare(config)      
        mode = config_udc["mode"]
        direction = config_udc["direction"]
        self._udc.config_udc_mode(mode)
        self._udc.config_udc_channel(direction)

    def measure_power_evm(self, config):
        self._cable_loss = {}
        freq_lo = config["freq_lo"]
        freq_gen = config["freq_gen"]
        freq_meas = config["freq_meas"]
        amp = config["amp"]
        self._udc.config_udc_lo(freq_lo)
        self.generate(freq_gen, amp)
        results = self.measure(freq_meas)
        return results

    def teardown(self):
        self._sg.end()

    def run_test(self, direction, sn):
        self._udc.config_udc_mode()
        config = {}
        config["sgen_path"] = "D:\\test8.sgen"
        self._sg.prepare(config)
        self._sa.prepare(config)

        current_time = datetime.datetime.now()
        
        self._cable_loss = {}

        results_to_write = []
        row = ["udc(GHz)", "sg(GHz)", "sa(GHz)", "amplitude(dBm)", "EVM(%)", "power(dBm)"]
        results_to_write.append(row)

        self._udc.config_udc_channel(direction)

        if "tx" in direction and "rx" in direction:
            for freq_lo in np.arange(LO_MIN, LO_MAX + MAGIC_OVERHEAD, LO_STEP):
                for freq_if in np.arange(IF_MIN, IF_MAX + MAGIC_OVERHEAD, IF_STEP):
                    freq_rf = freq_if
                    freq_limit = freq_if + freq_lo
                    if freq_limit >= RF_MIN and freq_limit <= RF_MAX:
                        for amp in np.arange(AMP_MIN, AMP_MAX + MAGIC_OVERHEAD, AMP_STEP):
                            print("\n\n{}, udc={}GHz, sg={}GHz, sa={}.GHz, amp={}dBm".format(direction, freq_lo, freq_if, freq_rf, amp))
                            self._udc.config_udc_lo(freq_lo)
                            self.generate(freq_if, amp)
                            results = self.measure(freq_rf)
                            # self.screenshot_sa("{}_udc{}_sg{}_sa{}_amp{}.png".format(k, freq_lo, freq_if, freq_rf, amp))
                            print("EVM={}%, power={}dBm".format(results["evm"], results["power"]))
                            row = [freq_lo, freq_if, freq_rf, amp, results["evm"], results["power"]]
                            results_to_write.append(row)
                self._write_csv_results(results_to_write, "ats_udc_{}_{}_{}".format(sn, direction, current_time.strftime("_%Y_%m_%d_%H_%M_%S")))
                results_to_write = []
        elif "tx" in direction:
            for freq_lo in np.arange(LO_MIN, LO_MAX + MAGIC_OVERHEAD, LO_STEP):
                for freq_if in np.arange(IF_MIN, IF_MAX + MAGIC_OVERHEAD, IF_STEP):
                    freq_rf = freq_if + freq_lo
                    if freq_rf >= RF_MIN and freq_rf <= RF_MAX:
                        for amp in np.arange(AMP_MIN, AMP_MAX + MAGIC_OVERHEAD, AMP_STEP):
                            print("\n\n{}, udc={}GHz, sg={}GHz, sa={}.GHz, amp={}dBm".format(direction, freq_lo, freq_if, freq_rf, amp))
                            self._udc.config_udc_lo(freq_lo)
                            self.generate(freq_if, amp)
                            results = self.measure(freq_rf)
                            # self.screenshot_sa("{}_udc{}_sg{}_sa{}_amp{}.png".format(k, freq_lo, freq_if, freq_rf, amp))
                            print("EVM={}%, power={}dBm".format(results["evm"], results["power"]))
                            row = [freq_lo, freq_if, freq_rf, amp, results["evm"], results["power"]]
                            results_to_write.append(row)
                self._write_csv_results(results_to_write, "ats_udc_{}_{}_{}".format(sn, direction, current_time.strftime("_%Y_%m_%d_%H_%M_%S")))
                results_to_write = []
        elif "rx" in direction:
            for freq_lo in np.arange(LO_MIN, LO_MAX + MAGIC_OVERHEAD, LO_STEP):
                for freq_rf in np.arange(RF_MIN, RF_MAX + MAGIC_OVERHEAD, RF_STEP):
                    freq_if = freq_rf - freq_lo
                    if freq_if >= IF_MIN and freq_if <= IF_MAX:
                        for amp in np.arange(AMP_MIN, AMP_MAX + MAGIC_OVERHEAD, AMP_STEP):
                            print("\n\n{}, udc={}GHz, sg={}GHz, sa={}.GHz, amp={}dBm".format(direction, freq_lo, freq_rf, freq_if, amp))
                            self._udc.config_udc_lo(freq_lo)
                            self.generate(freq_rf, amp)
                            results = self.measure(freq_if)
                            # self.screenshot_sa("{}_udc{}_sg{}_sa{}_amp{}.png".format(k, freq_lo, freq_rf, freq_if, amp))
                            print("EVM={}%, power={}dBm".format(results["evm"], results["power"]))
                            row = [freq_lo, freq_rf, freq_if, amp, results["evm"], results["power"]]
                            results_to_write.append(row)
                self._write_csv_results(results_to_write, "ats_udc_{}_{}_{}".format(sn, direction, current_time.strftime("_%Y_%m_%d_%H_%M_%S")))
                results_to_write = []
        self._sg.end()
    
