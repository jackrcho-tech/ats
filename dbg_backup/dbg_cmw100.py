import time
import requests
import os
import datetime
from device.ats_cmp200 import ats_cmp200
from device.ats_gelato import ats_gelato
from device.ats_switch import ats_switch
from device.ats_slide_m2 import ats_slide_m2
from device.ats_cmw100 import ats_cmw100
from device.ats_power_switch import ats_power_switch
from device.ats_udc import ats_udc
from logic.ats_sync import ats_sync
from tool.logger import logger



cmw100 = ats_cmw100()

aim = ats_gelato("COM11", 230400, 30)
aim.open()
aim.pluto_rft_init()
aim.set_phase_beam(1, 0, "tx")

switch_1 = ats_switch("COM9")
switch_1.open()
switch_1.set_port("1")

config = {}
config["port_name"] = "COM4"
config["baudrate"] = 230400
config["read_timeout"] = 3
udc = ats_udc(config)
udc.open()
udc.pluto_init()
udc.set_direction("tx")

freq = "4000E+6"
cmw100.sg_config("freq", freq)
cmw100.sa_config("freq", freq)
cmw100.sg_config("port", "ON, OFF, OFF, OFF, OFF, OFF, OFF, OFF")
cmw100.sa_config("port", "2")
cmw100.sg_config("level", -18)
cmw100.sa_config("exp_power", 0)

cmw100.config_pluto_tx_64QAM()

cmw100.measure_pluto_tx()

tx_power = cmw100.tx_power()

evm = cmw100.evm()

print("tx_power={}, evm={}".format(tx_power, evm))

