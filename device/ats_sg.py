from device.ats_instrument import ats_instrument


class ats_sg(ats_instrument):
    def __init__(self, resource_name):
        super().__init__(resource_name)
        self._cw_freq = None
        self._sgen_path = None

    def prepare(self, config):
        if len(config["sgen_path"]) and self._sgen_path != config["sgen_path"]:
            self.query("MEM:STAT:REC '{}';*OPC?".format(config["sgen_path"]))
            self._sgen_path = config["sgen_path"]
            self._cw_freq = None
        self.query("SIGNal1:NR5G:WAVeform:GENerate;*OPC?")
        self.write("SIGNal1 ON")
        self.query("RF1:OUTPut ON;*OPC?")

    def prepare_evm(self, config):
        if len(config["sgen_path"]) and self._sgen_path != config["sgen_path"]:
            self.query("MEM:STAT:REC '{}';*OPC?".format(config["sgen_path"]))
            self._sgen_path = config["sgen_path"]
            # self.query("SIGNal1:NR5G:WAVeform:GENerate;*OPC?")
            self._cw_freq = None
        self.prepare_power(config)

    def prepare_power(self, config=None):
        self.write("SIGNal1 ON")
        self.query("RF1:OUTPut ON;*OPC?")

    def generate(self, config):
        if "freq" in config.keys():
            print("self._cw_freq={}, config[freq]={}".format(self._cw_freq, config["freq"]))
            if self._cw_freq != config["freq"]:
                self._cw_freq = config["freq"]
                self.query("RF1:FREQuency:CW {}GHZ;*OPC?".format(config["freq"]))
                self.write("SIGNal1 OFF")
                self.query("SIGNal1:NR5G:WAVeform:GENerate;*OPC?")
                self.write("SIGNal1 ON")
        if "amp" in config.keys():
            self.query("RF1:POWer:AMPLitude {}dBm;*OPC?".format(config["amp"]))

    def end(self):
        self.write("SIGNal1 OFF")
        self.query("RF1:OUTPut OFF;*OPC?")





