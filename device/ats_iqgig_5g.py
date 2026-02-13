import time
from device.ats_iqxel_mx_v2 import ats_iqxel_mx_v2

default_resource_name = "TCPIP::192.168.100.254::24000::SOCKET"


class ats_iqgig_5g(ats_iqxel_mx_v2):
    def __init__(self, resource_name=default_resource_name):
        super().__init__(resource_name)

    def reset_route(self):
        self.query_2("ROUT1;PORT:RES:SUBT RF1A,VSG1")
        self.query_2("ROUT1;PORT:RES:SUBT RF2A,VSG1")
        self.query_2("ROUT1;PORT:RES:SUBT RF3A,VSG1")
        self.query_2("ROUT1;PORT:RES:SUBT RF4A,VSG1")

    def config_sg(self):
        self.reset_route()
        self.query_2("VSG1;MRST")
        # self.query_2("VSG1;POW:STAT 0")
        # self.query_2("VSG1;WAVE:EXEC OFF")
        self.query_2("ROUT1;PORT:RES:ADD RF1A,VSG1")
        # self.query_2("VSG1; WAVE:LOAD '/user/WiFi_BE_BW320M_MCS11_Fs491M52.iqvsg'")
        self.query_2("VSG1; WAVE:LOAD '/user/5GB_11be_EHT320_MCS11_17sym.iqvsg'")
        self.query_2("VSG1;SRAT 491520000")
        # self.query_2("VSG1;TRIG:SOUR VIDeo")
        # self.query_2("VSG1;TIM1:SOUR VIDeo")
        self.query_2("VSG1;MOD:STAT 1")
        self.query_2("VSG1;POW:STAT 1")
        self.query_2("VSG1;WAVE:EXEC ON")
        
    def config_sg_es(self):
        self.config_sg()

    def config_sa(self):
        self.reset_route()
        self.query_2("VSA1;MRST")
        self.query_2("ROUT1;PORT:RES:ADD RF1A,VSA1")
        self.query_2("VSA1;SRAT 491520000")
        self.query_2("VSA1;RLEV:AUTO:TIME 0.005")
        self.query_2("VSA1;CAPT:TIME 0.005")
        self.query_2("VSA1;TRIG:SOUR VIDeo")
        self.query_2("VSA1;TIM1:SOUR VIDeo")
        self.query_2("CHAN1;WIFI;CONF:OFDM:CEST:SMO ON")
        self.query_2("CHAN1;WIFI;CONF:OFDM:TRAC:AMPL ON")

    def config_sa_es(self):
        self.query_2("VSA1;MRST")
        self.query_2("ROUT1;PORT:RES:ADD RF3A,VSA1")
        self.query_2("VSA1;SRAT 491520000")
        self.query_2("VSA1;RLEV:AUTO:TIME 0.005")
        self.query_2("VSA1;CAPT:TIME 0.005")
        self.query_2("VSA1;TRIG:SOUR VIDeo")
        self.query_2("VSA1;TIM1:SOUR VIDeo")
        self.query_2("CHAN1;WIFI;CONF:OFDM:CEST:SMO ON")
        self.query_2("CHAN1;WIFI;CONF:OFDM:TRAC:AMPL ON")

    







