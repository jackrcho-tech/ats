import time
from device.ats_device import ats_device
from interface.ats_visa import ats_visa
from logic.ats_sync import ats_sync
from tool.logger import logger


class ats_instrument(ats_device):
    def __init__(self, resource_name):
        self._config = {}
        self._visa = ats_visa(resource_name)
        self._sync = ats_sync()
        self._logger = logger
        
    def close(self):
        return self._visa.close()

    def write(self, command):
        self._visa.write(command)
        self._logger.seq("write: {}".format(command))

    def read(self):
        rtn = self._visa.read()
        self._logger.seq("[instrument] read: {}".format(rtn))
        return rtn 

    def query(self, command):
        self._logger.seq("write: {}".format(command), "Inst")
        rtn = self._visa.query(command)
        self._logger.seq("return: {}".format(rtn), "Inst")
        return rtn

    def query_2(self, command):
        rtn = False
        limit = 5
        count = 0
        while count < limit:
            count = count + 1
            try:
                self._visa.write(command)
                self._logger.seq("write: {}".format(command), "Inst")
                rtn = self._visa.query("*OPC?")
                self._logger.seq("OPC: {}".format(rtn), "Inst")
            except Exception as e:
                self._logger.seq("query_2 exception occurred: {}".format(e))
            else:
                break
        return rtn

    def query_3(self, command):
        self._visa.write(command)
        self._logger.seq("write: {}".format(command), "Inst")
        rtn = self._visa.read()
        self._logger.seq("writing return: {}".format(rtn), "Inst")
        return rtn

    def query_bytes(self, command):
        self._logger.seq("write: {}".format(command))
        rtn = self._visa.query_bytes(command)
        self._logger.seq("return: {}".format(rtn))
        return rtn

    def idn(self):
        return self._visa.query("*IDN?")

    def inst_ready(self, timeout=20):
        time_start = time.time()
        while time.time() - time_start < timeout:
            try:
                opc = self._visa.query("*OPC?")
                print("opc={}".format(opc))
                if "1" in opc:
                    print("inst_ready return True")
                    return True
            except:
                time.sleep(1)
                continue
        return False

    def set_write_termination(self, term):
        self._visa.set_write_termination(term)
        
    def set_read_termination(self, term):
        self._visa.set_read_termination(term)

    @property
    def config(self):
        return self._config

    @config.setter
    def config(self, value):
        self._config = value
        self.config_device(self.config)

    def config_device(self, config):
        pass

    def set_timeout(self, the_timeout):
        self._visa.set_timeout(the_timeout)

