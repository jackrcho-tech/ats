from device.ats_udc_3748 import ats_udc_3748
from tool.logger import logger
from logic.ats_sync import ats_sync

class ats_udc_ntn(ats_udc_3748):

    def init_udc_performance(self):
        self.set_mode(3)

    def _confirm_direction(self, direction):
        if direction == "tx":
            return "tx"
            return 1
        elif direction == "rx":
            return "rx"
            return 2
        else:
            return direction

    def _confirm_channel(self, channel):
        if channel == "1":
            return "ka"
        elif channel == "2":
            return "k"
        else:
            return channel

    # def set_direction_band(self, direction, band):
    #     self.write_and_read("udc_s_{} {}".format(direction, band))

    def set_direction_channel(self, direction, channel):
        # same with set_direction_band
        channel = self._confirm_channel(channel)
        self.write_and_read("udc_s_{} {}".format(direction, channel))

    def set_lo(self, direction, channel, lo):
        direction = self._confirm_direction(direction)
        channel = self._confirm_channel(channel)
        self.write_and_read("udc_s_lo {} {} {}".format(direction, channel, lo))

    def set_monitor(self, en="off"):
        pass

    def set_vout(self, vout):
        # NTN參數為[vout 0~2.6]，為K band Tx的衰減， 2.6為沒有衰減，越接近0衰減越大，每 -0.1約衰減2 dBm
        self.write_and_read("tt_w_ad5601_vout {}".format(vout))




