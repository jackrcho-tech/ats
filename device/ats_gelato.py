from device.ats_aim import ats_aim
import time

class ats_gelato(ats_aim):
    def __init__(self, port_name, baudrate = 230400, read_timeout = 120):
        super().__init__(port_name, baudrate, read_timeout)
        self._end_string = "ok" + self._terminated_character
        self._aim_freq = 26
        self._lo = "5.5"

    def reset_register(self):
        for chip in range(16):
            self.write_and_read("aim_w_awmf_reg_{}_0x036_0x00_0x00_0x00_0x00_0x00_0x00".format(chip+1))
            self.write_and_read("aim_w_awmf_reg_{}_0x039_0x00_0x00_0x00_0x00_0x00_0x00".format(chip+1))

    def pluto_pc_init(self):
        self.write_and_read("tt_w_mb_mode_2")
        self.write_and_read("aim_w_awmf_atc_on")
        self.write_and_read("aim_w_fbs_select_off")
        self.reset_register()

    def pluto_rft_init(self):
        self.write_and_read("tt_w_mb_mode_2")
        self.write_and_read("aim_w_awmf_atc_on")
        # self.write_and_read("tt_w_adf_lo_{}".format(self._lo))
        # self.write_and_read("udc_w_mixeriq_18_0_234_234_0")
        # self.write_and_read("udc_w_mixeriq_19_0_234_234_0")
        self.write_and_read("udc_s_ifrf_0_1_0")
        self.write_and_read("aim_w_fbs_select_on")

    def set_lo(self, lo):
        self.write_and_read("tt_w_adf_lo_{}".format(self._lo))

    def clear_eeprom(self):
        self.write_and_read("tt_s_eeprom_erase_aimh") # codebook

    def set_phase_beam(self, polvBeam, polhBeam, direction="tx"):
        command = "aim_s_fbs_bcst_" + direction + "_" + str(self._aim_freq) + "_" + str(polvBeam) + "_" + str(self._aim_freq) + "_" + str(polhBeam)
        return self.write_and_read(command)
        # "aim_s_fbs_bcst_tx_26_1_26_1"
        # "aim_s_fbs_bcst_rx_26_1_26_1"

    def set_direction(self, direction):
        assert direction in ["tx", "rx"]
        if direction == "tx":
            self.write_and_read("udc_s_ifrf_0_1_0")
        else:
            self.write_and_read("udc_s_ifrf_0_2_0")

    def read_eeprom(self, addr, read_size, mem_block):
        assert mem_block in ["aiml", "aimh"]
        command = "tt_r_eeprom_" + mem_block + "_" + hex(addr) + "_" + str(read_size) + "_raw"
        rtn = self.write_and_read(command)
        return rtn.split("\r\n")[0]

    def write_eeprom(self, addr, data, mem_block="aiml"):
        assert mem_block in ["aiml", "aimh"]
        command = "tt_w_eeprom_{}_{}_{}".format(mem_block, hex(addr), data)
        rtn = self.write_and_read(command)
        return rtn

    def read_eeprom_checksum(self):
        command = "tt_r_fbs_checksum"
        rtn = self.write_and_read(command)
        return (rtn.split("\r\nok")[0]).split("\r\n")

    def save_fbs(self):
        command = "aim_s_fbs_freq_list"
        rtn = self.write_and_read(command)
        return rtn.split("\r\nok")[0]

    def set_rf_path(self, unit, direction, pol, element, step):
        command = "aim_s_rf_path_{}_{}_{}_{}_{}_0".format(unit, direction, pol, element, step)
        self.write_and_read(command)

    def set_rf_path_open(self, unit, direction, pol, element, step):
        command = "aim_s_rf_path_open_{}_{}_{}_{}_{}_0".format(unit, direction, pol, element, step)
        self.write_and_read(command)

    def check_rf_path(self, unit, direction, pol, element, step, check_list):
        command = "aim_s_rf_path_{}_{}_{}_{}_{}_0_1".format(unit, direction, pol, element, step)
        rtn = self.write_and_read(command, check_list)
        if check_list[1] in rtn:
            return False
        return True
    
    def get_temperature(self):
        command = "aim_r_awmf_temp"
        rtn = self.write_and_read(command)
        return rtn 

    def config_fbs(self, freq_num, row_num, pol_num, trx_num):
        command = "aim_w_fbs_config_{}_{}_{}_{}".format(freq_num, row_num, pol_num, trx_num)
        self.write_and_read(command)

    def write_fbs(self, unit, direction, pol, freq, row, code1, code2):
        command = "aim_w_fbs_{}_{}_{}_{}_{}{}{}".format(unit, direction, pol, freq, row, code1, code2)
        self.write_and_read(command)

    def set_apo_freq(self, freq):
        if freq == 25:
            freq = 1
        elif freq == 26:
            freq = 0
        elif freq == 27:
            freq = 2
        elif freq == 28:
            freq = 3
        elif freq == 29:
            freq = 4

        command = "aim_w_apo_freq_{}".format(freq)
        self.write_and_read(command)

        time.sleep(0.1)

    def write_apo(self, unit, direction, code, freq=26):
       

        command = "aim_w_phase_offset_{}_{}{}".format(unit, direction, code)
        self.write_and_read(command)

    def set_cs(self, source):
        pass

    def write_eeprom_info(self, info):
        company = info["company"]
        sn = info["sn"]
        hw_ver = info["hw_ver"]
        cali_date = info["cali_date"]

        self.write_and_read("aim_w_company_{}".format(company))
        self.write_and_read("aim_w_sn_{}".format(sn))
        self.write_and_read("tt_w_ver_{}".format(hw_ver))
        self.write_and_read("aim_w_cal_date_{}".format(cali_date))

        band = "n258"
        max_sup_freq_dl = "27500000000.0"
        min_sup_freq_dl = "24250000000.0"
        max_sup_band_dl = "3000000000.0"
        max_car_band_dl = "400000000.0"
        min_car_band_dl = "50000000.0"
        max_sup_freq_ul = "27500000000.0"
        min_sup_freq_ul = "24250000000.0"
        max_sup_band_ul = "3000000000.0"
        max_car_band_ul = "400000000.0"
        min_car_band_ul = "50000000.0"
        max_num_sec = "1"
        max_pow_ant = "50"
        min_pow_ant = "50"
        max_num_band = "1"
        max_pow_pa_ant = "50"
        min_pow_pa_ant = "50"
        self.write_and_read("aim_w_band_{}".format(band))
        self.write_and_read("aim_w_max_sup_freq_dl_{}".format(max_sup_freq_dl))
        self.write_and_read("aim_w_min_sup_freq_dl_{}".format(min_sup_freq_dl))
        self.write_and_read("aim_w_max_sup_band_dl_{}".format(max_sup_band_dl))
        self.write_and_read("aim_w_max_car_band_dl_{}".format(max_car_band_dl))
        self.write_and_read("aim_w_min_car_band_dl_{}".format(min_car_band_dl))
        self.write_and_read("aim_w_max_sup_freq_ul_{}".format(max_sup_freq_ul))
        self.write_and_read("aim_w_min_sup_freq_ul_{}".format(min_sup_freq_ul))
        self.write_and_read("aim_w_max_sup_band_ul_{}".format(max_sup_band_ul))
        self.write_and_read("aim_w_max_car_band_ul_{}".format(max_car_band_ul))
        self.write_and_read("aim_w_min_car_band_ul_{}".format(min_car_band_ul))
        self.write_and_read("aim_w_max_num_sec_{}".format(max_num_sec))
        self.write_and_read("aim_w_max_pow_ant_{}".format(max_pow_ant))
        self.write_and_read("aim_w_min_pow_ant_{}".format(min_pow_ant))
        self.write_and_read("aim_w_max_num_band_{}".format(max_num_band))
        self.write_and_read("aim_w_max_pow_pa_ant_{}".format(max_pow_pa_ant))
        self.write_and_read("aim_w_min_pow_pa_ant_{}".format(min_pow_pa_ant))

    def fbs_config(self, freq_num, row_num, pol_num, trx_num):
        command = "aim_w_fbs_config_{}_{}_{}_{}".format(freq_num, row_num, pol_num, trx_num)
        self.write_and_read(command)

    def initialize_catr(self, params):
        lo = params["lo"]
        freq_dut = params["freq_dut"]
        side = params["side"]
        self.write("tt_s_mcu_reset")
        time.sleep(50)
        self.write_and_read("tt_w_mb_mode_2")
        self.write_and_read("aim_w_awmf_atc_on")
        if side.lower() == "high":
            self.write_and_read("udc_s_ifrf_0_1_1")
        elif side.lower() == "low":
            self.write_and_read("udc_s_ifrf_0_1_0")
        self.write_and_read("tt_w_adf_lo_{}".format(lo)) 
        self.write_and_read("aim_w_fbs_select_on")
        self.set_phase_beam(freq_dut, 1, freq_dut, 1)

    def get_temperature(self):
        rtn_temp = self.write_and_read("aim_r_awmf_temp")
        rtn_temp = rtn_temp.split("\r\n")
        temp = rtn_temp[6].replace(":", " ").split()
        return (float)(temp[4])
