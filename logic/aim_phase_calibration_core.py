import datetime
import os
import csv
import math
import random
import hashlib
import re
import time
import numpy as np
from device.ats_iris import ats_iris
from device.ats_iris_hoya import ats_iris_hoya
from device.ats_gelato import ats_gelato
from device.ats_gelato_hoya import ats_gelato_hoya
from device.ats_switch import ats_switch
from device.ats_udc import ats_udc
from device.ats_znb8 import ats_znb8
from tool.logger import logger
from tool.pather import pather
from logic.ats_sync import ats_sync


NUM_BEAM = 65
NUM_UNIT = 16  #from 1
NUM_ELEMENT = 4  #from 1
NUM_STATE = 64  #from 0
NUM_ROW = 33  #from 0

NUM_POL = 2
NUM_TRX = 2


SEQ_THETA = [0, 15, 15, 15, 15, 15, 15, 15, 15, 30, 30, 30, 30, 30, 30, 30, 
              30, 30, 30, 30, 30, 45, 45, 45, 45, 45, 45, 45, 45, 45, 45, 45, 
              45, 45, 45, 45, 45, 45, 45, 45, 45, 60, 60, 60, 60, 60, 60, 60, 
              60, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60, 60, 
              60]

SEQ_PHI = [0, 0, 45, 90, 135, 180, 225, 270, 315, 0, 30, 60, 90, 120, 150, 180, 
            210, 240, 270, 300, 330, 0, 18, 36, 54, 72, 90, 108, 126, 144, 162, 180, 
            198, 216, 234, 252, 270, 288, 306, 324, 342, 0, 15, 30, 45, 60, 75, 90, 
            105, 120, 135, 150, 165, 180, 195, 210, 225, 240, 255, 270, 285, 300, 315, 330, 
            345]

SEQ_X = [-17.5, -12.5, -7.5, -2.5, 2.5, 7.5, 12.5, 17.5, 
          17.5, 12.5, 7.5, 2.5, -2.5, -7.5, -12.5, -17.5, 
          -17.5, -12.5, -7.5, -2.5, 2.5, 7.5, 12.5, 17.5, 
          17.5, 12.5, 7.5, 2.5, -2.5, -7.5, -12.5, -17.5, 
          -17.5, -12.5, -7.5, -2.5, 2.5, 7.5, 12.5, 17.5, 
          17.5, 12.5, 7.5, 2.5, -2.5, -7.5, -12.5, -17.5, 
          -17.5, -12.5, -7.5, -2.5, 2.5, 7.5, 12.5, 17.5, 
          17.5, 12.5, 7.5, 2.5, -2.5, -7.5, -12.5, -17.5] 

SEQ_Y = [-17.5, -17.5, -17.5, -17.5, -17.5, -17.5, -17.5, -17.5,
          -12.5, -12.5, -12.5, -12.5, -12.5, -12.5, -12.5, -12.5,
          -7.5, -7.5, -7.5, -7.5, -7.5, -7.5, -7.5, -7.5,
          -2.5, -2.5, -2.5, -2.5, -2.5, -2.5, -2.5, -2.5,
          2.5, 2.5, 2.5, 2.5, 2.5, 2.5, 2.5, 2.5,
          7.5, 7.5, 7.5, 7.5, 7.5, 7.5, 7.5, 7.5,
          12.5, 12.5, 12.5, 12.5, 12.5, 12.5, 12.5, 12.5,
          17.5, 17.5, 17.5, 17.5, 17.5, 17.5, 17.5, 17.5]

operation_mode = ["full", 
                  "calibrate only", 
                  "write only"]

