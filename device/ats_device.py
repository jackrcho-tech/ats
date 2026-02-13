import time
from logic.ats_sync import ats_sync

class ats_device(object):
    def __init__(self):
        self._config = {}
        self._sync = ats_sync()
    
    @property
    def config(self):
        return self._config

    @config.setter
    def config(self, value):
        self._config = value
        self.config_device(self.config)

    def config_device(self, config):
        pass
