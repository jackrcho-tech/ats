
from device.ats_aim import ats_aim
import re

class ats_nova(ats_aim):
    def __init__(self, port_name="", baudrate=115200, read_timeout=50):
        super().__init__(port_name, baudrate, read_timeout)
        self._end_string = "ATK_DONE_OK"
        self._terminated_character = "\n"

    def _confirm_direction(self, direction):
        if direction == "tx":
            return 0
        elif direction == "rx":
            return 1
        else:
            return direction

    def _confirm_pol(self, pol):
        if pol == "n45":
            return 0
        elif pol == "p45":
            return 1
        else:
            return pol

    def rr_init(self):
        self.write_and_read("aim_rw_mem 0xFFFFFDF8_0xFFFFFCEE")
            
    def set_lo(self, lo, x8=1, x16=1):
        self.write_and_read("synth_w_8x_16x {}_{}_{}".format(x8, x16, lo*1000000))

    def restart(self):
        self.write_and_read("restart")
        self.rr_init()

    def reset_udc_atten(self, direction, pol):
        direction = self._confirm_direction(direction)
        pol = self._confirm_pol(pol)
        for mem_slot in range(7):
            self.set_udc_atten(direction, pol, 0, mem_slot)

    def set_udc_atten(self, direction, pol, atten, mem_slot):
        # udc_w_init_atten [tx/rx:0/1]_[v/h:0/1]_[att:0~15,step:1]_[mem_slot:0~6]
        direction = self._confirm_direction(direction)
        pol = self._confirm_pol(pol)
        self.write_and_read("udc_w_init_atten {}_{}_{}_{}".format(direction, pol, atten, mem_slot))

    def recall_cal_data(self, index, band):
        self.write_and_read("udc_w_init_atten_index {}".format(index))
        self.write_and_read("bfr_w_load_caldata {}".format(index))
        self.write_and_read("bfr_w_load_beam {}".format(index))
        self.write_and_read("bfr_w_band {}".format(band))

    def save_config(self):
        self.write_and_read("aim_w_save_config")
    
    def set_direction(self, direction):
        # "aim_w_trx_set", 4, "args: [TX/RX - 0/1]_[Combine/Branch - 0/1]_[Local/External-LO - 0/1]_[MANUAL/AUTO TRX - 0/1]" },
        direction = self._confirm_direction(direction)
        self.write_and_read("aim_w_trx_set {}_0_0_0".format(direction))

    def set_beam(self, beam_h=274, beam_v=274):
        # "bfr_w_beam_sw_hv", 2, "args: [BEAM-H - 0~1023]_[BEAM-V - 0~1023]"},
        self.write_and_read("bfr_w_beam_sw_hv {}_{}".format(beam_h, beam_v))

    def set_bfr_atten(self, direction, atten):
        # "bfr_w_atten", 2, "args: [TX/RX - 0/1]_[ATTEN - 0~60 (0.5db per step)]"},
        direction = self._confirm_direction(direction)
        self.write_and_read("bfr_w_atten {}_{}".format(direction, atten))

    def get_temperature(self):
        temp = self.write_and_read("bfr_r_temperature 1")
        start = temp.find("[")
        end = temp.find("]")
        if start != -1 and end != -1 and start < end:
            return float(temp[start+1:end])
        else:
            return None

    def get_temperature_all(self):
        rtn = self.write_and_read("aim_r_status")

        temp_info_pattern = r"chip #(\d+):\s*(-?\d+)"
        temp_matches = re.findall(temp_info_pattern, rtn)
        temp_info = {f"chip{num}": int(val) for num, val in temp_matches}
        temp_info["chip_avg"] = (temp_info["chip1"] +
                                temp_info["chip2"] +
                                temp_info["chip3"] +
                                temp_info["chip4"]) / 4.0

        udc_temp_pattern = r"UDC Temp info:[\s\S]*?Chip #1: (\d+) C\.[\s\S]*?Chip #2: (\d+) C\."
        udc_temp_matches = re.search(udc_temp_pattern, uart_msg)
        udc_temp_info = {
            "udc1": int(udc_temp_matches.group(1)),
            "udc2": int(udc_temp_matches.group(2))
        }
        udc_temp_info["udc_avg"] = (udc_temp_info["udc1"] +
                                    udc_temp_info["udc2"]) / 2.0

        cpu_temp_pattern = r"The CPU Temperature is (\d+) C\."
        cpu_temp_matches = re.search(cpu_temp_pattern, uart_msg)
        cpu_temp = int(cpu_temp_matches.group(1)) if cpu_temp_matches else None


        return {
            **temp_info,
            **udc_temp_info,
            "fpga": cpu_temp
        }

    def write_aim_sn(self, sn):
        self.write_and_read("aim_w_sn {}".format(sn))












    