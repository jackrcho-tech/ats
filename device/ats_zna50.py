from device.ats_instrument import ats_instrument


zna50_resource_name = "TCPIP0::169.254.2.50::INSTR"

class ats_zna50(ats_instrument):
    def __init__(self, resource_name=zna50_resource_name):
        super().__init__(resource_name)
        self._config = {}
        self._config["recall_file"] = "gelato.znxml"
        self._config["sweep_point"] = 1
        self._config["freq_start"] = 4
        self._config["freq_stop"] = 4
        self._config["band"] = 1
        self.initialize()
    
    def config(self, key, value):
        self._config[key] = value

    def initialize(self):
        self.write("SYST:PRES\n")
        self.write("MMEM:LOAD:STAT \'{}\'\n".format(self._config["recall_file"]))
        self.write("SENS1:SWE:TYPE LIN\n")
        self.write("SENS1:BAND {}\n".format(self._config["band"] * 1000))
        self.write("SENS1:FREQ:STAR {}GHz\n".format(self._config["freq_start"]))
        self.write("SENS1:FREQ:STOP {}GHz\n".format(self._config["freq_stop"]))
        self.write("SENS1:SWE:POIN {}\n".format(self._config["sweep_point"]))
        self.write("INIT1:CONT:ALL ON\n")
        self.write("SENS2:SWE:TYPE LIN\n")
        self.write("SENS2:BAND {}\n".format(self._config["band"] * 1000))
        self.write("SENS2:FREQ:STAR {}GHz\n".format(self._config["freq_start"]))
        self.write("SENS2:FREQ:STOP {}GHz\n".format(self._config["freq_stop"]))
        self.write("SENS2:SWE:POIN {}\n".format(self._config["sweep_point"]))
        self.write("INIT2:CONT:ALL ON\n")


    def measure(self, sPara, channel):  
        channel = str(channel)
        if channel == "1":
            form = "MLOG"
        if channel == "2":
            form = "PHAS"
        self.query("CALC{}:PAR:MEAS \"Trc{}\", \"{}\";*OPC?".format(channel, channel, sPara))
        self.query("CALC{}:FORM {};*OPC?".format(channel, form))
        return self.query("CALC{}:DATA? FDAT".format(channel))  

    def rf_off_all(self, channel):
        self.query("OUTP{} OFF;*OPC?".format(channel))

