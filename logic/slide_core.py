import time
import requests
import os
import datetime
from device.ats_slide_m2 import ats_slide_m2


class slide_core(object):
    def __init__(self):
        self._slide = None
        self._retry_timeout = 600


    def slide_handle_exception(self):
        self.slide_close()
        self.slide_power_cycle()

    def slide_open(self):
        if self._slide is not None:
            return
        time_start = time.time()
        while time.time() - time_start < self._retry_timeout:
            try:
                self._slide = ats_slide_m2()
            except:
                self.slide_handle_exception()
                continue
            break

    def slide_close(self):
        if self._slide is not None:
            self._slide.close_all()
            self._slide = None

    def action_slide(self, config):
        x_pos = config["x"]
        y_pos = config["y"]
        time_start = time.time()
        while time.time() - time_start < self._retry_timeout:
            try:
                self._slide.pmove([x_pos, y_pos])
            except:
                self.slide_handle_exception()
                self.slide_open()
                continue
            break
        if time.time() - time_start > self._retry_timeout:
            raise Exception("action_slide handling exception timeout")
        time.sleep(0.3)

    def run(self, config):
        rtn = self.action_slide(config)
        return rtn

    def slide_reset_position(self):
        self.action_slide({"x": 0, "y": 0})




