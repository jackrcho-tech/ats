import os
import csv
import time

import pyvisa
rm = pyvisa.ResourceManager()
list_resource = rm.list_resources()
list_resource
sa = rm.open_resource(list_resource[0], timeout=20000)
idn = sa.query("*IDN?")
print("idn={}".format(idn))

sa.query("INST:SEL NR5G; *OPC?")
sa.query("CONF:EVM; *OPC?")

py_path = os.path.dirname(os.path.realpath(__file__))
py_path = py_path + "\\"

file_fullpath = "D:\\test8.sgen"
sa.write("MMEM:LOAD:EVM:SET CC0,'{}'".format(file_fullpath))
