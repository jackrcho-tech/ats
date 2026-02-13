from device.ats_gelato import ats_gelato


class ats_iris(ats_gelato):
    
    def __init__(self, port_name, baudrate = 230400, read_timeout = 120):
        super().__init__(port_name, baudrate, read_timeout)
        self._aim_freq = 28
        self._lo = "6"