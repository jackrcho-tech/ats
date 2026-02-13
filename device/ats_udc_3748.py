from device.ats_udc import ats_udc
from tool.logger import logger
from logic.ats_sync import ats_sync

class ats_udc_3748(ats_udc):
    def __init__(self, config):
        super().__init__(config)
        self._end_string = "OK" + self._terminated_character
        self._logger = logger
        self._sync = ats_sync()

    def init_udc_performance(self):
        self.set_mode(3)

    def set_lo(self, lo):
        try:
            self.write_and_read("udc_s_lo {}".format(lo))
        except:
            self._logger.print("UDC set LO [{}] errors".format(lo))
            self._sync.except_notify = [True, "UDC set LO [{}] errors".format(lo)]

    def set_mode(self, mode):
        # "none": 0,
        # "gps": 1,
        # "exter": 2,
        # "inter": 3
        self.write_and_read("udc_w_ckg-ref-mode {}".format(mode))

    def set_tx_channel(self, channel):
        self.write_and_read("udc_s_tx {}".format(channel))

    def set_direction_channel(self, direction, channel):
        self.write_and_read("udc_s_{} {}".format(direction, channel))

    def read_power_detection(self, direction, channel):
        if direction == "tx":
            return self.write_and_read("udc_r_txif-pdet {}".format(channel))
        else:
            return self.write_and_read("udc_r_rxrf-pdet {}".format(channel))

    def set_power_detection_tx(self, ch, freq):
        self.write_and_read("udc_r_txif-pdet {} {}".format(ch, freq))

    def set_power_detection_rx(self, ch):
        self.write_and_read("udc_r_rxrf-pdet {}".format(ch))

    def set_monitor(self, en="off"):
        self.write_and_read("udc_w_amp-monitor {}".format(en))

    def set_attenuation(self, channel, atten):
        # [ch] 1~4: Specific channel.
        # [1/2] 1: VGA1. 2: VGA2
        # [value] Attenuation value. Range is 0~31.
        self.write_and_read("udc_w_amp-att-txvca {} 1 {}".format(channel, atten))
        self.write_and_read("udc_w_amp-att-txvca {} 2 {}".format(channel, atten))




