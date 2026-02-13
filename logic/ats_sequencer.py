import os

class ats_sequencer(object):
    def __init__(self, config=None):
        self.config = config
        self.py_path = os.path.dirname(os.path.realpath(__file__))
        self.py_path = self.py_path + "\\"

    def perform_waveform(self):
        pass

    def disperform_waveform(self):
        pass