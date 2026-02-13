from device.ats_ats1800c import ats_ats1800c
from device.ats_osp220 import ats_osp220
import time

catr = ats_ats1800c()
print(catr.idn())

catr.set_system_power(1)
catr.set_azim_pos(120)
catr.trigger_azim_start()
catr.set_azim_pos(0)
catr.trigger_azim_start()

catr.set_elev_pos(120)
catr.trigger_elev_start()
catr.set_elev_pos(0)
catr.trigger_elev_start()

catr.set_fesw_power(1)
catr.set_fesw_pos(1)
catr.trigger_fesw_start()
catr.set_fesw_pos(2)
catr.trigger_fesw_start()
catr.set_fesw_pos(4)
catr.trigger_fesw_start()

switch = ats_osp220()
print(switch.idn())

