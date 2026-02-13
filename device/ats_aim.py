from interface.ats_serial import ats_serial
import serial
from tool.logger import logger

class ats_aim(object):
    def __init__(self, port_name, baudrate = 230400, read_timeout = 120):
        self._port_name = port_name
        self._baudrate = baudrate
        self._timeout = read_timeout
        self._terminated_character = "\r\n"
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

    def write(self, buffer):
        return self._serial_port.write(buffer + self._terminated_character)

    def read(self, term=""):
        if len(term) > 0:
            return self._serial_port.read(term)
        return self._serial_port.read(self._end_string)
    
    def write_and_read(self, buffer, end_string=""): 
        temp = self._end_string
        if len(end_string) > 0:    
            self._end_string = end_string
        self.write(buffer)
        self._logger.seq("[AiM] write: {}".format(buffer))
        rtn = self.read()
        self._logger.seq("[AiM] read: {}".format(rtn))
        self._end_string = temp
        return rtn

    def close(self):
        self._serial_port.close()

    def disable_rf_path(self):
        pass
        


