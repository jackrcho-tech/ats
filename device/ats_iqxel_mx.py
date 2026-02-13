import time
from device.ats_instrument import ats_instrument

default_resource_name = "TCPIP::192.168.100.253::24000::SOCKET"

class ats_iqxel_mx(ats_instrument):
    def __init__(self, resource_name=default_resource_name):
        super().__init__(resource_name)
        self.set_write_termination("\n")
        self.set_read_termination("\n")
        self.query_2("*RST")
        self._sg_config = {}
        self._sa_config = {}
        # self._sg_config["level"] = -30.0
        # self._sg_config["freq"] = "3600E+6"
        # self._sa_config["exp_power"] = 0.0
        # self._sa_config["freq"] = "3600E+6"
        # self._sg_config["port"] = "ON, OFF, OFF, OFF, OFF, OFF, OFF, OFF"
        # self._sa_config["port"] = "2"
    
    def route(self, direction, pol):
        self.query_2("ROUT1;PORT:RES:SUBT RF1A,VSG1")
        self.query_2("ROUT1;PORT:RES:SUBT RF2A,VSG1")
        self.query_2("ROUT1;PORT:RES:SUBT RF3A,VSG1")
        self.query_2("ROUT1;PORT:RES:SUBT RF4A,VSG1")
        
        port_map = {"tx": {"v": {"sg": "RF4A", "sa": "RF3A"},
                           "h": {"sg": "RF2A", "sa": "RF1A"}},
                    "rx": {"v": {"sg": "RF3A", "sa": "RF4A"},
                           "h": {"sg": "RF1A", "sa": "RF2A"}}}

        self.query_2("ROUT1;PORT:RES:ADD {},VSG1".format(port_map[direction][pol]["sg"]))
        self.query_2("ROUT1;PORT:RES:ADD {},VSA1".format(port_map[direction][pol]["sa"]))

    
    def _sg_waveform_enable(self):
        self.query_2("VSG1;MOD:STAT 1")

    def _sg_waveform_file(self):
        return
        self.query_2("VSG1; WAVE:LOAD '/user/KV352_BE320_MCS11_4096.iqvsg'")

    def _sg_enable(self):
        self.query_2("VSG1;POW:STAT 1")

    def _sg_play(self):
        self.query_2("VSG1;WAVE:EXEC ON")

    def sg_power_level(self, val=-30):
        self.query_2("VSG1;POW:lev {}".format(val))

    def _sg_freq(self):
        self.query_2("VSG1;FREQ:cent {}".format(self._sg_config["freq"]))

    def _sa_freq(self):
        self.query_2("VSA1;FREQ:cent {}".format(self._sa_config["freq"]))

    def _sa_agc(self):
        self.query_2("VSA1;RLEVel:AUTO")

    def _sa_single_analysis(self):
        self.query_2("VSA1;MVSGALL:INST:COUN 1;MVSAALL:INST:COUN 1;MVSGALL:INST:COUN 1;MVSAALL:INST:COUN 1;init")
        self.query_2("WIFI")
        self.query_2("calc:pow 0,1")
        self.query_2("calc:txq 0,1")
        self.query_2("calc:ccdf 0,1")
        self.query_2("calc:spec 0,1")

    def sg_config(self, key, value):
        self._sg_config[key] = value
        self._logger.seq("sg_config: {}={}".format(key, value))

    def sa_config(self, key, value):
        self._sa_config[key] = value
        self._logger.seq("sa_config: {}={}".format(key, value))

    def config_pluto_tx(self):
        
        self._sg_waveform_file()
        self._sg_waveform_enable()
        self.sg_power_level()
        self._sg_freq()
        self._sg_enable()
        self._sg_play()
        self._sa_freq()

    def config_pluto_rx(self):
        self._sg_waveform_file()
        self._sg_waveform_enable()
        self.sg_power_level()
        self._sg_freq()
        self._sg_enable()
        self._sg_play()
        self._sa_freq()

    def measure_pluto_tx(self):
        self._sa_agc()
        self._sa_single_analysis()

    def measure_pluto_rx(self):
        self._sa_agc()
        self._sa_single_analysis()

    def tx_power(self):
        rtn = self.query("FETC:POW:AVER?").split(",")
        return (float)(rtn[1])

    def evm(self):
        self.query_2("FORM:READ:DATA ASC")
        rtn = self.query("FETC:OFDM:EVM:ALL:AVER?").split(",")
        evm_db = (float)(rtn[1])

        evm_percentage = pow(10, evm_db/20)*100

        return evm_percentage

    def sg_disable(self):
        self.query_2("VSG1;POW:STAT 0")
        self.query_2("VSG1;WAVE:EXEC OFF")

    def close(self):
        self.sg_disable()









