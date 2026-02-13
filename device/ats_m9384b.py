from device.ats_sg import ats_sg

# m9384b_resource_name = "TCPIP0::169.254.89.249::inst0::INSTR"
m9384b_resource_name = "TCPIP0::192.168.17.105::inst0::INSTR"

class ats_m9384b(ats_sg):
    def __init__(self, resource_name = m9384b_resource_name):
        super().__init__(resource_name)
