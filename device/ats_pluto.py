from interface.ats_serial import ats_serial


class ats_pluto(object):
    def __init__(self, config):
        port_name = config["port_name"]
        baudrate = config["baudrate"]
        read_timeout = config["read_timeout"]
        self._serial_port = ats_serial(port_name, baudrate, read_timeout)
        self._terminated_character = "\r\n"
        self._end_string = "" + self._terminated_character

    def write(self, command):
        self._serial_port.write(command + self._terminated_character)

    def read(self):
        return self._serial_port.read(self._end_string)
