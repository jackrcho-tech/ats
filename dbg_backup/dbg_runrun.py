import os
import csv
def write_result(result_to_write):
    py_path = os.path.dirname(os.path.realpath(__file__))
    py_path = py_path + "\\"
    txt_path = py_path + "commands.txt"
    f = open(txt_path, 'w')
    f.write(result_to_write)
    f.close()


import pyvisa
rm = pyvisa.ResourceManager()
list_resource = rm.list_resources()
sg = rm.open_resource(list_resource[0])
idn = sg.query("*IDN?")
print("idn={}".format(idn))

sg.write("SYSTem:PRESet")
sg.write("RF1:FREQuency:CW 28GHZ")
sg.write("RF1:POWer:AMPLitude -10dBm")
sg.write("SIGNal1:MODE NR")
sg.write("SIGNal1:NR5G:CCARrier:PRESet:DTModel FR2BW400M,MU3,TDD,FR2TM31A")


