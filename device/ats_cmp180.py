import time
from device.ats_instrument import ats_instrument

cmp180_resource_name = "TCPIP::192.168.1.199::hislip0::INSTR"

class ats_cmp180(ats_instrument):
    def __init__(self):
        super().__init__(cmp180_resource_name)
        self._interval = 10
        self.reset()
        self._sg_config = {}
        self._sa_config = {}
        self._sg_config["level"] = -30.0
        self._sg_config["freq"] = "4400000000"
        self._sa_config["exp_power"] = 0.0
        self._sa_config["freq"] = "4400000000"
        self._sg_config["port"] = "ON, OFF, OFF, OFF, OFF, OFF, OFF, OFF"
        self._sa_config["port"] = "1.5"
    
    def reset(self):
        self.write("*RST")
        time.sleep(0.5)
        self.write("*CLS")
        time.sleep(0.2)

    def sg_config(self, key, value):
        self._sg_config[key] = value

    def sa_config(self, key, value):
        self._sa_config[key] = value

    def config_pluto_tx(self):
        self.query('SYST:RES \'GPRF Meas\';*OPC?')
        self.query('SYST:RES \'WLAN Meas\';*OPC?')
        self.write('ROUTe:GPRF:GEN:SPATh \'RF1.1-RF1.8\'')
        self.write('CONF:GPRF:GEN:SPAT:USAG {}'.format(self._sg_config["port"]))
        self.query('ROUT:WLAN:MEAS:SPATh \'RF' + str(self._sa_config["port"]) + '\';*OPC?')
        self.write('SOUR:GPRF:GEN:BBM ARB')
        self.query('SOUR:GPRF:GEN:ARB:FILE \'@USERDATA\\waveform\\KV352_lib1_11be_EHT_MU_BW320_2xLTF_GI16_MCS11_LEN4096_LDPC.wv\';*OPC?')
        self.query('SOUR:GPRF:GEN:ARB:FILE?')
        self.query('SOUR:GPRF:GEN:RFS:LEV '+str(self._sg_config["level"])+';*OPC?')
        self.query('SOUR:GPRF:GEN:RFS:FREQ '+str(self._sg_config["freq"])+';*OPC?')
        self.write('SOUR:GPRF:GEN:RFS:EATT 0')
        self.query('SOURce:GPRF:GEN:STATe ON;*OPC?')
        self.query('CONF:WLAN:MEAS:ISIG:STAN EHT;RMOD SISO;BWID BW32mh;*OPC?')
        self.query('CONF:WLAN:MEAS:ISIG:BWID BW32mhz;*OPC?')
        self.write('CONF:WLAN:MEAS:MEV:RES ON,OFF,OFF,OFF,OFF,OFF,OFF,OFF')
        self.write('CONF:WLAN:MEAS:MEV:RES:MSC ON;PVT ON;TSM ON;SFL ON')
        self.write('CONF:WLAN:MEAS:RFS:FREQ {};EATT 0;ENP 9;UMAR 0.0'.format(self._sa_config["freq"]))
        self.write('CONF:WLAN:MEAS:MEV:COMP:CEST PRE')
        self.write('CONF:WLAN:MEAS:MEV:MOEX OFF')
        self.write('CONF:WLAN:MEAS:MEV:SCO:MOD 3;PVT 3;TSM 3')
        self.write('TRIG:WLAN:MEAS:MEV:SOURce \'GPRF Gen1: Restart Marker\'') 
        self.write('TRIG:WLAN:MEAS:MEV:SLOP REDGe')
        self.write('TRIG:WLAN:MEAS:MEV:THR -30')
        self.write('TRIG:WLAN:MEAS:MEV:TOUT 1S')
        self.query('CONF:WLAN:MEAS:RFS:LRST;*OPC?')
        self.query('*OPC?')

    def config_pluto_rx(self):
        pass

    def config_pluto_tx_64qam(self):
        pass

    def measure_pluto_tx(self):
        self.query('SOUR:GPRF:GEN:RFS:LEV '+str(self._sg_config["level"])+';*OPC?')
        self.query('SOUR:GPRF:GEN:RFS:FREQ '+str(self._sg_config["freq"])+';*OPC?')
        time.sleep(0.1)
        self.write('CONF:WLAN:MEAS:RFS:FREQ {};EATT 0;ENP 9;UMAR 0.0'.format(self._sa_config["freq"]))
        self.query('CONF:WLAN:MEAS:RFS:LRST;*OPC?')
        time.sleep(0.5)
        self.query('INIT:WLAN:MEAS:MEV;*OPC?')
        time.sleep(1)
        self.list_mod =self.query('FETCh:WLAN:MEAS:MEValuation:MODulation:AVERage?').split(',')

    def measure_pluto_rx(self):
        pass

    def tx_power(self):
        try:
            rtn = (float)(self.list_mod[12])
        except:
            rtn = 0
        return rtn

    def evm(self):
        try:
            rtn = (float)(self.list_mod[16])
        except:
            rtn = 0
        return rtn

    def close(self):
        self.close()









