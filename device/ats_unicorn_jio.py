from tool.logger import logger
from device.ats_aim import ats_aim

class ats_unicorn_jio(ats_aim):
    def __init__(self, port_name="", baudrate=115200, read_timeout=120):
        self._port_name = port_name
        self._baudrate = baudrate
        self._timeout = read_timeout
        self._terminated_character = "\r\n"
        self._end_string = "ATK_DONE_OK"
        self._logger = logger()
        self.open()
        self.init_aim()

    def stop_aim(self):
        self.write_and_read("aimctl stop")
    
    def set_aim(self):
        self.write_and_read("aimctl set")

    def init_aim(self):
        self.write_and_read("aimctl uccmd bfr_w_tc_enable 0")
        self.write_and_read("aimctl uccmd unicorn_w_atten_chain 1_0_0_0_0_0")
        self.write_and_read("aimctl uccmd unicorn_w_atten_chain 1_1_0_0_0_0")
        self.write_and_read("aimctl uccmd unicorn_rw_mem9527 0x43c00024_0x000FFFF3")
        self.write_and_read("aimctl uccmd synth_w_lo 8000000")
        self.write_and_read("aimctl uccmd udc_w_lo_filter 4_5.75")

    def set_rf_path(self, direction, pol, aim, unit, element):
        self.write_and_read("aimctl uccmd bfr_w_bypass_ch {}_{}_{}_{}_{}_0_0_0_0_1".format(aim, pol, direction, unit, element))
    