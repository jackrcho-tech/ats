from device.ats_unicorn import ats_unicorn
from tool.logger import logger

class ats_unicorn_uart(ats_unicorn):
    def __init__(self, host_addr="10.10.50.10", username="root", password="root", port_name="", baudrate=115200, read_timeout=120):
        self._port_name = port_name
        self._baudrate = baudrate
        self._timeout = read_timeout
        self._terminated_character = "\r\n"
        self._logger = logger
        self.open()
        self._end_string = "ATK_DONE_OK"
        self.init_aim()

    def stop_aim(self):
        self.write_and_read("aimctl stop")
    
    def set_aim(self):
        self.write_and_read("aimctl set")

    def init_aim(self):
        self.write_and_read("aimctl uccmd admv4828_w_tc_enable 0")
        self.write_and_read("aimctl uccmd admv4828_w_band 1")
        self.write_and_read("aimctl lo 8000000")
        # self.write_and_read("aimctl restart")
        self.write("aimctl restart")

    