from device.ats_sa import ats_sa
from device.ats_sg import ats_sg
from logic.ats_sync import ats_sync
import time

cmp200_resource_name = "TCPIP::192.168.1.199::INSTR"

class ats_cmp200(ats_sa, ats_sg):
    def __init__(self):
        super().__init__(cmp200_resource_name)
        self._interval = 10
        self._had_pre_measure = False
        self.initial_sequence()
    
    def initial_sequence(self):
        self.query("*IDN?")
        self.query("*RST;*OPC?")
        self.query("*CLS;*OPC?")

    # To Do: open configurations
    def generate(self, config):
        # self.write("ROUTe:GPRF:GEN:SPATh 'Port3.IFOut'")
        self.write("ROUTe:GPRF:GEN:SPATh 'Port1.RRH.RF1'")
        self.write("SOUR:GPRF:GEN:BBM ARB")
        self.write("SOUR:GPRF:GEN:ARB:FILE '@USERDATA/waveform/NR5G_FR2_UL_100MHz_SRS120_CP_OFDM_RB0_66_64QAM.wv'")
        self.query("SOUR:GPRF:GEN:ARB:FILE?")
        self.write("SOUR:GPRF:GEN:RFS:FREQ 28.0e9")
        self.query("SOUR:GPRF:GEN:RFS:FREQ?")
        self.query("SOUR:GPRF:GEN:RFS:LEV -20.0;*OPC?")
        self.query("SOUR:GPRF:GEN:RFS:LEV?")
        self.write("SOUR:GPRF:GEN:STAT ON")
        self.query("SOUR:GPRF:GEN:STAT:ALL?")
        self.query("SOUR:GPRF:GEN:STAT:ALL?")
        time.sleep(2)
        self.query("SOUR:GPRF:GEN:STAT:ALL?") # wait for adj ?

    def _pre_measure(self, config):
        # print("_pre_measure")
        # self.write("ROUT:NRMM:MEAS:SPAT 'Port2.IFIn'")
        self.write("ROUT:NRMM:MEAS:SPAT 'Port3.RRH.RF2'")
        self.write("CONF:NRMM:MEAS:RFS:FREQ 28.000000GHz")
        self.write("CONF:NRMM:MEAS:RFS:ENP 0.000000")
        # self.write("CONF:NRMM:MEAS:RFS:ENP -10")
        self.write("CONF:NRMM:MEAS:RFS:FREQ 28.000000GHz;FOFF 0.000000")
        self.write("CONF:NRMM:MEAS:RFS:MLOF 0.0")
        self.write("CONF:NRMM:MEAS:CC1:PLCid 3")
        self.write("CONF:NRMM:MEAS:CC1:TAP 3")
        self.write("CONF:NRMM:MEAS:MEV:DMOD TDD")
        self.write("CONF:NRMM:MEAS:MEV:RES:ALL ON,ON,ON,ON,ON,ON,ON,ON,ON,ON,ON,ON")
        self.write("CONF:NRMM:MEAS:MEV:SCO:POW 1;MOD 1;SPEC:SEM 1;ACLR 1")
        self.write("CONF:NRMM:MEAS:ULDL:PATT S120K,0,0,8,0")
        self.write("CONF:NRMM:MEAS:ULDL:PER MS1")
        self.write("CONF:NRMM:MEAS:CC1:CBAN B100")
        self.write("CONF:NRMM:MEAS:CCAL:TXBW:SCSP S120K")
        self.write("CONF:NRMM:MEAS:CC1:BWP BWP0,S120,NORM,MAX,0")
        self.write("CONF:NRMM:MEAS:CC1:ALL:PUSC  A,14,0,66,0,Q64")
        self.write("CONF:NRMM:MEAS:CC1:ALL:PUSC:ADD 1,1,0.0,0")
        self.write("CONF:NRMM:MEAS:CC1:BWP:PUSC:DFTP BWP0,OFF")
        self.write("CONF:NRMM:MEAS:CC1:BWP:PUSC:DMTA BWP0,1,0,1")
        self.write("TRIG:NRMM:MEAS:MEV:SOUR 'Free Run (Fast Sync)'")
        self.write("CONF:NRMM:MEAS:MEV:REP SING")
        self.write("CONF:NRMM:MEAS:MEV:SCON NONE")
        self.write("CONF:NRMM:MEAS:MEV:MMOD NORM")
        self.write("CONF:NRMM:MEAS:MEV:MOEX OFF")
        self.write("ABOR:NRMM:MEAS:MEV")
        self.query("*OPC?")
        self._had_pre_measure = True

    # To Do: open configurations
    def measure(self, config):
        if self._had_pre_measure is False:
            self._pre_measure(config)
            time.sleep(3)
        self.query("INIT:NRMM:MEAS:MEV;*OPC?")
        result_mod = self.query("FETC:NRMM:MEAS:MEV:MOD:EXTR?")
        
        result_mod = result_mod.strip()
        list_mod = result_mod.split(",")
        # self.query("FETC:NRMM:MEAS:MEV:MOD:CURR?")
        # self.query("SYST:ERR:ALL?")

        # for item in list_mod:
        #     if item == "INV":
        #         item = "INV"
        #     else:
        #         item = str((float)(item))

        offset_eirp = float(config["eirp_offset"])
        for i in range(len(list_mod)):
            try:
                if i == 18: #  temporary for EIRP
                    list_mod[i] = "{:.6f}".format(float(list_mod[i]) + offset_eirp)
                else:
                    list_mod[i] = "{:.6f}".format(float(list_mod[i]))
            except:
                pass
        # To Do: clarify what we need to return
        rtn_dict = {"EVM RMS Low": list_mod[2] + " %", 
                    "EVM RMS High": list_mod[3] + " %",
                    "EIRP": list_mod[18] + " dBm"} 
                    # "Tx Power": list_mod[18] + " dBm"
                    # "Peak Power": list_mod[19] + " dBm"
                    # "RB Power": list_mod[20] + " dBm"

        print("[CMP200]: {}".format(rtn_dict))
        return rtn_dict


