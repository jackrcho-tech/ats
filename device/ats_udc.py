from interface.ats_serial import ats_serial
from tool.logger import logger

class ats_udc(object):
    def __init__(self, config):
        self._port_name = config["port_name"]
        self._baudrate = config["baudrate"]
        self._timeout = config["read_timeout"]
        self._lo = config["lo"]
        self._terminated_character = "\r\n"
        self._end_string = "ok" + self._terminated_character
        self._logger = logger

    def open(self):   
        try: 
            self._serial_port = ats_serial(self._port_name, self._baudrate, self._timeout)
        except Exception as e:
            print("except:{}".format(e))
            return False
        if self._serial_port is not None:
            return True
        return False

    def close(self):
        self._serial_port.close()

    def write(self, command):
        self._serial_port.write(command + self._terminated_character)

    def read(self):
        return self._serial_port.read(self._end_string, cs=False)

    def write_and_read(self, command): 
        self.write(command)
        self._logger.seq("[UDC] write: {}".format(command))
        rtn = self.read()
        self._logger.seq("[UDC] read: {}".format(rtn))
        return rtn

    def pluto_init(self):
        # self.write_and_read("tt_s_10_0")
        # self.write_and_read("udc_s_trx1_rx")
        # self.write_and_read("udc_s_trx2_rx")
        print("udc set lo={}".format(self._lo))
        self.write_and_read("udc_w_lo_in_{}".format(self._lo))
        # self.write_and_read("tt_s_9_1")

    def set_direction(self, direction):
        assert direction in ["tx", "rx"]
        if direction == "tx":
            # self.write_and_read("udc_s_trx1_rx")
            # self.write_and_read("udc_s_trx2_rx")
            self.write_and_read("udc_s_rx_1")
            self.write_and_read("udc_s_rx_2")
        else:
            # self.write_and_read("udc_s_tx_1")
            # self.write_and_read("udc_s_tx_2")
            self.write_and_read("udc_s_trx1_tx")
            self.write_and_read("udc_s_trx2_tx")

    def set_lo(self, lo):
        self.write_and_read("udc_w_lo_in_{}".format(lo))

    def pluto_set_direction(self, direction):
        self.set_direction(direction)



