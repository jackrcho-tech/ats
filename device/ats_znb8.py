from device.ats_instrument import ats_instrument
import time 

znb8_resource_name = "TCPIP0::192.168.1.100::INSTR"

class ats_znb8(ats_instrument):
    def __init__(self):
        super().__init__(znb8_resource_name)
        self.set_write_termination("\n")
        self.set_read_termination("\n")
        self._config = {}
        self._config["recall_file"] = "gelato_cal_20231025.znx"
        self._config["sweep_point"] = 5
        self._config["freq_start"] = 4
        self._config["freq_stop"] = 4
        # self._config["band"] = 1
        self._config["freq_step"] = 1
        self.initialize()
        
    def config(self, key, value):
            
        self._config[key] = value

    def initialize(self):
         
        self.query_2("SYST:PRES")
        self.query_2("MMEM:LOAD \'{}\'".format(self._config["recall_file"]))
        self.query_2("SENS1:SWE:POIN {}".format(self._config["sweep_point"]))
        self.query_2("SENS1:FREQ:STAR {}GHz".format(self._config["freq_start"]))
        self.query_2("SENS1:FREQ:STOP {}GHz".format(self._config["freq_stop"]))
        
        # self.query_2("INIT1:CONT:ALL ON")
        self.query_2("INIT1:CONT OFF")
        self.query_2("SENS2:SWE:POIN {}".format(self._config["sweep_point"]))
        
        self.query_2("SENS2:FREQ:STAR {}GHz".format(self._config["freq_start"]))
        self.query_2("SENS2:FREQ:STOP {}GHz".format(self._config["freq_stop"]))
        # self.query_2("INIT2:CONT:ALL ON")
        self.query_2("INIT2:CONT OFF")
        # time.sleep(1)

    def measure(self, sPara, channel, timeout = 10):  
        channel = str(channel)
        if channel == "1":
            form = "MLOG"
        if channel == "2":
            form = "PHAS"
        self.query_2("INIT{}".format(channel))

        time_start = time.time()
        while time.time() - time_start < timeout:
            status = int(self.query("STAT:OPER:COND?"))
            if status & 0x1 == 0:
                break
            time.sleep(0.1)
                
        self.query_2("CALC{}:PAR:MEAS \"Trc{}\", \"{}\"".format(channel, channel, sPara))
        self.query_2("CALC{}:FORM {}".format(channel, form))
        return self.query("CALC{}:DATA? FDAT".format(channel)).split(",")

    def rf_off_all(self, channel):
        self.query_2("OUTP{} OFF;*OPC?".format(channel))



