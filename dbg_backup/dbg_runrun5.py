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

# sa.write('MMEM:STOR:TRAC:FORM:DATA REAL')


# sa.write('MMEM:STOR:TRAN:FTP')
fullpath = "G:\\tes8.sgen"
sa.write("MMEM:DATA? '{}'".format(fullpath))

waveform_data = b''  # Initialize an empty byte string
chunk_size = 1024  # Adjust this value based on your requirements

print("1")
waveform_data = b''  # Initialize an empty byte string
timeout = 5  # Adjust this value based on your requirements

while True:
    try:
        chunk = sa.read_bytes(chunk_size)
        waveform_data += chunk
    except pyvisa.errors.VisaIOError as e:
        if e.error_code == pyvisa.constants.VI_ERROR_TMO:
            break  # Break the loop if a timeout occurs
        else:
            raise e
    
print("2")

# print("waveform_data={}".format(waveform_data))
fullpath = "G:\\test3.sgen"
print("3")
sa.write("MMEM:DATA '{}', {}".format(fullpath, waveform_data))
print("4")
# rtn_cfg = bytes(sa.query_binary_values('MMEM:DATA? "{}"'.format(fullpath), datatype='s'))
# rtn_cfg = sa.query_binary_values('MMEM:DATA? "{}"'.format(fullpath), datatype='B')

# print("rtn_cfg={}".format(rtn_cfg))

# filename = "tes2.sgen"
# fullpath = "{}cfg\\{}".format(py_path, filename)
# cfg_file = open(fullpath, "wb")
# cfg_file.write(rtn_cfg)
# cfg_file.close()

# string_data = 'Hello, World!'
# data_bytes = string_data.encode()

# with open(fullpath, 'rb') as file:
#     data = file.read()

# fullpath = "G:\\tes4.sgen"
# sa.write_binary_values('MMEM:DATA "{}"'.format(fullpath), rtn_cfg, datatype='B')
