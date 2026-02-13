import threading
from logic.ats_sync import ats_sync
from device.ats_cmp200 import ats_cmp200

# To Do: open configurations
ACTION_CONFIG = [{"instru":"", "aim": {"beam": "1", "pol": "v"}, "switch": "1", "slide": ""},
                 {"instru":"", "aim": {"beam": "1", "pol": "h"}, "switch": "2", "slide": ""},
                 {"instru":"", "aim": {"beam": "42", "pol": "v"}, "switch": "3", "slide": ""},
                 {"instru":"", "aim": {"beam": "42", "pol": "h"}, "switch": "4", "slide": ""}, 
                 {"instru":"", "aim": {"beam": "48", "pol": "v"}, "switch": "6", "slide": ""},
                 {"instru":"", "aim": {"beam": "48", "pol": "h"}, "switch": "7", "slide": ""}]

class pluto_app(object):
    def __init__(self, config):
        self.config = config
        self._sync = ats_sync()
        self.action_initiate()

    def action_initiate(self):
        self._cmp200 = ats_cmp200()
        self._iris = ats_iris()
        self._iris.initialize() # ATC mode on
        pass

    def action_teardown(self):
        pass

    def action_aim(self, config):
        pass
            
    def action_switch(self, config):
        pass

    def action_slide(self, config):
        pass

    def _signal_generate(self, config):
        self.the_cmp200.generate(config)
        # To Do: update signal generating status

    def _signal_measure(self, config):
        return self.the_cmp200.measure(config)
    
    def results_display(self, results):
        print(results)

    def _demo_sequence(self):
        while self._sync.pluto_demo_running is True:
            for config in ACTION_CONFIG:
                self.action_aim(config["aim"])
                self.action_switch(config["switch"])
                self.action_slide(config["slide"])
                results = self._signal_measure(config["instru"])
                self.results_display(results)
                time.sleep(5)

    def _perform_demo(self):
        self._demo_thread = threading.Thread(target = self._demo_sequence)
        self._demo_thread.start()

    def _disperform_demo(self):
        self._demo_thread.join(timeout=10)

    def run(self):
        self._sync.pluto_demo_running = True
        self._signal_generate()
        self._perform_demo()

    def stop(self):
        self._sync.pluto_demo_running = False
        time.sleep(5)
        self._disperform_demo()

