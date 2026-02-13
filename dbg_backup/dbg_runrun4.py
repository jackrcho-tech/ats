# import os
# import csv
# import time

# import pyvisa
# rm = pyvisa.ResourceManager()
# list_resource = rm.list_resources()
# list_resource
# sa = rm.open_resource(list_resource[0], timeout=15000)
# idn = sa.query("*IDN?")
# print("idn={}".format(idn))

# sa.query("INST:SEL NR5G; *OPC?")
# sa.query("CONF:EVM; *OPC?")

# py_path = os.path.dirname(os.path.realpath(__file__))
# py_path = py_path + "\\"

# # sa.write('MMEM:STOR:TRAN:FTP')
# fullpath = "G:\\tes2.sgen"
# # rtn_cfg = bytes(sa.query_binary_values('MMEM:DATA? "{}"'.format(fullpath), datatype='s'))
# rtn_cfg = sa.query_binary_values('MMEM:DATA? "{}"'.format(fullpath), datatype='B')

# # print("rtn_cfg={}".format(rtn_cfg))

# # filename = "tes2.sgen"
# # fullpath = "{}cfg\\{}".format(py_path, filename)
# # cfg_file = open(fullpath, "wb")
# # cfg_file.write(rtn_cfg)
# # cfg_file.close()

# # string_data = 'Hello, World!'
# # data_bytes = string_data.encode()

# # with open(fullpath, 'rb') as file:
# #     data = file.read()

# fullpath = "G:\\tes4.sgen"
# sa.write_binary_values('MMEM:DATA "{}"'.format(fullpath), rtn_cfg, datatype='B')
