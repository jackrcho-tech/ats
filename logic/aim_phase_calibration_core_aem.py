import datetime
import os
import csv
import math
import random
import hashlib
import re
import time
from device.ats_iris import ats_iris
from device.ats_gelato import ats_gelato
from device.ats_gelato_hoya import ats_gelato_hoya
from device.ats_osp220 import ats_osp220
from device.ats_udc import ats_udc
from device.ats_zna50 import ats_zna50
from tool.logger import logger
from tool.pather import pather
from logic.ats_sync import ats_sync
from logic.aim_phase_calibration_core import aim_phase_calibration_core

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

fe40_v = "(@F01M01(0116), F01M02(0011), F01M02(0012))"
fe40_h = "(@F01M01(0115), F01M01(0016), F01M02(0011), F01M02(0012))"

class aim_phase_calibration_core_aem(aim_phase_calibration_core):
    def __init__(self, aim_type=None):
        self._udc = None
        self._vna = None
        self._aim_type = aim_type
        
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

        self._sync = ats_sync()

        self._logger = logger
        try:
            self._vna = ats_zna50()
        except Exception as e:
            self._logger.seq("znb8 error: {}".format(e))
        try:
            self._switch = ats_osp220()
        except Exception as e:
            print("osp offline")
            self._logger.seq("osp error: {}".format(e))


    def setup(self, gui_params):
        self._gui_params = gui_params

        self.udc_lo = self._gui_params["lo"]
        self._apo_enabled = self._gui_params["apo"]

        if self._udc is not None:
            self._udc.write_and_read("udc_w_lo_in_{}".format(self.udc_lo))
            self._udc.write_and_read("tt_w_plo_rfpwr_0")
        
        param_if = self._gui_params["if"]
        param_if = round(param_if, 1)
        param_lo = self._gui_params["lo"]
        param_lo = round(param_lo, 1)

        if self._vna is not None:
            self._vna.config("freq_start", param_if + param_lo)
            self._vna.config("freq_stop", param_if + param_lo)
            self._vna.initialize()
        param_rf = param_if + self.udc_lo
        param_rf = round(param_rf, 1)
        self.freq_list = [param_rf]
        
        running_start_time = datetime.datetime.now()
        self.cali_date = running_start_time.strftime("%Y%m%d%H%M")

    def calibrate_2(self, index, pattern, pol):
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
            
            # for pol in ["v", "h"]:
            for i in range(1):           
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
                    if pattern == "cal with element":
                        self.action_aim_rf_path(unit, direction, pol, element, step)
                    elif pattern == "cal with array":
                        self.action_aim_rf_path_open(unit, direction, pol, element, step)
                    time.sleep(0.05)
                    if step == 0 or self._apo_enabled is True:
                        amp = 0.0
                        start = time.time()
                        while time.time() - start < 3:
                            amp = (float)(self._vna.measure(param_s, 1).strip())
                            if amp == 0:
                                time.sleep(0.1)
                                continue
                            elif amp < -60:
                                time.sleep(0.1)
                                continue
                            else:
                                break
                         
                        self.amplitude_data[unit][direction][pol][element][step] = amp 
                        if self._sync.pluto_pc_amp_scan is True:
                            break

                    elif self._apo_enabled is False:
                        amp = 0.0
                        start = time.time()
                        while time.time() - start < 3:
                            amp = (float)(self._vna.measure(param_s, 1).strip())
                            if amp == 0:
                                time.sleep(0.1)
                                continue
                            else:
                                break 
                        self.amplitude_data[unit][direction][pol][element][step] = amp 

                    phase = 0.0
                    start = time.time()
                    while time.time() - start < 3:
                        phase = (float)(self._vna.measure(param_s, 2).strip())
                        if phase == 0:
                            time.sleep(0.1)
                            continue
                        else:
                            break
                    self.phase_data[unit][direction][pol][element][step] = phase

                    if self._apo_enabled is True:
                        self.phase_data[unit][direction][pol][element][step] = round(self.phase_data[unit][direction][pol][element][step] / (-5.625))
        
        # rtn = {"index": index,
        #         "unit": unit, 
        #         "element": element, 
        #         "amplitude": {
        #             "tx": {
        #                 "v": self.amplitude_data[unit]["tx"]["v"][element][0],
        #                 "h": self.amplitude_data[unit]["tx"]["h"][element][0]
        #                 },
        #             "rx": {
        #                 "v": self.amplitude_data[unit]["rx"]["v"][element][0],
        #                 "h": self.amplitude_data[unit]["rx"]["h"][element][0]
        #                 }
        #         }}

        rtn = {"index": index,
                "unit": unit, 
                "element": element, 
                "amplitude": {
                    "tx": {
                        "amp": self.amplitude_data[unit]["tx"]["v"][element][0],
                        },
                    "rx": {
                        "amp": self.amplitude_data[unit]["rx"]["v"][element][0],
                        }
                }}

        self._logger.seq("calibrate unit{}-{}, result={}".format(unit+1, element+1, rtn))
        self._logger.seq("====================================================================================")
        return rtn
    
    def generate_data(self, pol):
        for freq in self.freq_list:
            # for direction in ["tx", "rx"]:
            for direction in ["tx"]:
                # for pol in ["v", "h"]:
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
                        row = ["IC"]
                        for step in range(NUM_STATE):
                            row.append(step)
                        writer.writerow(row)
                        for item in self.element_running_sequence:
                            unit = item[0] - 1
                            element = item[1] - 1
                            row = ["U{}-{}".format(unit + 1, element + 1)]
                            for k, v in self.amplitude_data[unit][direction][pol][element].items():
                                row.append(v)
                            writer.writerow(row)
                            
    def action_switch(self, pol):
        if pol == "v":
            self._switch.set_path(fe40_v)
        else:
            self._switch.set_path(fe40_h)
    
    def action_aim_rf_path_open(self, unit, direction, pol, element, step):
        assert direction in ["tx", "rx"]
        assert pol in ["v", "h"]
        direction = "1" if direction == "tx" else "2"
        pol = "1" if pol == "v" else "0"
        unit = unit + 1
        element = element + 1
        self._aim.set_rf_path_open(unit, direction, pol, element, step)
    


