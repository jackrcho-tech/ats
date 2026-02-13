cmw100_resource_name = "TCPIP::127.0.0.1::INST0::INSTR"

import pyvisa
rm=pyvisa.ResourceManager()
the_cmw100 = rm.open_resource(cmw100_resource_name)
the_cmw100.timeout = 10000
the_cmw100.query("*IDN?")
the_cmw100.write("*RST")

the_cmw100.write("ROUTe:NRSub:MEAS:SCENario:SALone R13, RX11")
# the_cmw100.write("ROUTe:NRSub:MEAS:SCENario:SALone R13, RX11")

the_cmw100.query("SOURce:GPRF:GEN:STATe OFF;*OPC?")
the_cmw100.write("SOURce:GPRF:GEN:LIST OFF")
the_cmw100.write("CONFigure:NRSub:MEAS:MEValuation:REPetition SINGleshot")
the_cmw100.write("CONFigure:NRSub:MEAS:MEValuation:MMODe NORMal")
the_cmw100.write("CONFigure:NRSub:MEAS:RFSettings:UMARgin 0")
the_cmw100.write("CONFigure:NRSub:MEAS:MEValuation:RESult:TXM ON")
the_cmw100.write("CONFigure:NRSub:MEAS:MEValuation:RESult:SEM ON")
the_cmw100.write("CONFigure:NRSub:MEAS:MEValuation:RESult:ACLR ON")
the_cmw100.write("CONFigure:NRSub:MEAS:MEValuation:RESult:IEM ON")
the_cmw100.write("CONFigure:NRSub:MEAS:MEValuation:RESult:EVM ON")
the_cmw100.write("CONFigure:NRSub:MEAS:MEValuation:RESult:EVMC ON")
the_cmw100.write("CONFigure:NRSub:MEAS:MEValuation:RESult:IQ ON")
the_cmw100.write("CONFigure:NRSub:MEAS:MEValuation:RESult:ESFLatness ON")
the_cmw100.write("CONFigure:NRSub:MEAS:MEValuation:SCOunt:MODulation 1")
the_cmw100.write("CONFigure:NRSub:MEAS:MEValuation:SCOunt:SPECtrum:ACLR 1")
the_cmw100.write("CONFigure:NRSub:MEAS:MEValuation:SCOunt:SPECtrum:SEMask 1")
the_cmw100.write("CONFigure:NRSub:MEAS:MEValuation:SCOunt:POWer 1")
the_cmw100.write("CONFigure:NRSub:MEAS:MEValuation:MSLot ALL")
the_cmw100.write("TRIGger:NRSub:MEAS:MEValuation:TOUT 5")
the_cmw100.write("TRIGger:NRSub:MEAS:MEValuation:SOURce 'Free Run (Fast Sync)'")
the_cmw100.write("TRIGger:NRSub:MEAS:MEValuation:DELay 0")
the_cmw100.write("TRIGger:NRSub:MEAS:MEValuation:MGAP 500E-6")
the_cmw100.write("TRIGger:NRSub:MEAS:MEValuation:SLOPe REDGe")
the_cmw100.write("TRIGger:NRSub:MEAS:MEV:THReshold -20")
the_cmw100.write("CONFigure:NRSub:MEAS:MEValuation:DMODe FDD")
the_cmw100.write("CONFigure:NRSub:MEAS:MEValuation:BWConfig S60K, B100")

the_cmw100.write("ROUTe:GPRF:GEN:SCENario:SALone R118, TX11")
                  



# the_cmw100.write("CONFigure:GPRF:GEN:CMWS:USAGe:TX:ALL R118, ON, OFF, OFF, OFF, OFF, OFF, OFF, OFF")
the_cmw100.write("CONFigure:GPRF:GEN:CMWS:USAGe:TX:ALL R118, OFF, ON, OFF, OFF, OFF, OFF, OFF, OFF")

the_cmw100.write("CONFigure:NRSub:MEAS:MEValuation:REPetition 'CONTinuous'")

the_cmw100.write("SOURce:GPRF:GEN:ARB:FILE 'C:\\ProgramData\\Rohde-Schwarz\\CMW\\Data\\waveform\\SMW_5GNR_FR1_CP_SCS60K_BW100M_135RB_QPSK_fully.wv'")
the_cmw100.write("SOURce:GPRF:GEN:RFSettings:FREQuency 3600E+6")

the_cmw100.write("SOURce:GPRF:GEN:RFSettings:LEVel -30.00")
the_cmw100.write("SOURce:GPRF:GEN:BBMode ARB")
the_cmw100.write("CONFigure:NRSub:MEAS:RFSettings:FREQuency 3600E+6")
the_cmw100.write("CONFigure:NRSub:MEAS:MEValuation:PCOMp OFF, 3600E+6")
the_cmw100.write("CONFigure:NRSub:MEAS:MEValuation:CPR NORM")
the_cmw100.write("CONFigure:NRSub:MEAS:MEValuation:PLCid 0")
the_cmw100.write("CONFigure:NRSub:MEAS:MEValuation:PUSChconfig AUTO,A,ON,1,0,14,0,T1,SING,1,3")
the_cmw100.write("CONFigure:NRSub:MEAS:BWPart:PUSCh:DMTA BWP0, 1, 1, 1")
the_cmw100.write("CONFigure:NRSub:MEAS:RFSettings:ENPower 0")
the_cmw100.query("SOURce:GPRF:GEN:STATe ON;*OPC?")
the_cmw100.query("SOURce:GPRF:GEN:STATe?")
import time
time.sleep(0.5)
the_cmw100.query("INITiate:NRSub:MEAS:MEValuation;*OPC?")


result_mod = the_cmw100.query("FETCh:NRSub:MEAS:MEValuation:MODulation:AVERage?")
print(result_mod)
result_mod = result_mod.strip()
list_mod = result_mod.split(",")
print("power={}".format((float)(list_mod[17])))
print("evm={}".format((float)(list_mod[2])))

the_cmw100.close()