from device.ats_n9021b import ats_n9021b

n9021b_resource_name = "TCPIP0::169.254.251.111::inst0::INSTR"

class ats_n9021b_eth(ats_n9021b):
    def __init__(self):
        super().__init__(n9021b_resource_name)