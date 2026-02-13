import threading
import time
import datetime
import re
import numpy as np
from device.ats_m9384b import ats_m9384b
from device.ats_n9042b import ats_n9042b
from device.ats_udc_ntn import ats_udc_ntn
from tool.logger import logger
from logic.ats_sync import ats_sync
from device.ats_sg_dummy import ats_sg_dummy
from device.ats_sa_dummy import ats_sa_dummy
from device.ats_udc_ntn_dummy import ats_udc_ntn_dummy

class ats_sequencer_udc_performance_ntn(object):
    def __init__(self):
        self._sync = ats_sync()
        self._logger = logger
        self._udc = ats_udc_ntn_dummy()
        self._sg = ats_sg_dummy()
        self._sa = ats_sa_dummy()

        self.FREQ_LIMITS_TX = {
            "1": (27, 30),  # ka
            "2": (17.3, 20.2)   # k
        }
        self.FREQ_LIMITS_RX = {
            "1": (2, 6),  # ka
            "2": (0.9, 2.5)   # k
        }
        self.LO_LIMITS = {
            "1": (23.5, 27.5),  # ka
            "2": (16.35, 21.15)   # k
        }

    def setup(self, gui_params):
        self._gui_params = gui_params
    
    def pre_run(self):
        pass

    def action_sg_power(self, sg_power, cable_loss=0):
        power = sg_power + cable_loss
        self._logger.seq("[SG]power ACT({}) = sg_power EXP({}) + cable_loss({})".format(power, sg_power, cable_loss))
        self._sg.generate({"amp": power})

    def action_sa_measure(self, freq, cable_loss=0):
        rtn = self._sa.measure_evm({"freq": freq})
        tx_power = rtn["power"]
        self._logger.seq("[SA]tx_power(actual sa measured value) = {}".format(tx_power))
        if tx_power is not None:
            cali_tx_power = round(tx_power - cable_loss, 2)
            self._logger.seq("[SA]cali_tx_power({}) = tx_power({}) - cable_loss({})".format(cali_tx_power, tx_power, cable_loss))
        evm = round(rtn["evm"], 2)
        rtn = {"evm": evm, "eirp": cali_tx_power}
        return rtn

    def run_tx(self, callback_info):
        self._sg.prepare_evm({"sgen_path": "D:\\CATR\\FR2_400M_TM3.1a_120k.sgen"})
        self._sa.prepare_evm({"sgen_path": "D:\\CATR\\400mhz.state"})
        rtn = {}
        for channel in self._gui_params["channel"]:
            if channel == "1":
                band = "(1)ka"
            elif channel == "2":
                band = "(2)k"

            limit_low, limit_high = self.FREQ_LIMITS_TX[channel]
            limit_low_lo, limit_high_lo = self.LO_LIMITS[channel]
            rtn[channel] = {}
            self._udc.set_direction_channel("tx", channel)
            for sg_freq in self._gui_params["if_freq"][channel]:
                rtn[channel][sg_freq] = {}
                self._sg.generate({"freq": sg_freq})
                for sg_power in self._gui_params["sg_power"][channel]:
                    rtn[channel][sg_freq][sg_power] = {}
                    self.action_sg_power(sg_power)
                    for lo in self._gui_params["lo"][channel]:
                        rtn[channel][sg_freq][sg_power][lo] = {}
                        sa_freq = round(sg_freq + lo, 3)
                        if sa_freq < limit_low or sa_freq > limit_high:
                            callback_info("RF={} is overrange, continue".format(sa_freq))
                            for vout in self._gui_params["vout"]:
                                rtn[channel][sg_freq][sg_power][lo][vout] = {"eirp": None, "evm": None}
                            continue
                        if lo < limit_low_lo or lo > limit_high_lo:
                            callback_info("LO={} is overrange, continue".format(lo))
                            for vout in self._gui_params["vout"]:
                                rtn[channel][sg_freq][sg_power][lo][vout] = {"eirp": None, "evm": None}
                            continue
                        self._udc.set_lo("tx", channel, lo)
                        for vout in self._gui_params["vout"]:
                            if self._sync.udc_abort is True:
                                return None
                            self._udc.set_vout(vout)
                            rtn[channel][sg_freq][sg_power][lo][vout] = self.action_sa_measure(sa_freq)
                            callback_info("band={}, sg_freq={}, lo={}, vout={}, sg_power={}, result={}".format(band, sg_freq, lo, vout, sg_power, rtn[channel][sg_freq][sg_power][lo][vout]))
        return rtn

    def run_rx(self, callback_info):
        self._sg.prepare_evm({"sgen_path": "D:\\CATR\\FR2_400M_TM3.1a_120k.sgen"})
        self._sa.prepare_evm({"sgen_path": "D:\\CATR\\400mhz.state"})
        rtn = {}
        for channel in self._gui_params["channel"]:
            if channel == "1":
                band = "(1)ka"
            elif channel == "2":
                band = "(2)k"
            limit_low, limit_high = self.FREQ_LIMITS_RX[channel]
            limit_low_lo, limit_high_lo = self.LO_LIMITS[channel]
            rtn[channel] = {}
            self._udc.set_direction_channel("rx", channel)
            for sg_freq in self._gui_params["rf_freq"][channel]:
                rtn[channel][sg_freq] = {}
                self._sg.generate({"freq": sg_freq})
                for sg_power in self._gui_params["sg_power"][channel]:
                    rtn[channel][sg_freq][sg_power] = {}
                    self.action_sg_power(sg_power)
                    for lo in self._gui_params["lo"][channel]:
                        if self._sync.udc_abort is True:
                            return None
                        sa_freq = round(sg_freq - lo, 3)
                        if sa_freq < limit_low or sa_freq > limit_high:
                            callback_info("IF={} is overrange, continue".format(sa_freq))
                            rtn[channel][sg_freq][sg_power][lo] = {"eirp": None, "evm": None}
                            continue
                        if lo < limit_low_lo or lo > limit_high_lo:
                            callback_info("LO={} is overrange, continue".format(lo))
                            rtn[channel][sg_freq][sg_power][lo] = {"eirp": None, "evm": None}
                            continue
                        self._udc.set_lo("rx", channel, lo)
                        rtn[channel][sg_freq][sg_power][lo] = self.action_sa_measure(sa_freq)
                        callback_info("band={}, sg_freq={}, sg_power={}, lo={}, result={}".format(band, sg_freq, sg_power, lo, rtn[channel][sg_freq][sg_power][lo]))
        return rtn

    def udc_connect(self, com):
        config_udc = {}
        config_udc["port_name"] = "COM" + str(com)
        config_udc["baudrate"] = 115200
        config_udc["read_timeout"] = 3
        config_udc["lo"] = 35
        self._udc = ats_udc_ntn(config_udc)
        if self._udc.open() is True:
            self._udc.init_udc_performance()
            return True
        return False

    def udc_disconnect(self):
        if self._udc is not None:
            self._udc.close()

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
            self._logger.print("SG disable failed")