class aim_phase_calibration_core(object):
    def __init__(self, aim_type=None):
        self._udc = None
        self._vna = None
        self._aim_type = aim_type
        # self.element_running_sequence = [[16, 2], [16, 3], [15, 2], [15, 3], 
        #         [14, 2], [14, 3], [13, 2], [13, 3], 
        #         [13, 4], [13, 1], [14, 4], [14, 1], 
        #         [15, 4], [15, 1], [16, 4], [16, 1], 
        #         [12, 4], [12, 1], [11, 4], [11, 1], 
        #         [10, 4], [10, 1], [9, 4], [9, 1], 
        #         [9, 2], [9, 3], [10, 2], [10, 3], 
        #         [11, 2], [11, 3], [12, 2], [12, 3], 
        #         [8, 2], [8, 3], [7, 2], [7, 3], 
        #         [6, 2], [6, 3], [5, 2], [5, 3], 
        #         [5, 4], [5, 1], [6, 4], [6, 1],
        #         [7, 4], [7, 1], [8, 4], [8, 1],
        #         [4, 4], [4, 1], [3, 4], [3, 1],
        #         [2, 4], [2, 1], [1, 4], [1, 1],
        #         [1, 2], [1, 3], [2, 2], [2, 3], 
        #         [3, 2], [3, 3], [4, 2], [4, 3] ]
        self.element_running_sequence = [[16, 2], [16, 3], [15, 2], [15, 3], 
                [14, 2], [14, 3], [13, 2], [13, 3], 
                [13, 4], [13, 1], [14, 4], [14, 1], 
                [15, 4], [15, 1], [16, 4], [16, 1], 
                [9, 4], [9, 1], [10, 4], [10, 1], 
                [11, 4], [11, 1], [12, 4], [12, 1], 
                [12, 2], [12, 3], [11, 2], [11, 3], 
                [10, 2], [10, 3], [9, 2], [9, 3], 
                [8, 2], [8, 3], [7, 2], [7, 3], 
                [6, 2], [6, 3], [5, 2], [5, 3], 
                [5, 4], [5, 1], [6, 4], [6, 1],
                [7, 4], [7, 1], [8, 4], [8, 1],
                [1, 4], [1, 1], [2, 4], [2, 1],
                [3, 4], [3, 1], [4, 4], [4, 1],
                [4, 2], [4, 3], [3, 2], [3, 3], 
                [2, 2], [2, 3], [1, 2], [1, 3] ]
        self._aim_connect = False
        self._udc_connect = False
        self._switch_1_connect = False
        self._switch_2_connect = False

        self._sync = ats_sync()

        self._logger = logger
        try:
            self._vna = ats_znb8()
        except:
            self._logger.print("znb8 offline")

    def run_all(self, config):
        self.write_eeporm_information()
        self.calibrate()
        # self.calibrate_dummy()
        self.generate_data()
        self.write_eeporm_calibration_data()
        self.perform_checksum()
        
    def config_vna(self, freq_start, freq_end, freq_count=1):
        
        if self._vna is not None:
            self._vna.config("freq_start", freq_start)
            self._vna.config("freq_stop", freq_end)
            self._vna.config("sweep_point", freq_count)
            self._vna.initialize()

    def setup(self, gui_params):
        self._aim.pluto_pc_init()

        self._gui_params = gui_params
        
        self.udc_lo = self._gui_params["lo"]
        self._apo_enabled = self._gui_params["apo"]

        if self._udc is not None:
            self._udc.write_and_read("udc_w_lo_in_{}".format(self.udc_lo))
            self._udc.write_and_read("tt_w_plo_rfpwr_0")

        self.if_start = round(self._gui_params["if_start"])
        self.if_end = round(self._gui_params["if_end"])
        self.if_step = round(self._gui_params["if_step"])

        if self._apo_enabled is True:
            self.if_list = np.arange(self.if_start, self.if_end + self.if_step, self.if_step).tolist()
        else:
            self.if_list = [self._gui_params["if_start"]]
            self.if_end = self.if_start
        
        self.freq_count = len(self.if_list)

        self._logger.print("self.if_start={}, self.if_end={}, self.if_step={}".format(self.if_start, self.if_end, self.if_step))
        self._logger.print("self.if_list={}".format(self.if_list))
        self._logger.print("self.freq_count={}".format(self.freq_count))

        self.rf_list = []
        for i in range(self.freq_count):
            self.rf_list.append(round(self.if_list[i] + self.udc_lo))

        self._logger.print("self.rf_list={}".format(self.rf_list))

        self.config_vna(self.if_start, self.if_end, self.freq_count)
        
        running_start_time = datetime.datetime.now()
        self.cali_date = running_start_time.strftime("%Y%m%d%H%M")

        return True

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

    def finish(self):
        self._aim.disable_rf_path()

    def action_aim_direction(self, direction):
        assert direction in ["tx", "rx"]
        self._aim.set_direction(direction)
        
    def action_aim_rf_path(self, unit, direction, pol, element, step):
        assert direction in ["tx", "rx"]
        assert pol in ["v", "h"]
        direction = "1" if direction == "tx" else "2"
        pol = "1" if pol == "v" else "0"
        unit = unit + 1
        element = element + 1
        self._aim.set_rf_path(unit, direction, pol, element, step)

    def action_aim_rf_path_check(self, unit, direction, pol, element, step):
        assert direction in ["tx", "rx"]
        assert pol in ["v", "h"]
        direction = "1" if direction == "tx" else "2"
        pol = "1" if pol == "v" else "0"
        unit = unit + 1
        element = element + 1
        check_list = ["ok\r\n", "check failed\r\n"]
        return self._aim.check_rf_path(unit, direction, pol, element, step, check_list)

    def action_switch(self, pol):
        if pol == "v":
            self._switch_2.turn_off()
            self._switch_1.set_port(1)
            # self._logger.seq("[switch 1] set port 1")
        elif pol == "h":
            self._switch_1.turn_off()
            self._switch_2.set_port(1)
            # self._logger.seq("[switch 2] set port 1")

    def action_udc_direction(self, direction):
        if direction == "tx":
            self._udc.write_and_read("udc_s_trx1_rx")
            self._udc.write_and_read("udc_s_trx2_rx")
        elif direction == "rx":
            self._udc.write_and_read("udc_s_trx1_tx")
            self._udc.write_and_read("udc_s_trx2_tx")

    def write_eeporm_information(self):
        

        company = "Aethertek"
        sn = "000"
        hw_ver = "V2.0"

        info = self._gui_params

        if info["sn"] is not None and info["sn"] != "":
            sn = info["sn"]
        else:
            self._gui_params["sn"] = sn

        if "company" in info and info["company"] is not None and info["company"] != "":
            company = info["company"]
        if "hw_ver" in info and info["hw_ver"] is not None and info["hw_ver"] != "":
            hw_ver = info["hw_ver"]

        info = {}
        info["company"] = company
        info["sn"] = sn
        info["hw_ver"] = hw_ver
        info["cali_date"] = self.cali_date

        self._aim.write_eeprom_info(info)
        

    # def calibrate_dummy(self):
    #     self.phase_data = {}
    #     for unit in range(NUM_UNIT):
    #         self.phase_data[unit] = {}
    #         for direction in ["tx", "rx"]:
    #             self.phase_data[unit][direction] = {}
    #             for pol in ["v", "h"]:
    #                 self.phase_data[unit][direction][pol] = {}
    #                 for element in range(NUM_ELEMENT):
    #                     self.phase_data[unit][direction][pol][element] = {}
    #                     for step in range(NUM_STATE):
    #                         self.phase_data[unit][direction][pol][element][step] = -180.0 + (360.0/NUM_STATE) * step + random.uniform(-10.0, 10.0)

    def calibrate_1(self, index):
        if index == 0:
            self.phase_data = {}
            self.amplitude_data = {}
        
        unit = self.element_running_sequence[index][0]-1
        element = self.element_running_sequence[index][1]-1

        self._logger.seq("====================================================================================")
        self._logger.seq("calibrate unit{}-{}".format(unit+1, element+1))

        if unit not in self.phase_data:
            self.phase_data[unit] = {}
        if unit not in self.amplitude_data:
            self.amplitude_data[unit] = {}  

        for direction in ["tx", "rx"]:
            if self._sync.pluto_pc_abort is True:
                return {}
            if direction not in self.phase_data[unit]:
                self.phase_data[unit][direction] = {}
            if direction not in self.amplitude_data[unit]:
                self.amplitude_data[unit][direction] = {}
            param_s = "S21" if direction == "tx" else "S12"
            self.action_udc_direction(direction)
            self.action_aim_direction(direction)

            for pol in ["v", "h"]:
                if self._sync.pluto_pc_abort is True:
                    return {}
                if pol not in self.phase_data[unit][direction]:
                    self.phase_data[unit][direction][pol] = {}
                if pol not in self.amplitude_data[unit][direction]:
                    self.amplitude_data[unit][direction][pol] = {}
                self.action_switch(pol)
                self.phase_data[unit][direction][pol][element] = {}
                self.amplitude_data[unit][direction][pol][element] = {}
                
                if self._apo_enabled is True:
                    steps = 1
                else:
                    steps = NUM_STATE

                for step in range(steps):
                    if self._sync.pluto_pc_abort is True:
                        return {}
                    self.action_aim_rf_path(unit, direction, pol, element, step)
                    if step == 0 or self._apo_enabled is True:
                        start = time.time()
                        while time.time() - start < 3:
                            amps = self._vna.measure(param_s, 1)
                            for i in range(len(amps)):
                                amps[i] = (float)(amps[i].strip())
                            if amps[0] == 0:
                                time.sleep(0.1)
                                continue
                            elif amps[0] < -60:
                                time.sleep(0.1)
                                continue
                            else:
                                break
                        
                        self.amplitude_data[unit][direction][pol][element] = amps
                        
                        if self._sync.pluto_pc_amp_scan is True:
                            break
                        # self._logger.seq("self.amplitude_data[{}][{}][{}][{}] = {}".format(unit, direction, pol, element, self.amplitude_data[unit][direction][pol][element]))
                    # time.sleep(0.1)


                    start = time.time()
                    while time.time() - start < 3:

                        phases = self._vna.measure(param_s, 2)
                        for i in range(len(phases)):
                            phases[i] = (float)(phases[i].strip())
                            if self._apo_enabled is True:
                                phases[i] = round(phases[i] / (-5.625))
                        if phases[0] == 0:
                            time.sleep(0.1)
                            continue
                        else:
                            break
                    


                    if self._apo_enabled is True:
                        self.phase_data[unit][direction][pol][element][step] = phases
                    else:
                        self.phase_data[unit][direction][pol][element][step] = phases[0]
        
        rtn = {"index": index,
                "unit": unit, 
                "element": element, 
                "amplitude": {
                    "tx": {
                        "v": self.amplitude_data[unit]["tx"]["v"][element],
                        "h": self.amplitude_data[unit]["tx"]["h"][element]},
                    "rx": {
                        "v": self.amplitude_data[unit]["rx"]["v"][element],
                        "h": self.amplitude_data[unit]["rx"]["h"][element]}
                }}

        self._logger.seq("calibrate unit{}-{}, result={}".format(unit+1, element+1, rtn))
        self._logger.seq("====================================================================================")
        return rtn

    def control_check_1(self, index):
        control_check_num = 10
        if index == 0:
            self.control_check_data = {}
        
        unit = self.element_running_sequence[index][0]-1
        element = self.element_running_sequence[index][1]-1

        self._logger.seq("====================================================================================")
        self._logger.seq("control check unit{}-{}".format(unit+1, element+1))

        if unit not in self.control_check_data:
            self.control_check_data[unit] = {}
        
        for direction in ["tx"]:
            if self._sync.pluto_pc_abort is True:
                return {}
            if direction not in self.control_check_data[unit]:
                self.control_check_data[unit][direction] = {}
            
            self.action_aim_direction(direction)

            for pol in ["v"]:
                if self._sync.pluto_pc_abort is True:
                    return {}
                if pol not in self.control_check_data[unit][direction]:
                    self.control_check_data[unit][direction][pol] = {}
                self.control_check_data[unit][direction][pol][element] = {}
                for step in range(control_check_num):
                    if self._sync.pluto_pc_abort is True:
                        return {}
                    check_result = self.action_aim_rf_path_check(unit, direction, pol, element, step)
                    self.control_check_data[unit][direction][pol][element][step] = check_result
                    self._logger.seq("self.control_check_data[{}][{}][{}][{}][{}] = {}".format(unit, direction, pol, element, step, check_result))
        
        rtn = {"index": index,
               "unit": unit, 
               "element": element, 
               "check_result": self.control_check_data[unit]["tx"]["v"][element]
              }

        self._logger.seq("control check unit{}-{}, result={}".format(unit+1, element+1, rtn))
        self._logger.seq("====================================================================================")
        return rtn

    def calibrate(self):
        self.phase_data = {}
        self.amplitude_data = {}
        for unit in range(NUM_UNIT):
            self.phase_data[unit] = {}
            self.amplitude_data[unit] = {}
            for direction in ["tx", "rx"]:
                param_s = "S21" if direction == "tx" else "S12"
                self.phase_data[unit][direction] = {}
                self.amplitude_data[unit][direction] = {}
                self.action_udc_direction(direction)
                self.action_aim_direction(direction)
                for pol in ["v", "h"]:
                    self.phase_data[unit][direction][pol] = {}
                    self.amplitude_data[unit][direction][pol] = {}
                    self.action_switch(pol)
                    for element in range(NUM_ELEMENT):
                        self.phase_data[unit][direction][pol][element] = {}
                        self.amplitude_data[unit][direction][pol][element] = {}
                        for step in range(NUM_STATE):
                            self.action_aim_rf_path(unit, direction, pol, element, step)
                            if step == 0:
                                self.amplitude_data[unit][direction][pol][element] = (float)(self._vna.measure(param_s, 1).strip())
                                # self._logger.seq("self.amplitude_data[{}][{}][{}][{}] = {}".format(unit, direction, pol, element, self.amplitude_data[unit][direction][pol][element]))
                            self.phase_data[unit][direction][pol][element][step] = (float)(self._vna.measure(param_s, 2).strip())
                            # self._logger.seq("self.phase_data[{}][{}][{}][{}][{}] = {}".format(unit, direction, pol, element, step, self.phase_data[unit][direction][pol][element][step]))

    def generate_data(self):
        for freq in self.rf_list:
            for direction in ["tx", "rx"]:
                for pol in ["v", "h"]:
                    title = "{}_{}_{}_phase_{}_{}.csv".format(freq, direction.upper(), pol.upper(), self._gui_params["sn"], self.cali_date)
                    csv_path = pather.gen_log_path(title)
                    with open(csv_path, mode="w", newline='') as csv_file:
                        writer = csv.writer(csv_file)
                        row = ["IC"]
                        for step in range(NUM_STATE):
                            row.append(step)
                        writer.writerow(row)
                        for item in self.element_running_sequence:
                            unit = item[0] - 1
                            element = item[1] - 1
                            row = ["U{}-{}".format(unit + 1, element + 1)]
                            for k, v in self.phase_data[unit][direction][pol][element].items():
                                row.append(v)
                            writer.writerow(row)
                    title = "{}_{}_{}_amplitude_{}_{}.csv".format(freq, direction.upper(), pol.upper(), self._gui_params["sn"], self.cali_date)
                    csv_path = pather.gen_log_path(title)
                    with open(csv_path, mode="w", newline='') as csv_file:
                        writer = csv.writer(csv_file)
                        row = ["IC", "Amplitude"]
                        writer.writerow(row)
                        for item in self.element_running_sequence:
                            unit = item[0] - 1
                            element = item[1] - 1
                            row = ["U{}-{}".format(unit + 1, element + 1)]
                            row.append(self.amplitude_data[unit][direction][pol][element])
                            writer.writerow(row)
    
    def calculate_phase(self, x, y, lambda_value, theta, phi):
        euler = math.sqrt(math.pow(x, 2) + math.pow(y, 2))
        phase = 0.0
        phin = 0.0
        if y > 0:
            phin = 360 - math.acos(x / euler) * 180 / math.pi
        else:
            phin = math.acos(x / euler) * 180 / math.pi
    
        phase = (-1.0) * (2.0 * math.pi / lambda_value) * euler * math.sin(theta * math.pi / 180.0) * math.cos((phi - phin) * math.pi / 180.0) * 180.0 / math.pi

        if phase > 0:
            phase = phase % 360.0
        else:
            phase = phase % -360.0

        if phase < -180.0:
            phase = phase + 360.0
        elif phase > 180.0:
            phase = phase - 360.0
        
        return phase

    def seq_element_index(self, target):
        for index, item in enumerate(self.element_running_sequence):
            if item == target:
                return index
        return -1

    def state_from_phase(self, unit, element, direction, pol, phase):
        delta_0 = math.fabs(phase - self.phase_data[unit][direction][pol][element][0])
        target_index = 0
        for index in range(1, NUM_STATE):
            delta = math.fabs(phase - self.phase_data[unit][direction][pol][element][index])
            if delta < delta_0:
                delta_0 = delta
                target_index = index
        return target_index

    def normalize_eeprom_calibration_data(self):
        for direction in ["tx", "rx"]:
            for pol in ["v", "h"]:
                for freq in self.rf_list:
                    for beam in range(NUM_BEAM):
                        # self._logger.seq("direction={}, pol={}, freq={}, beam={}".format(direction, pol, freq, beam))
                        min_state = self.calibration_data[0][direction][pol][freq][beam][0]
                        for unit in range(NUM_UNIT):
                            for element in range(NUM_ELEMENT):
                                if self.calibration_data[unit][direction][pol][freq][beam][element] < min_state:
                                    min_state = self.calibration_data[unit][direction][pol][freq][beam][element]
                        for unit in range(NUM_UNIT):
                            for element in range(NUM_ELEMENT):
                                self.calibration_data[unit][direction][pol][freq][beam][element] = self.calibration_data[unit][direction][pol][freq][beam][element] - min_state
                                # self._logger.seq("[N] self.calibration_data[{}][{}][{}][{}][{}][{}] = {}".format(unit, direction, pol, freq, beam, element, self.calibration_data[unit][direction][pol][freq][beam][element]))

    def generate_eeprom_calibration_data(self):
        self.calibration_data = {}
        for unit in range(NUM_UNIT):
            self.calibration_data[unit] = {}
            for direction in ["tx", "rx"]:
                self.calibration_data[unit][direction] = {}
                for pol in ["v", "h"]:
                    self.calibration_data[unit][direction][pol] = {}
                    for freq in self.rf_list:
                        freq_value = (float)(freq)
                        lambda_value = 300.0 / freq_value
                        self.calibration_data[unit][direction][pol][freq] = {}
                        for beam in range(NUM_BEAM):
                            self.calibration_data[unit][direction][pol][freq][beam] = {}
                            theta = SEQ_THETA[beam]
                            phi = SEQ_PHI[beam]
                            for element in range(NUM_ELEMENT):
                                target = [unit + 1, element + 1]
                                # self._logger.seq("target={}".format(target))
                                x = SEQ_X[self.seq_element_index(target)]
                                y = SEQ_Y[self.seq_element_index(target)]
                                phase = self.calculate_phase(x, y, lambda_value, theta, phi)
                                # self._logger.seq("x={}, y={}, lambda_value={}, theta={}, phi={}".format(x, y, lambda_value, theta, phi))
                                # self._logger.seq("phase={}".format(phase))
                                state = self.state_from_phase(unit, element, direction, pol, phase)
                                self.calibration_data[unit][direction][pol][freq][beam][element] = state
                                # self._logger.seq("calibration_data[{}][{}][{}][{}][{}][{}]={}".format(unit, direction, pol, freq, beam, element, state))

        self.normalize_eeprom_calibration_data()

    def extract_UE(self, element):
        pattern = re.compile(r'\d+')
        numbers = pattern.findall(element)
        numbers = [int(num) for num in numbers]
        return numbers[0]-1, numbers[1]-1

    def preset_phase_data(self):
        self.phase_data = {}
        for unit in range(NUM_UNIT):
            self.phase_data[unit] = {}
            for direction in ["tx", "rx"]:
                self.phase_data[unit][direction] = {}
                for pol in ["v", "h"]:
                    self.phase_data[unit][direction][pol] = {}
                    for element in range(NUM_ELEMENT):
                        self.phase_data[unit][direction][pol][element] = {}

    def read_phase_data_from_csv(self):
        self.preset_phase_data()
        for freq in self.rf_list:
            for direction in ["tx", "rx"]:
                for pol in ["v", "h"]:
                    csv_path = pather.gen_log_path("{}_{}_{}_phase.csv".format(freq, direction.upper(), pol.upper()))
                    if os.path.exists(csv_path) is False:
                        return False
                    with open(csv_path, 'r', newline='', encoding='utf-8') as csvfile:
                        reader = csv.DictReader(csvfile)
                        for row in reader:
                            unit, element = self.extract_UE(row["IC"])
                            if self._apo_enabled is True:
                                steps = 1
                            else:
                                steps = NUM_STATE
                            for step in range(steps):
                                self.phase_data[unit][direction][pol][element][step] = (float)(row[str(step)])

    def write_eeporm_calibration_data(self):
        if self._gui_params["mode"] in [operation_mode[2]]:
            rtn = self.read_phase_data_from_csv()
            if rtn is False:
                raise Exception("reading phase csv errors")

        self._aim.set_cs(0)
        self._aim.clear_eeprom()
        self.generate_eeprom_calibration_data()
        self._aim.config_fbs(self.freq_count, NUM_ROW, NUM_POL, NUM_TRX)
        for unit in range(NUM_UNIT):
            for direction in ["tx", "rx"]:
                for pol in ["v", "h"]:
                    for freq in self.rf_list:
                        for row in range(NUM_ROW):
                            code1 = ""
                            code2 = ""
                            for element in range(NUM_ELEMENT, 0, -1):
                                if row == 32:
                                    code1 = code1 + "_0"
                                else:
                                    beam = row * 2 + 1
                                    code1 = code1 + "_{}".format(self.calibration_data[unit][direction][pol][freq][beam][element-1])
                            for element in range(NUM_ELEMENT, 0, -1):
                                beam = row * 2
                                code2 = code2 + "_{}".format(self.calibration_data[unit][direction][pol][freq][beam][element-1])
                            self._aim.write_fbs(unit + 1, direction, pol, freq, row, code1, code2)
        self._aim.save_fbs()
        

    def normalize_eeprom_calibration_data_apo(self):
        for freq_index in range(self.freq_count):
            for direction in ["tx", "rx"]:
                for pol in ["v", "h"]:
                    min_state = self.phase_data[0][direction][pol][0][0][freq_index]
                    for unit in range(0, NUM_UNIT):
                        for element in range(0, NUM_ELEMENT):
                            if self.phase_data[unit][direction][pol][element][0][freq_index] < min_state:
                                min_state = self.phase_data[unit][direction][pol][element][0][freq_index]
    
                    for unit in range(0, NUM_UNIT):
                        for element in range(0, NUM_ELEMENT):
                            self.phase_data[unit][direction][pol][element][0][freq_index] = self.phase_data[unit][direction][pol][element][0][freq_index] - min_state
                            if self.phase_data[unit][direction][pol][element][0][freq_index] > 63:
                                self.phase_data[unit][direction][pol][element][0][freq_index] = 0
                            # self._logger.print("[NOR] {}_{}: U{}-{}={}".format(direction, pol, unit+1, element+1, self.phase_data[unit][direction][pol][element][0]))

    def write_eeporm_calibration_data_apo(self):
        if self._gui_params["mode"] in [operation_mode[2]]:
            rtn = self.read_phase_data_from_csv()
            if rtn is False:
                raise Exception("reading phase csv errors")

        self._aim.set_cs(1)
        self._aim.clear_eeprom()
        self.normalize_eeprom_calibration_data_apo()

        for i in range(len(self.rf_list)):
            self._aim.set_apo_freq(round(self.rf_list[i]))
            for unit in range(NUM_UNIT):
                for direction in ["tx", "rx"]:
                    code = ""
                    for pol in ["h", "v"]:
                        for element in range(NUM_ELEMENT, 0, -1):
                            code = code + "_{}".format(self.phase_data[unit][direction][pol][element-1][0][i])
                    self._aim.write_apo(unit+1, direction, code, round(self.rf_list[i]))
        

    def aim_connect(self, com, type):
        self._aim = None
        self._aim_type = type
        if self._aim_type == "gelato":
            self._aim = ats_gelato("COM" + str(com), 230400, 180)
        elif self._aim_type == "gelato_hoya":
            self._aim = ats_gelato_hoya("COM" + str(com), 115200, 180)
        elif self._aim_type == "iris":
            self._aim = ats_iris("COM" + str(com), 230400, 180)
        elif self._aim_type == "iris_hoya":
            self._aim = ats_iris_hoya("COM" + str(com), 115200, 180)
        if self._aim.open() is True:
            self._aim.pluto_pc_init()
            self._aim_connect = True
        else:
            self._aim_connect = False
        return self._aim_connect

    def aim_disconnect(self):
        self._aim.close()
        self._aim_connect = False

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
        config["lo"] = lo

        self._udc = ats_udc(config)
        self._udc_connect = self._udc.open()
        return self._udc_connect
    
    def perform_checksum(self):
        if self._aim_type == "gelato_hoya" or self._aim_type == "iris_hoya":
            return 
        cali_data_start_addr = 0x00
        cali_data_stop_addr = 0xffff
        checksum_addr = 0x2000
        read_count = 64
        write_count = 16
        read_size = 1024

        eeprom_checksum = self._aim.read_eeprom_checksum()
        # self._logger.seq("eeprom_checksum={}".format(eeprom_checksum))

        read_cali_data_64 = {}
        for index in range(read_count):
            read_addr = cali_data_start_addr + index * read_size
            read_cali_data_64[index] = self._aim.read_eeprom(read_addr, read_size, "aimh")
            # self._logger.seq("read_cali_data_64[{}]={}".format(index, read_cali_data_64[index]))
        
        cali_data_16 = {}
        md5_cali_data_16 = {}
        for index in range(write_count):
            index2 = index * 4
            if index == 15 and self._aim_type == "gelato":
                cali_data_16[index] = read_cali_data_64[index2] + read_cali_data_64[index2+1] + read_cali_data_64[index2+3] + read_cali_data_64[index2+2]
            else:
                cali_data_16[index] = read_cali_data_64[index2] + read_cali_data_64[index2+1] + read_cali_data_64[index2+2] + read_cali_data_64[index2+3]
            # self._logger.seq("cali_data_16[{}]={}".format(index, cali_data_16[index]))
        
            binary_data = bytes.fromhex(cali_data_16[index])
            # self._logger.seq("binary_data={}".format(binary_data))
            _md5 = hashlib.md5()
            _md5.update(binary_data)

            hex_digest = _md5.hexdigest()
            # self._logger.seq("hex_digest = {}".format(hex_digest))

            digest = _md5.digest()
            # self._logger.seq("digest = {}".format(digest))
            
            digest1 = "{}_{}_{}_{}_{}_{}_{}_{}".format(hex(digest[0]), hex(digest[1]), hex(digest[2]), hex(digest[3]), hex(digest[4]), hex(digest[5]), hex(digest[6]), hex(digest[7]))
            digest2 = "{}_{}_{}_{}_{}_{}_{}_{}".format(hex(digest[8]), hex(digest[9]), hex(digest[10]), hex(digest[11]), hex(digest[12]), hex(digest[13]), hex(digest[14]), hex(digest[15]))
            # self._logger.seq("digest1 = {}".format(digest1))
            # self._logger.seq("digest2 = {}".format(digest2))

            if hex_digest in (eeprom_checksum[index]).lower():
                addr = checksum_addr + 16 * index
                self._aim.write_eeprom(addr, digest1)
                addr = addr + 16
                self._aim.write_eeprom(addr, digest2)
            else:
                self._logger.seq("EEPROM checksum errors")

    def read_calibration_data(self):
        pass




