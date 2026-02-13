from interface.ats_serial import ats_serial
import serial
from tool.logger import logger


class ats_switch(object):
    def __init__(self, port_name):
        # port_name = "/dev/tty.usbserial-AB0KWIJM" # config["port_name"]
        self._port_name = port_name
        self._baudrate = 230400 # config["baudrate"]
        self._read_timeout = 3 # config["read_timeout"]
        # self._serial_port = ats_serial(port_name, baudrate, read_timeout)
        self._terminated_character = "\r\n"
        self._end_string = "done" + self._terminated_character
        self._logger = logger
        self._port = None

    def open(self):
        try: 
            self._serial_port = ats_serial(self._port_name, self._baudrate, self._read_timeout)
        except:
            return False
        return True

    def write(self, command):
        self._serial_port.write(command + self._terminated_character)
        self._logger.seq("[switch {}] write {}".format(self._port_name, command))

    def read(self):
        return self._serial_port.read(self._end_string)

    def set_port(self, port):
        self.write("tt_rfc{}".format(port))
        return self.read()

    @property
    def port(self):
        return self._port

    @port.setter
    def port(self, port):
        self.set_port(port)

    def turn_off(self):
        self.write("tt_rfcoff")
        return self.read()

    def close(self):
        self._serial_port.close()




    