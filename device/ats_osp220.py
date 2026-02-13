from device.ats_instrument import ats_instrument
import time

osp220_resource_name = "TCPIP::169.254.2.30::INSTR"

paths = {
    "fe40_p45" : "(@F01M01(0114), F01M01(0015), F01M01(0016), F01M02(0011), F01M02(0012))",
    "fe40_n45" : "(@F01M01(0113), F01M01(0014), F01M01(0015), F01M01(0016), F01M02(0011), F01M02(0012))",
    "p45" : "(@F01M01(0114), F01M01(0015), F01M01(0016), F01M02(0011), F01M02(0012))",
    "n45" : "(@F01M01(0113), F01M01(0014), F01M01(0015), F01M01(0016), F01M02(0011), F01M02(0012))",
}

class ats_osp220(ats_instrument):
    def __init__(self, resource_name=osp220_resource_name):
        super().__init__(resource_name)
        self._path_name = None
    
    def set_path(self, path_name):
        if path_name not in paths.keys():
            raise ValueError(f"Unknown path: {path_name}")
        self._path_name = path_name
        self.write(f"ROUT:CLOS {paths[path_name]}")

    @property
    def path(self):
        return self._path_name

    @path.setter
    def path(self, path_name):
        self.set_path(path_name)
