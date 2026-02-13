

import os
import math
import time
import scipy.io
import numpy as np
import threading
import interface.iio_interface as iioi


from logic.ats_sequencer import ats_sequencer
from config.ats_config_oru import ats_config_oru
from config.ats_config_udc import ats_config_udc


the_config = ats_config_oru()
# the_sequencer = ats_sequencer(the_config)
# the_sequencer.run_test_dummy_oru()


print("\ngeneral:")
print(the_config.general_config)
print("\noru:")
print(the_config.oru_config)
print("\nsa:")
print(the_config.sa_config)
print("\nspecification:")
print(the_config.specification_config)
print("\ntest:")
print(the_config.test_config)
print("\n")





        
# Q1
# import pyvisa
# rm = pyvisa.ResourceManager()
# list_resource = rm.list_resources()
# the_instrument = rm.open_resource(list_resource[0])
# the_instrument.write("CONF:ACP")
# the_instrument.query("FETC:ACP?")
# print("ACP RAW:{}".format(result_acp))
# result_acp = result_acp.strip()
# list_acp = result_acp.split(",")
# print("Lower ACP A = {} dBc".format((float)(list_acp[4])))
# print("Upper ACP A = {} dBc".format((float)(list_acp[6])))
# print("Lower ACP B = {} dBc".format((float)(list_acp[8])))
# print("Upper ACP B = {} dBc".format((float)(list_acp[10])))
        
# the_instrument.write("CONF:SEM")
# the_instrument.query("FETC:SEM?")
# print("SEM RAW:{}".format(result_sem))
# result_sem = result_sem.strip()
# list_sem = result_sem.split(",")

# for i in range(len(list_sem)):
#     print("list_sem[{}] = {}".format(i, (float)(list_sem[i])))

# RAW SERIAL
# import serial
# sp=serial.Serial("/dev/tty.usbserial-A10M4D0S", 230400, timeout=3)
# sp.write("udc_r_help\r\n".encode())
# reading_line = sp.readline().decode()
# reading_line


# ats_udc
# from ats_udc import ats_udc
# config = {}
# config["port_name"] = "/dev/tty.usbserial-A10M4D0S"
# config["baudrate"] = 230400
# config["read_timeout"] = 3
# udc = ats_udc(config)
# udc.write("udc_r_help")
# reading_lines = udc.read()
# print("reading_lines={}".format(reading_lines))