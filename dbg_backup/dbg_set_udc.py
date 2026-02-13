
from device.ats_udc import ats_udc

config_udc = {}
config_udc["port_name"] = "COM10"
config_udc["baudrate"] = 230400
config_udc["read_timeout"] = 3

the_udc = ats_udc(config_udc)
the_udc.write("udc_w_ckg-ref-mode 3")
the_udc.read()
the_udc.write("udc_s_tx 1")
the_udc.read()
the_udc.write("udc_s_lo 22")
the_udc.read()