# dev 
    def calibrate_1(self, index, pattern, pol):
        if index == 0:
            self.phase_data = {}
            self.amplitude_data = {}
        
        unit = self.element_running_sequence[index][0]-1
        element = self.element_running_sequence[index][1]-1

        print("unit-element:{}-{}".format(unit+1, element+1))
        print(self.action_get_temperature())

        self._logger.seq("====================================================================================")
        self._logger.seq("calibrate unit{}-{}".format(unit+1, element+1))

        if unit not in self.phase_data:
            self.phase_data[unit] = {}
        if unit not in self.amplitude_data:
            self.amplitude_data[unit] = {}  

        # for direction in ["tx", "rx"]:
        for direction in ["tx"]:
            if self._sync.pluto_pc_abort is True:
                return {}
            if direction not in self.phase_data[unit]:
                self.phase_data[unit][direction] = {}
            if direction not in self.amplitude_data[unit]:
                self.amplitude_data[unit][direction] = {}
            param_s = "S21" if direction == "tx" else "S12"
            
            self.action_udc_direction(direction)
            self.action_aim_direction(direction)
            
            
            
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
                if pattern == "cal with element":
                    self.action_aim_rf_path(unit, direction, pol, element, step)
                elif pattern == "cal with array":
                    self.action_aim_rf_path_open(unit, direction, pol, element, step)
                time.sleep(0.05)
                if step == 0 or self._apo_enabled is True:
                    amp = 0.0
                    start = time.time()
                    while time.time() - start < 3:
                        amp = (float)(self._vna.measure(param_s, 1).strip())
                        if amp == 0:
                            time.sleep(0.1)
                            continue
                        elif amp < -60:
                            time.sleep(0.1)
                            continue
                        else:
                            break
                         
                    self.amplitude_data[unit][direction][pol][element][step] = amp 
                    if self._sync.pluto_pc_amp_scan is True:
                        break

                elif self._apo_enabled is False:
                    amp = 0.0
                    start = time.time()
                    while time.time() - start < 3:
                        amp = (float)(self._vna.measure(param_s, 1).strip())
                        if amp == 0:
                            time.sleep(0.1)
                            continue
                        else:
                            break 
                    self.amplitude_data[unit][direction][pol][element][step] = amp 

                phase = 0.0
                start = time.time()
                while time.time() - start < 3:
                    phase = (float)(self._vna.measure(param_s, 2).strip())
                    if phase == 0:
                        time.sleep(0.1)
                        continue
                    else:
                        break
                self.phase_data[unit][direction][pol][element][step] = phase

                if self._apo_enabled is True:
                    self.phase_data[unit][direction][pol][element][step] = round(self.phase_data[unit][direction][pol][element][step] / (-5.625))

        rtn = {"index": index,
                "unit": unit, 
                "element": element, 
                "amplitude": {
                    "tx": {
                        "amp": self.amplitude_data[unit]["tx"]["v"][element][0],
                        },
                    # "rx": {
                    #     "amp": self.amplitude_data[unit]["rx"]["v"][element][0],
                    #     }
                }}

        self._logger.seq("calibrate unit{}-{}, result={}".format(unit+1, element+1, rtn))
        self._logger.seq("====================================================================================")
        return rtn
    
    def action_get_temperature(self):
        rtn = self._aim.get_temperature()
        return rtn