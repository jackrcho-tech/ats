
import random

class ats_udc_dummy(object):
    

    def init_udc_performance(self):
        pass

    def set_lo(self, lo):
        pass

    def set_mode(self, mode):
        pass

    def set_tx_channel(self, channel):
        pass

    def set_direction_channel(self, direction, channel):
        pass

    def read_power_detection(self, direction, channel):
        lower = -20.0
        upper = -10.0
        power = round(random.uniform(lower, upper), 2)
        return power

    def set_power_detection_tx(self, ch, freq):
        pass

    def set_power_detection_rx(self, ch):
        pass

    def set_monitor(self, en="off"):
        pass

    def set_attenuation(self, channel, atten):
        pass

    def close(self):
        pass







