import datetime
import os
import csv
import math
import random
import hashlib
import re
import time
import numpy
from device.ats_unicorn_jio import ats_unicorn_jio
from device.ats_switch import ats_switch
from device.ats_udc import ats_udc
from device.ats_znb8 import ats_znb8
from tool.logger import logger
from tool.pather import pather
from logic.ats_sync import ats_sync
from logic.aim_phase_calibration_core_unicorn import aim_phase_calibration_core_unicorn

class aim_phase_calibration_core_unicorn_jio(aim_phase_calibration_core_unicorn):
    def __init__(self):
        super().__init__()

    def aim_connect(self, com):
        try:
            self._aim = ats_unicorn_jio(port_name="COM{}".format(com))
        except Exception as e:
            print(e)
            self._aim_connect = False
        else:
            self._aim_connect = True
        return self._aim_connect

    def action_switch(self, pol):
        if pol == "h":
            self._switch_2.turn_off()
            self._switch_1.set_port(1)
            self._logger.seq("[switch 1] set port 1")
        elif pol == "v":
            self._switch_1.turn_off()
            self._switch_2.set_port(1)
            self._logger.seq("[switch 2] set port 1")  
    
    def result_amp_checker(self, direction, result):
        _is_pass = False
        if direction == "tx":
            if result["amp"] >= -60:
                _is_pass = True
        elif direction == "rx":
            if result["amp"] >= -70: 
                _is_pass = True
        return _is_pass
    
    
