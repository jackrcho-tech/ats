import time
from device.ats_instrument import ats_instrument

cmw100_resource_name = "TCPIP::127.0.0.1::INST0::INSTR"

class ats_cmw100(ats_instrument):
    def __init__(self):
        super().__init__(cmw100_resource_name)
        self._interval = 10
        self.write("*RST")
        self._sg_config = {}
        self._sa_config = {}
        self._sg_config["level"] = -30.0
        self._sg_config["freq"] = "3600E+6"
        self._sa_config["exp_power"] = 0.0
        self._sa_config["freq"] = "3600E+6"
        self._sg_config["port"] = "ON, OFF, OFF, OFF, OFF, OFF, OFF, OFF"
        self._sa_config["port"] = "2"
    
    def sg_config(self, key, value):
        self._sg_config[key] = value
        # self._logger.seq("sg_config: {}={}".format(key, value))

    def sa_config(self, key, value):
        self._sa_config[key] = value
        # self._logger.seq("sa_config: {}={}".format(key, value))


    def config_pluto_tx(self):
        return config_pluto_tx_64qam()

        # belows are old
        
        # self._logger.seq("config_pluto_tx: sg config={}".format(self._sg_config))
        # self._logger.seq("config_pluto_tx: sa config={}".format(self._sa_config))
        self.write("ROUTe:NRSub:MEAS:SCENario:SALone R1{}, RX11".format(self._sa_config["port"]))
        self.query("SOURce:GPRF:GEN:STATe OFF;*OPC?")
        self.write("SOURce:GPRF:GEN:LIST OFF")
        self.write("CONFigure:NRSub:MEAS:MEValuation:REPetition SINGleshot")
        self.write("CONFigure:NRSub:MEAS:MEValuation:MMODe NORMal")
        self.write("CONFigure:NRSub:MEAS:RFSettings:UMARgin 0")
        self.write("CONFigure:NRSub:MEAS:MEValuation:RESult:TXM ON")
        self.write("CONFigure:NRSub:MEAS:MEValuation:RESult:SEM ON")
        self.write("CONFigure:NRSub:MEAS:MEValuation:RESult:ACLR ON")
        self.write("CONFigure:NRSub:MEAS:MEValuation:RESult:IEM ON")
        self.write("CONFigure:NRSub:MEAS:MEValuation:RESult:EVM ON")
        self.write("CONFigure:NRSub:MEAS:MEValuation:RESult:EVMC ON")
        self.write("CONFigure:NRSub:MEAS:MEValuation:RESult:IQ ON")
        self.write("CONFigure:NRSub:MEAS:MEValuation:RESult:ESFLatness ON")
        self.write("CONFigure:NRSub:MEAS:MEValuation:SCOunt:MODulation 1")
        self.write("CONFigure:NRSub:MEAS:MEValuation:SCOunt:SPECtrum:ACLR 1")
        self.write("CONFigure:NRSub:MEAS:MEValuation:SCOunt:SPECtrum:SEMask 1")
        self.write("CONFigure:NRSub:MEAS:MEValuation:SCOunt:POWer 1")
        self.write("CONFigure:NRSub:MEAS:MEValuation:MSLot ALL")
        self.write("TRIGger:NRSub:MEAS:MEValuation:TOUT 5")
        self.write("TRIGger:NRSub:MEAS:MEValuation:SOURce 'Free Run (Fast Sync)'")
        self.write("TRIGger:NRSub:MEAS:MEValuation:DELay 0")
        self.write("TRIGger:NRSub:MEAS:MEValuation:MGAP 500E-6")
        self.write("TRIGger:NRSub:MEAS:MEValuation:SLOPe REDGe")
        self.write("TRIGger:NRSub:MEAS:MEV:THReshold -20")
        self.write("CONFigure:NRSub:MEAS:MEValuation:DMODe FDD")
        self.write("CONFigure:NRSub:MEAS:MEValuation:BWConfig S60K, B100")
        self.write("ROUTe:GPRF:GEN:SCENario:SALone R118, TX11")
        self.write("CONFigure:GPRF:GEN:CMWS:USAGe:TX:ALL R118, {}".format(self._sg_config["port"]))
        self.write("CONFigure:NRSub:MEAS:MEValuation:REPetition 'CONTinuous'")
        self.write("SOURce:GPRF:GEN:ARB:FILE 'C:\\ProgramData\\Rohde-Schwarz\\CMW\\Data\\waveform\\SMW_5GNR_FR1_CP_SCS60K_BW100M_135RB_QPSK_fully.wv'")
        self.write("SOURce:GPRF:GEN:RFSettings:FREQuency {}".format(self._sg_config["freq"]))
        self.write("SOURce:GPRF:GEN:RFSettings:LEVel {}".format(self._sg_config["level"]))
        self.write("SOURce:GPRF:GEN:BBMode ARB")
        self.write("CONFigure:NRSub:MEAS:RFSettings:FREQuency {}".format(self._sa_config["freq"]))
        self.write("CONFigure:NRSub:MEAS:MEValuation:PCOMp OFF, {}".format(self._sa_config["freq"]))
        self.write("CONFigure:NRSub:MEAS:MEValuation:CPR NORM")
        self.write("CONFigure:NRSub:MEAS:MEValuation:PLCid 0")
        self.write("CONFigure:NRSub:MEAS:MEValuation:PUSChconfig AUTO,A,ON,1,0,14,0,T1,SING,1,3")
        self.write("CONFigure:NRSub:MEAS:BWPart:PUSCh:DMTA BWP0, 1, 1, 1")
        self.write("CONFigure:NRSub:MEAS:RFSettings:ENPower {}".format(self._sa_config["exp_power"]))
        self.query("SOURce:GPRF:GEN:STATe ON;*OPC?")
        self.query("SOURce:GPRF:GEN:STATe?")

    def config_pluto_rx(self):
        # self.write("*RST")
        self.query("SOURce:GPRF:GEN:STATe OFF;*OPC?")
        self.write("SOURce:GPRF:GEN:LIST OFF")
        self.write("ROUTe:GPRF:GEN:SCENario:SALone R118, TX11")
        self.write("CONFigure:GPRF:GEN:CMWS:USAGe:TX:ALL R118, {}".format(self._sg_config["port"]))
        self.write("SOURce:GPRF:GEN:RFSettings:FREQuency {}".format(self._sg_config["freq"]))
        self.write("SOURce:GPRF:GEN:RFSettings:LEVel {}".format(self._sg_config["level"]))
        self.write("SOURce:GPRF:GEN:BBMode CW")
        self.query("SOURce:GPRF:GEN:STATe ON;*OPC?")
        self.query("SOURce:GPRF:GEN:STATe?")
        time.sleep(0.5)
        self.write("CONFigure:GPRF:MEAS:SPECtrum:FREQuency:SPAN 100000000")
        self.write("CONFigure:GPRF:MEAS:RFSettings:FREQuency {}".format(self._sa_config["freq"]))
        self.write("ROUTe:GPRF:MEAS:SCENario:SALone R1{}, RX11".format(self._sa_config["port"]))

    # def config_pluto_tx_256qam(self):
    #     self.write("CONF:CMWS:FDC:DEAC:TX R11")
    #     self.write("CONF:BASE:FDC:CTAB:CRE 'downlink', 500.0e6, 0.5, 1000e6, 1.0, 1800.e6, 1.5, 2300.e6, 1.8, 5000.e6, 2.5,  6000.e6, 2.8")
    #     self.write("CONF:CMWS:FDC:ACT:TX R11, 'downlink'")
    #     self.write("CONF:CMWS:FDC:DEAC:RX R12")
    #     self.write("CONF:BASE:FDC:CTAB:CRE 'uplink', 500.0e6, 19.5, 1000e6, 19.0, 1800.e6, 18.5, 2300.e6, 18.2, 5000.e6, 17.5,  6000.e6, 17.2")
    #     self.write("CONF:CMWS:FDC:ACT:RX R12, 'uplink'")
    #     self.write("SOUR:GPRF:GEN:ARB:FILE 'C:\\NR_CP_SCS60kHz_BW100MHz_256QAM.wv'")
    #     self.query("SOUR:GPRF:GEN:ARB:FILE? 'C:\\NR_CP_SCS60kHz_BW100MHz_256QAM.wv'")
    #     self.write("ROUT:GPRF:GEN:SCEN:SAL R118,TX1")
    #     self.write("CONF:GPRF:GEN:CMWS:USAG:TX:ALL, {}".format(self._sg_config["port"]))
    #     self.write("SOUR:GPRF:GEN:BBM ARB")
    #     self.write("SOUR:GPRF:GEN:LIST OFF")
    #     self.write("SOUR:GPRF:GEN:RFS:LEV {}".format(self._sg_config["level"]))
    #     self.write("SOUR:GPRF:GEN:RFS:FREQ {}".format(self._sg_config["freq"]))
    #     self.query("SOUR:GPRF:GEN:STAT ON;*OPC?")
    #     self.write("ROUT:NRS:MEAS:SCEN:SAL R15,RX1")
    #     self.write("CONF:NRS:MEAS:MEV:RES:ALL ON,OFF,OFF,ON,ON,ON,ON,ON,ON,ON,OFF,OFF")
    #     self.write("CONF:NRS:MEAS:RFS:FREQ {}".format(self._sa_config["freq"]))
    #     self.write("CONF:NRS:MEAS:RFS:ENP, {}".format(self._sa_config["exp_power"]))
    #     self.write("CONF:NRS:MEAS:RFS:UMAR  0.0")
    #     self.write("CONFigure:NRSub:MEAS:MEValuation:BWConfig S60K, B100")
    #     self.write("CONFigure:NRSub:MEAS:MEValuation:DFTPrecoding OFF")
    #     self.write("CONFigure:NRSub:MEAS:MEValuation:MSCHeme AUTO")
    #     self.write("CONFigure:NRSub:MEAS:MEValuation:PLCid 0")
    #     self.write("CONFigure:NRSub:MEAS:MEValuation:CTYPe PUSCh")
    #     self.write("CONFigure:NRSub:MEAS:MEValuation:PUSChconfig Q256, A, ON, 135, 0, 14, 0, T1, SING, 1, 3")
    #     self.write("TRIGger:NRSub:MEASurement:MEValuation:SOUR 'IF'")
    #     self.write("CONF:NRS:MEAS:MEV:SCO:MOD 1")
    #     self.write("CONF:NRS:MEAS:MEV:SCO:POW 1")
    #     self.write("CONF:NRS:MEAS:MEV:SCO:SPEC:ACLR 1")
    #     self.write("CONF:NRS:MEAS:MEV:SCO:SPEC:SEM 1")
    #     self.write("TRIG:NRS:MEAS:MEV:SOUR 'GPRF Gen1: Restart Marker'")
    #     # self.write("INIT:NRS:MEAS:MEV;*OPC?")
    #     # self.write("FETC:NRS:MEAS:MEV:MOD:AVER?")
    #     # self.write("FETC:NRS:MEAS:MEV:ACLR:AVER?")
    #     # self.write("FETC:NRS:MEAS:MEV:SEM:AVER?")
    #     # self.write("FETC:NRS:MEAS:MEV:PMON:AVER?")
    #     # self.write("FETC:NRS:MEAS:MEV:SEM:MARG:AVER:NEG?")
    #     # self.write("FETC:NRS:MEAS:MEV:SEM:MARG:AVER:POS?")
    #     # self.write("FETC:NRS:MEAS:MEV:SEM:MARG:ALL?")


    def config_pluto_tx_64qam(self):
        # self.write("CONF:CMWS:FDC:DEAC:TX R11")
        # self.write("CONF:BASE:FDC:CTAB:CRE 'downlink', 500.0e6, 0.5, 1000e6, 1.0, 1800.e6, 1.5, 2300.e6, 1.8, 5000.e6, 2.5,  6000.e6, 2.8")
        # self.write("CONF:CMWS:FDC:ACT:TX R11, 'downlink'")
        # self.write("CONF:CMWS:FDC:DEAC:RX R12")
        # self.write("CONF:BASE:FDC:CTAB:CRE 'uplink', 500.0e6, 19.5, 1000e6, 19.0, 1800.e6, 18.5, 2300.e6, 18.2, 5000.e6, 17.5,  6000.e6, 17.2")
        # self.write("CONF:CMWS:FDC:ACT:RX R12, 'uplink'")
        self.query("SOURce:GPRF:GEN:STATe OFF;*OPC?")
        self.write("SOUR:GPRF:GEN:ARB:FILE 'C:\\NR_CP_SCS60kHz_BW100MHz_64QAM.wv'")
        self.query("SOUR:GPRF:GEN:ARB:FILE? 'C:\\NR_CP_SCS60kHz_BW100MHz_64QAM.wv'")
        self.write("ROUT:GPRF:GEN:SCEN:SAL R118,TX1")
        self.write("CONF:GPRF:GEN:CMWS:USAG:TX:ALL R118, {}".format(self._sg_config["port"]))
        self.write("SOUR:GPRF:GEN:BBM ARB")
        self.write("SOUR:GPRF:GEN:LIST OFF")
        self.write("SOUR:GPRF:GEN:RFS:LEV {}".format(self._sg_config["level"]))
        self.write("SOUR:GPRF:GEN:RFS:FREQ {}".format(self._sg_config["freq"]))
        
        self.write("ROUT:NRS:MEAS:SCEN:SAL R1{} ,RX1".format(self._sa_config["port"]))
        # self.write("CONF:NRS:MEAS:MEV:RES:ALL ON,OFF,OFF,ON,ON,ON,ON,ON,ON,ON,OFF,OFF")
        self.write("CONF:NRS:MEAS:RFS:FREQ {}".format(self._sa_config["freq"]))
        self.write("CONF:NRS:MEAS:RFS:ENP, {}".format(self._sa_config["exp_power"]))
        self.write("CONF:NRS:MEAS:RFS:UMAR  0.0")
        self.write("CONFigure:NRSub:MEAS:MEValuation:BWConfig S60K, B100")
        self.write("CONFigure:NRSub:MEAS:MEValuation:DFTPrecoding OFF")
        self.write("CONFigure:NRSub:MEAS:MEValuation:MSCHeme AUTO")
        self.write("CONFigure:NRSub:MEAS:MEValuation:PLCid 0")
        self.write("CONFigure:NRSub:MEAS:MEValuation:CTYPe PUSCh")
        self.write("CONFigure:NRSub:MEAS:MEValuation:PUSChconfig Q64, A, ON, 135, 0, 14, 0, T1, SING, 1, 3")
        self.write("TRIGger:NRSub:MEASurement:MEValuation:SOUR 'IF'")
        self.write("CONF:NRS:MEAS:MEV:SCO:MOD 1")
        self.write("CONF:NRS:MEAS:MEV:SCO:POW 1")
        self.write("CONF:NRS:MEAS:MEV:SCO:SPEC:ACLR 1")
        self.write("CONF:NRS:MEAS:MEV:SCO:SPEC:SEM 1")
        self.write("TRIG:NRS:MEAS:MEV:SOUR 'GPRF Gen1: Restart Marker'")

        self.query("SOUR:GPRF:GEN:STAT ON;*OPC?")

    def measure_pluto_tx(self):
        self.query("INITiate:NRSub:MEAS:MEValuation;*OPC?")
        result_mod = self.query("FETCh:NRSub:MEAS:MEValuation:MODulation:AVERage?")
        result_mod = result_mod.strip()
        self.list_mod = result_mod.split(",")

    def measure_pluto_rx(self):
        self.query("INITiate:GPRF:MEAS:POWer;*OPC?")
        result_power = self.query("FETCh:GPRF:MEAS:POWer:AVERage?")
        # self._logger.seq("measure_pluto_rx return {}".format(result_power))
        result_power = result_power.strip()
        self.list_power = result_power.split(",")
        # self._logger.seq("measure_pluto_rx return {}".format(self.list_power))
        return (float)(self.list_power[1])

    def tx_power(self):
        try:
            rtn = (float)(self.list_mod[17])
        except:
            rtn = 0
        return rtn

    def evm(self):
        try:
            rtn = (float)(self.list_mod[2])
        except:
            rtn = 0
        return rtn

    def close(self):
        self.close()









