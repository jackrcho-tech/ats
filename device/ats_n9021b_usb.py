from device.ats_n9021b import ats_n9021b

n9021b_resource_name = "USB0::0x2A8D::0x280B::MY59310222::INSTR"

class ats_n9021b_usb(ats_n9021b):
    def __init__(self):
        super().__init__(n9021b_resource_name)