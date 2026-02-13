import threading
import time
import datetime
from logic.ats_sync import ats_sync
from device.ats_cmp200 import ats_cmp200
from device.ats_iris import ats_iris
from device.ats_switch import ats_switch

# To Do: open configurations
ACTION_CONFIG = [{"instru":"", "aim": {"beam": "1", "pol": "v"}, "switch": "1", "slide": ""},
                 {"instru":"", "aim": {"beam": "1", "pol": "h"}, "switch": "2", "slide": ""},
                 {"instru":"", "aim": {"beam": "13", "pol": "v"}, "switch": "3", "slide": ""},
                 {"instru":"", "aim": {"beam": "13", "pol": "h"}, "switch": "4", "slide": ""}, 
                 {"instru":"", "aim": {"beam": "16", "pol": "v"}, "switch": "5", "slide": ""},
                 {"instru":"", "aim": {"beam": "16", "pol": "h"}, "switch": "6", "slide": ""}]


class pluto_core(object):
    def __init__(self):
        self._sync = ats_sync()
        self.action_initiate()
        self.status_iris = False
        self.status_switch = False

    def action_initiate(self):
        self._cmp200 = ats_cmp200()

    def action_teardown(self):
        pass

    def action_aim(self, config):
        if config["pol"] == "v":
            pol_v_beam = config["beam"]
            pol_h_beam = 0
            color = "#ff7e40"
        elif config["pol"] == "h":
            pol_v_beam = 0
            pol_h_beam = config["beam"]
            color = "#ffb808"

        # polhFreq = polvFreq = 28.7
        self._the_iris.set_phase_beam(28.7, pol_h_beam, 28.7, pol_v_beam)
        
    def action_switch(self, config):
        self._the_switch.set_port(config)

    def action_slide(self, config):
        pass

    def _signal_generate(self, config):
        # To Do: update signal generating status
        try:
            self._cmp200.generate(config)
        except:
            self.report_cmp200_error()

    def _signal_measure(self, config):
        try:
            rtn_signal = self._cmp200.measure(config)
        except:
            rtn_signal = None
        finally:
            return rtn_signal

    def pre_run(self):
        self._sync.pluto_demo_running = True
        self._signal_generate({})
        
    def run(self, config):
        self.action_aim(config["aim"])
        self.action_switch(config["switch"])
        return self._signal_measure(config["instru"])

    def iris_connect(self, com):
        self._the_iris = ats_iris("COM" + str(com))
        if self._the_iris.open() is True:
            self._the_iris.initialize()
            return True
        return False

    def switch_connect(self, com):
        self._the_switch = ats_switch("COM" + str(com))
        return self._the_switch.open()



