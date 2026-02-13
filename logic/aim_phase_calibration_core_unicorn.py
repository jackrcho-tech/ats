import datetime
import os
import csv
import math
import random
import hashlib
import re
import time
import numpy
from device.ats_unicorn_uart import ats_unicorn_uart
from device.ats_switch import ats_switch
from device.ats_udc import ats_udc
from device.ats_znb8 import ats_znb8
from tool.logger import logger
from tool.pather import pather
from logic.ats_sync import ats_sync

class aim_phase_calibration_core_unicorn(object):
    def __init__(self):
        self._aim_connect = False
        self._udc_connect = False
        self._switch_1_connect = False
        self._switch_2_connect = False
        self._sync = ats_sync()
        self._logger = logger

        self.vna_connect()
        
        self.udc_lo = 23
    
    def setup(self, gui_params):
        self._gui_params = gui_params
        
        self.udc_lo = self._gui_params["lo"]

        self._udc.write_and_read("udc_w_lo_in_{}".format(self.udc_lo))
        self._udc.write_and_read("tt_w_plo_rfpwr_0")

        self.param_if_start = self._gui_params["if_start"]
        self.param_if_start = round(self.param_if_start, 3)

        self.param_if_end = self._gui_params["if_end"]
        self.param_if_end = round(self.param_if_end, 3)

        self.param_if_step = self._gui_params["if_step"]
        self.param_if_step = round(self.param_if_step, 3)

        running_start_time = datetime.datetime.now()
        self.cali_date = running_start_time.strftime("%Y%m%d%H%M")

    def teardown(self):
        try:
            self._aim.close()
        except:
            self._logger.seq("AiM close failed")
        try:
            self._switch_1.close()
        except:
            self._logger.seq("switch 1 close failed")
        try:
            self._switch_2.close()
        except:
            self._logger.seq("switch 2 close failed")
        try:
            self._udc.close()
        except:
            self._logger.seq("UDC close failed")
        try:
            self._vna.close()
        except:
            self._logger.seq("VNA close failed")

    # Move all settings to action_aim_rf_path. Change XML file once.
    # def action_aim_direction(self, direction):
    #     assert direction in ["tx", "rx"]
    #     self._aim.set_direction(direction)
        
    def action_aim_rf_path(self, direction, pol, aim, unit, element):
        assert direction in ["tx", "rx"]
        assert pol in ["v", "h"]
        direction = "0" if direction == "tx" else "1"
        pol = "0" if pol == "v" else "1"
        aim = aim + 1
        unit = unit + 1
        element = element + 1
        self._aim.set_rf_path(direction, pol, aim, unit, element)

    def action_switch(self, pol):
        if pol == "v":
            self._switch_2.turn_off()
            self._switch_1.set_port(1)
            self._logger.seq("[switch 1] set port 1")
        elif pol == "h":
            self._switch_1.turn_off()
            self._switch_2.set_port(1)
            self._logger.seq("[switch 2] set port 1")

    def action_udc_direction(self, direction):
        if direction == "tx":
            self._udc.write_and_read("udc_s_trx1_rx")
            self._udc.write_and_read("udc_s_trx2_rx")
        elif direction == "rx":
            self._udc.write_and_read("udc_s_trx1_tx")
            self._udc.write_and_read("udc_s_trx2_tx")

    def calibrate_1(self, direction, pol, aim, unit, element):
        assert direction in ["tx", "rx"]
        assert pol in ["v", "h"]

        self.action_switch(pol)
        self.action_udc_direction(direction)
        # self.action_aim_direction(direction)
        self.action_aim_rf_path(direction, pol, aim, unit, element)

        if direction == "tx":
            param_s = "S21"
        else:
            param_s = "S12"

        rtn = {}
        for freq in numpy.arange(self.param_if_start, self.param_if_end + 0.0001, self.param_if_step):
            freq = round(freq, 3)
            self._vna.config("freq_start", freq)
            self._vna.config("freq_stop", freq)
            self._vna.initialize()
            amp = 0.0
            start = time.time()
            while time.time() - start < 3:
                amp = (float)(self._vna.measure(param_s, 1).strip())
                if amp == 0:
                    time.sleep(0.1)
                    continue
                elif amp < -70:
                    # break # debug only
                    time.sleep(0.1)
                    continue
                else:
                    break

            phase = 0.0
            start = time.time()
            while time.time() - start < 3:
                phase = (float)(self._vna.measure(param_s, 2).strip())
                if phase == 0:
                    time.sleep(0.1)
                    continue
                else:
                    break
            
            rtn[freq] = {"amp": amp,
                         "phase": phase}

        return rtn
    
    def phase_offset_calculator(self, phase):
        p_offset = round(phase/5.625)
        if p_offset == 32:
            p_offset = -32
        return p_offset

    def aim_connect(self, com):
        host_addr="10.10.50.10"
        username = "root"
        password = "root"
        try:
            print("host_addr={}".format(host_addr))
            self._aim = ats_unicorn_uart(port_name="COM{}".format(com))
        except Exception as e:
            print(e)
            self._aim_connect = False
        else:
            self._aim_connect = True
        return self._aim_connect

    def switch_1_connect(self, com):
        self._switch_1 = ats_switch("COM" + str(com))
        if self._switch_1.open() is True:
            self._switch_1_connect = True   
        else:
            self._switch_1_connect = False
        return self._switch_1_connect

    def switch_2_connect(self, com):
        self._switch_2 = ats_switch("COM" + str(com))
        if self._switch_2.open() is True:
            self._switch_2_connect = True   
        else:
            self._switch_2_connect = False
        return self._switch_2_connect

    def udc_connect(self, com, lo):
        config = {}
        config["port_name"] = "COM" + str(com)
        config["baudrate"] = 230400
        config["read_timeout"] = 3
        config["lo"] = (float)(lo)

        self._udc = ats_udc(config)
        self._udc_connect = self._udc.open()
        # return self._udc_connect

        if self._udc_connect is True:
            self._udc.write_and_read("udc_w_lo_in_{}".format(self.udc_lo))
            self._udc.write_and_read("tt_w_plo_rfpwr_0")
        
        return self._udc_connect
    
    def write_p_offset_to_bin(self, title, config = ""):
        bin_path = pather.gen_log_path(title)
        aim = config["aim"]
        unit = config["unit"]
        element = config["element"]
        if config["direction"] == "tx":
            direction = "0"
        else:
            direction = "1"
        if config["pol"] == "v":
            pol = "0"
        else:
            pol = "1"
        phase = "0"
        gain = "0"
        p_offset = config["p_offset"]
        line = "<params>{} {} {} {} {} {} {} {}</params>\r".format(aim, pol, direction, unit+1, element+1, phase, gain, p_offset)
        with open(bin_path, mode='a') as file:
            file.write(line)
        
    def bin_format_path_checker(self, aim_list):
        for freq in numpy.arange(self.param_if_start, self.param_if_end + 0.001, self.param_if_step):
            for aim in aim_list: 
                bin_path = pather.gen_log_path("data_{}GHz.bin.{}".format(freq, aim+1))
            
                if os.path.exists(bin_path):
                    os.remove(bin_path)

    def result_amp_checker(self, direction, result):
        _is_pass = False
        if direction == "tx":
            if result["amp"] >= -60:
                _is_pass = True
        elif direction == "rx":
            if result["amp"] >= -70: 
                _is_pass = True
        return _is_pass
        
    def vna_connect(self):
        try:
            self._vna = ats_znb8()
        except Exception as e:
            self._logger.seq("znb8 error: {}".format(e))
            print("znb8 error: {}".format(e))  
        
