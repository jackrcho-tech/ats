from device.ats_n9042b import ats_n9042b

n9042b_resource_name = "TCPIP0::192.168.17.68::INSTR"

class ats_n9042b_eth(ats_n9042b):
    def __init__(self):
        super().__init__(n9042b_resource_name)