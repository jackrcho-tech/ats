from device.ats_sa import ats_sa
from logic.ats_sync import ats_sync


n9021b_resource_name = "USB0::0x2A8D::0x280B::MY59310222::INSTR"

class ats_n9021b(ats_sa):
    def __init__(self, resource_name=n9021b_resource_name):
        super().__init__(resource_name)

    def prepare_udc_performance(self):
        self.query("MMEM:LOAD:SCON 'D:/Robert/FR1-TM31a-SCS120-BW400-SPCoff_1ms.screen';*OPC?")
    
    def measure_udc_performance(self, freq):
        self.query("CCAR:REF {};*OPC?".format(freq))
        self.query("POW:RANG:OPT IMM;*OPC?")
        result_evm = self.query("FETC:EVM?")
        result_evm = result_evm.strip()
        list_evm = result_evm.split(",")
        # rtn = {"EVM (RMS)(%)":(float)(list_evm[1]),
        #         "Channel Power (Total)(dBm)":(float)(list_evm[22])}
        # return rtn
        return [(float)(list_evm[1]), (float)(list_evm[22])]


    