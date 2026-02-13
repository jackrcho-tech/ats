from device.ats_gelato_hoya import ats_gelato_hoya


class ats_iris_hoya(ats_gelato_hoya):
    
    def __init__(self, port_name, baudrate = 115200, read_timeout = 120):
        super().__init__(port_name, baudrate, read_timeout)
        self._aim_freq = 28