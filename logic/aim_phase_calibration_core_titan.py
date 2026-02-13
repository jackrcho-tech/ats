from tool.pather import pather
from device.ats_titan import ats_titan
from logic.aim_phase_calibration_core_unicorn_jio import aim_phase_calibration_core_unicorn_jio

class aim_phase_calibration_core_titan(aim_phase_calibration_core_unicorn_jio):
    def __init__(self):
        super().__init__()

    def aim_connect(self, com):
        try:
            self._aim = ats_titan(port_name="COM{}".format(com))
        except Exception as e:
            print(e)
            self._aim_connect = False
        else:
            self._aim_connect = True
        return self._aim_connect
    
    def write_p_offset_to_bin(self, title, config = ""):
        bin_path = pather.gen_log_path(title)
        aim = config["aim"] + 1
        unit = config["unit"]
        element = config["element"]
        if config["direction"] == "tx":
            direction = "0"
        else:
            direction = "1"
        if config["pol"] == "v":
            pol = "0"
        else:
            pol = "1"
        phase = "0"
        gain = "0"
        p_offset = config["p_offset"]
        line = "<params>{} {} {} {} {} {} {} {}</params>\r".format(aim, pol, direction, unit+1, element+1, phase, gain, p_offset)
        with open(bin_path, mode='a') as file:
            file.write(line)

