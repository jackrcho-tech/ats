import time
from device.ats_iqxel_mx import ats_iqxel_mx

default_resource_name = "TCPIP::192.168.100.253::24000::SOCKET"


# name = "TCPIP::192.168.100.253::24000::SOCKET"
# import pyvisa
# rm=pyvisa.ResourceManager()
# mx = rm.open_resource(name)
# mx.write_termination = "\n"
# mx.read_termination = "\n"
# mx.timeout = 10000
# mx.query("*IDN?")
# mx.query("FETC:SEGM1:OFDM:SFL:HLIM?")


class ats_iqxel_mx_v2(ats_iqxel_mx):
    def __init__(self, resource_name=default_resource_name):
        super().__init__(resource_name)

    def reset_route(self):
        self.query_2("ROUT1;PORT:RES:SUBT RF1A,VSG1")
        self.query_2("ROUT1;PORT:RES:SUBT RF2A,VSG1")

    def config_sg(self):
        self.reset_route()
        self.query_2("VSG1;MRST")
        # self.query_2("VSG1;POW:STAT 0")
        # self.query_2("VSG1;WAVE:EXEC OFF")
        self.query_2("ROUT1;PORT:RES:ADD RF1A,VSG1")
        self.query_2("VSG1; WAVE:LOAD '/user/WIFI_BE_BW320_SS1_MCS11_LDPC_GILTF3_Fs480M.iqvsg'")
        self.query_2("VSG1;SRAT 480000000")
        # self.query_2("VSG1;TRIG:SOUR VIDeo")
        # self.query_2("VSG1;TIM1:SOUR VIDeo")
        self.query_2("VSG1;MOD:STAT 1")
        self.query_2("VSG1;POW:STAT 1")
        self.query_2("VSG1;WAVE:EXEC ON")
        

    def config_sa(self):
        self.reset_route()
        self.query_2("CHAN1;WIFI")
        self.query_2("VSA1;MRST")
        self.query_2("ROUT1;PORT:RES:ADD RF1A,VSA1")
        self.query_2("VSA1;SRAT 480000000")
        self.query_2("VSA1;RLEV:AUTO:TIME 0.005")
        self.query_2("VSA1;CAPT:TIME 0.005")
        # self.query_2("VSA1;TRIG:SOUR VIDeo")
        # self.query_2("VSA1;TIM1:SOUR VIDeo")
        # self.query_2("CHAN1;WIFI;CONF:OFDM:CEST:SMO ON")
        # self.query_2("CHAN1;WIFI;CONF:OFDM:TRAC:AMPL ON")

    def config_sg_cw(self):
        # self.query_2("VSG1;MRST")
        # self.query_2("ROUT1;PORT:RES:ADD RF1A,VSG1")
        # self.query_2("VSG1;SRAT 480000000")
        # self.query_2("VSG1;POW:STAT 0")
        # self.query_2("VSG1;WAVE:EXEC OFF")
        self.query_2("VSG1;MOD:STAT 0")
        self.query_2("VSG1;POW:STAT 1")

    def config_sa_cw(self):
        self.query_2("CHAN1;GPRF")
        self.query_2("VSA1;MRST")
        self.query_2("VSA1;SRAT 491520000")
        self.query_2("VSA1;RLEV:AUTO:TIME 0.005")
        self.query_2("VSA1;CAPT:TIME 0.005")

    def config_sg_freq(self, freq):
        self.query_2("VSG1;FREQ:cent {}".format(freq * 1000000000))

    def config_sa_freq(self, freq):
        self.query_2("VSA1;FREQ:cent {}".format(freq * 1000000000))

    def config_sg_power(self, sg_power):
        self.query_2("VSG1;POW:lev {}".format(sg_power))

    def measure(self):
        self.query_2("VSA1;RLEVel:AUTO")
        self.measure_inside()

    def measure_cw(self):
        self.query_2("VSA1;RLEVel:AUTO")
        self.measure_inside_cw()

    def measure_twice(self):
        self.query_2("VSA1;RLEVel:AUTO")
        self.measure_inside()
        ref = self.tx_power() + 5
        self.query_2("VSA1;RLEV {}".format(ref))
        self.measure_inside()
        
    def measure_inside(self):
        self.query_2("VSA1;MVSGALL:INST:COUN 1;MVSAALL:INST:COUN 1;MVSGALL:INST:COUN 1;MVSAALL:INST:COUN 1;init")
        self.query_2("WIFI")
        self.query_2("calc:pow 0,1")
        self.query_2("calc:txq 0,1")
        self.query_2("calc:ccdf 0,1")
        self.query_2("calc:spec 0,1")

    def measure_inside_cw(self):
        self.query_2("VSA1;init")
        self.query_2("GPRF")
        self.query_2("calc:pow 0,0.001")
        self.query_2("calc:spec 0,0.001")
        self.query_2("calc:psh 0,0.001")
        self.query_2("FORM:READ:DATA ASC")
        
    def tx_power(self):
        rtn = self.query("FETC:POW:AVER?").split(",")
        try:
            the_power = round((float)(rtn[1]), 2)
        except:
            the_power = None
        return the_power

    def snr(self):
        try:
            return round(abs(self.evm_db), 2)
        except:
            return None

    def evmdb(self):
        try:
            return round(self.evm_db, 2)
        except:
            return None

    def evm(self):
        self.query_2("FORM:READ:DATA ASC")
        rtn = self.query("FETC:OFDM:EVM:ALL:AVER?").split(",")
        try:
            evm_db = (float)(rtn[1])
            self.evm_db = evm_db
            evm_percentage = pow(10, evm_db/20)*100
        except:
            evm_percentage = None
            self.evm_db = None
            return None

        return round(evm_percentage, 2)

    def sfl(self):
        self.query_2("FORM:READ:DATA ASC")
        rtn = self.query("FETC:SEGM1:OFDM:SFL:SIGN1:AVER:MARG:VAL?").split(",")
        
        # self._logger.print("sfl rtn={}".format(rtn))
        try:
            max_value = (float)(rtn[1])
            min_value = (float)(rtn[6])
        except:
            return "NA"
        if abs(max_value) > abs(min_value):
            return round(max_value, 2)
        else:
            return round(min_value, 2)
        
        


