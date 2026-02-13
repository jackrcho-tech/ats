import time
import pyvisa


class ats_visa(object):
    def __init__(self, resource_name):
        self._resource_name = resource_name
        self._rm = pyvisa.ResourceManager()
        self.open()
    
    def open(self):
        self._the_instrument = self._rm.open_resource(self._resource_name, timeout=400000)

    def close(self):
        self._the_instrument.close()

    def write(self, command):
        self._the_instrument.write(command)

    def read(self):
        return self._the_instrument.read()
    
    def query(self, command):
        return self._the_instrument.query(command)

    def query_bytes(self, command):
        rtn_bytes = bytes(self._the_instrument.query_binary_values(command, datatype='s'))
        return rtn_bytes
    
    def set_write_termination(self, term):
        self._the_instrument.write_termination = term
        
    def set_read_termination(self, term):
        self._the_instrument.read_termination = term

    def set_timeout(self, the_timeout):
        self._rm.timeout = the_timeout

    def read(self):
        return self._the_instrument.read()