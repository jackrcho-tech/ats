import time
from device.ats_m9384b import ats_m9384b
from device.ats_n9021b import ats_n9021b



import pyvisa
rm = pyvisa.ResourceManager()
sg = rm.open_resource("TCPIP0::169.254.89.249::inst0::INSTR")
sa = rm.open_resource("TCPIP0::169.254.251.111::inst0::INSTR")
print(sg.query("*IDN?"))
print(sa.query("*IDN?"))