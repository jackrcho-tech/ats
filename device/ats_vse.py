from device.ats_sa import ats_sa
import time

vse_resource_name = "TCPIP::127.0.0.1::hislip9::INSTR"

class ats_cmw100(ats_sa):
    def __init__(self):
        super().__init__(vse_resource_name)

    def analyze(self):
        self.write("DEV:DEL:ALL") # close instrument
        time.sleep(3)
        self.write("*RST")
        opc = self.query("*OPC?")
        print("opc={}".format(opc))
        self.write("SYST:DISP:UPD ON") # display update during remote control
        time.sleep(self._interval)
        self.write("INST NR5G")
        #Duplex UL|DL
        #VSE: CONF:LDIR DL
        #VSE: CONF:UL:BW BW100
        self.write("MMEM:LOAD:TMOD:CC1 'NR-FR2-TM3_1a__TDD_100MHz_120kHz'") # test model
        #VSE: INST:DEL IQ
        #LOW|MIDD|HIGH
        #VSE: CONF:NR5G:UL:DFRange HIGH
        #CELL ID
        self.write("CONF:UL:CC1:PLC:CID 1")
        self.write("CONF:UL:CC1:RFUC:STAT OFF") # RF up conversion and corresponding phase compensation
        self.write("INST:BLOC:CHAN:FILE:IQW 'C:\\temp\\IQSave.iqw',98.304MHz, 122.88MHz,IQIQ;*OPC?")
        time.sleep(10)
        self.write("INIT:CONT OFF") # recommended off during remote control
        time.sleep(15)
        self.write("INIT:IMM;*WAI") # starts a new measurement. Wait to continue
        time.sleep(15)
        err = self.querry("SYST:ERR?")
        print("err={}".format(err))
        #VSE: FETC:SUMM:EVM:DSTS?
        ferr = self.query("FETC:SUMM:FERR?")
        print("ferr={}".format(ferr))
        power = self.query("FETC:SUMM:POW?")
        print("power={}".format(power))




