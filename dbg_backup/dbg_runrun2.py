# import os
# import csv
# import time

# import pyvisa
# rm = pyvisa.ResourceManager()
# list_resource = rm.list_resources()
# list_resource
# sa = rm.open_resource(list_resource[0])
# idn = sa.query("*IDN?")
# print("idn={}".format(idn))


# # udc_w_ckg-ref-mode 3
# # udc_s_tx 1
# # udc_s_lo 24

# # sa.write("INST:SEL NR5G")
# # sa.write("SYST:PRES")
# # sa.write("DISP:WIND:TRAC:Y:RLEV 10")
# # sa.write("FREQ:SPAN 1MHZ")
# # sa.write("CONF:EVM")
# # time.sleep(2)
# # sa.write("CCAR:REF {}GHZ".format(24.6))
# # time.sleep(10)
# # sa.write("EVM:OPT")
# # sa.write("*OPC?")
# # time.sleep(2)
# # sa.write("*CLS")
# # sa.read_termination = '\n'
# # result_evm = sa.query("FETC:EVM?")
# # print("result_evm={}".format(result_evm))
# # sa.write("*CLS")
# file_fullpath = "D:\\Users\\Instrument\\Documents\\NR5G\\screen\\screenQQQ3.png"
# file_name = "screenQQQ4"
# sa.write("MMEM:STOR:SCR '{}'".format(file_name))


# fileData = bytes(sa.query_binary_values('MMEM:DATA? "{}"'.format(file_fullpath), datatype='s'))

# py_path = os.path.dirname(os.path.realpath(__file__))
# py_path = py_path + "\\"
    
# # newFile = open("{}qqq.png".format(py_path), "wb")
# # newFile.write(fileData)
# # newFile.close()
