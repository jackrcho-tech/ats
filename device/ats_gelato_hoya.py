from device.ats_aim import ats_aim
import time


class ats_gelato_hoya(ats_aim):
    def __init__(self, port_name, baudrate = 115200, read_timeout = 120):
        super().__init__(port_name, baudrate, read_timeout)
        self._end_string = "ATK_DONE_OK"
        self._aim_freq = 26

    def reset_register(self):
        for chip in range(16):
            self.write_and_read("aimctl glcmd awmf_w_reg {}_0x036_0x000000000000".format(chip+1))
            self.write_and_read("aimctl glcmd awmf_w_reg {}_0x039_0x000000000000".format(chip+1))

    def pluto_pc_init(self):
        self.write_and_read("atk_bk_to_eng_mode")
        

        self.write_and_read("aimctl glcmd aim_w_trx 1")
        self.write_and_read("aimctl glcmd awmf_w_atc_all 1")
        self.write_and_read("aimctl glcmd bf_w_fbs_enable 0")
        self.write_and_read("aimctl glcmd Bf_w_rfpath_cal_start 1")
        # self.write_and_read("aimctl glcmd bf_s_clr_fbs_freq_list")
        self.reset_register()

    def pluto_rft_init(self):
        self.write_and_read("atk_bk_to_eng_mode")

    def rr_init(self):
        self.pluto_rft_init()

    def write_aim_sn(self, sn):
        self.write_and_read("aimctl glcmd aim_w_sn  {}".format(sn))

    def get_temperature(self):
        return None

    def set_lo(self, lo, x8=1, x16=1):
        command = "aimctl lo {}_0x10".format(round(lo * 1000000))
        
        return self.write_and_read(command)

    def set_beam(self, polvBeam=1, polhBeam=1):
        if self._direction == "tx":
            direction = "1"
        else:
            direction = "2"

        command = "aimctl glcmd aim_w_beam {}_{}_{}".format(direction, polvBeam, polhBeam)
        
        return self.write_and_read(command)

    def set_bfr_atten(self, direction, atten):
        self.set_attenuation(atten*2, direction)

    def recall_cal_data(self):
        pass

    def restart(self):
        pass

    def save_config(self):
        pass

    def pol_attenuation(self, pol, freq, atten, direction=1):
        # args:
        # [trx - tx->1, rx->2]
        # [pol - H->0 V->1]
        # [APO freq]
        # [atten - -15 ~ 15 (0.5db per step)]
        if pol == "h":
            pol = 0
        elif pol == "v":
            pol = 1
        else:
            raise Exception("pol_attenuation invalid pol:{}".format(pol))
        self.write_and_read("aimctl glcmd aim_w_balance_vh_att {}_{}_{}_{}".format(direction, pol, freq, atten))

    def clear_eeprom(self):
        self.write_and_read("aimctl glcmd bf_s_clr_fbs_freq_list")

    def disable_rf_path(self):
        self.write_and_read("aimctl glcmd Bf_w_rfpath_cal_start 0")

    def set_attenuation(self, atten, direction="tx"):
        if direction == "tx":
            direction = "1"
        else:
            direction = "2"
        command = "aimctl glcmd aim_w_atten {}_{}".format(direction, atten)
        return self.write_and_read(command)
        time.sleep(1)

    def set_phase_beam(self, polvBeam, polhBeam, direction="tx"):
        if direction == "tx":
            direction = "1"
        else:
            direction = "2"
        # command = "aimctl glcmd bf_s_fbs_bcst " + direction + "_" + str(polvFreq) + "_" + str(polvBeam) + "_0" + str(polhFreq) + "_" + str(polhBeam) + "_0"
        command = "aimctl glcmd bf_s_apo_bcst_tdbs {}_{}_0_0_{}_0_0".format(direction, polvBeam, polhBeam)
        command = "aimctl glcmd aim_w_beam {}_{}_{}".format(direction, polvBeam, polhBeam)
        
        return self.write_and_read(command)

    def set_direction(self, direction):
        assert direction in ["tx", "rx"]
        self._direction = direction
        if direction == "tx":
            self.write_and_read("aimctl glcmd aim_w_trx 1")
            self.write_and_read("aimctl glcmd udc_s_ifrf 0_1_0")
        else:
            self.write_and_read("aimctl glcmd aim_w_trx 2")
            self.write_and_read("aimctl glcmd udc_s_ifrf 0_2_0")

    def read_eeprom(self, addr, read_size, mem_block):
        assert mem_block in ["aiml", "aimh"]
        if mem_block == "aiml":
            mem_block = 0
        else:
            mem_block = 1

        command = "aimctl glcmd tt_r_eeprom {}_{}_{}_0".format(mem_block, hex(addr), hex(read_size))
        rtn = self.write_and_read(command)
        start_keyword = "address:"
        end_keyword = "ATK_DONE_OK"
        start_index = rtn.find(start_keyword) + len(start_keyword)
        end_index = rtn.find(end_keyword)
        rtn = rtn[start_index: end_index]
        return rtn.strip()

    def write_eeprom(self, addr, data, mem_block="aiml"):
        assert mem_block in ["aiml", "aimh"]
        if mem_block == "aiml":
            mem_block = 0
        else:
            mem_block = 1

        # data = data.replace("_", "")
        # data = data.replace("0x", "")
        command = "aimctl glcmd tt_w_eeprom {}_{}_{}".format(mem_block, hex(addr), data)
        rtn = self.write_and_read(command)
        return rtn

    def read_eeprom_checksum(self):
        command = "aimctl glcmd tt_r_fbs_checksum"
        rtn = self.write_and_read(command)
        start_keyword = "FBS partition 1 checksum"
        end_keyword = "FBS partition 16 checksum"
        start_index = rtn.find(start_keyword)
        end_index = rtn.find(end_keyword)
        end_index = end_index + len(end_keyword) + 37
        rtn = rtn[start_index: end_index]
        return rtn.split("\r\n")

    def read_eeprom_checksum_apo(self):
        command = "aimctl glcmd tt_r_apo_checksum"
        rtn = self.write_and_read(command)
        self._logger.print("read_eeprom_checksum_apo rtn={}".format(rtn))
        start_keyword = "checksum MD5:"
        start_index = rtn.find(start_keyword) + len(start_keyword)
        rtn = rtn[start_index: start_index+32]
        self._logger.print("read_eeprom_checksum_apo rtn={}".format(rtn))
        return rtn

    def save_fbs(self):
        command = "aimctl glcmd aim_s_fbs_freq_list"
        rtn = self.write_and_read(command)
        return rtn.split("\r\nok")[0]

    def set_rf_path(self, unit, direction, pol, element, step):
        command = "aimctl glcmd bf_w_rf_path {}_{}_{}_{}_{}_0".format(unit, direction, pol, element, step)
        self.write_and_read(command)

    def check_rf_path(self, unit, direction, pol, element, step, check_list):
        return True
        # hoya version claims no need to check

    def config_fbs(self, freq_num, row_num, pol_num, trx_num):
        # command = "aimctl glcmd bf_w_fbs_config {}_{}_{}_{}".format(freq_num, row_num, pol_num, trx_num)
        command = "aimctl glcmd bf_w_fbs_config {}_{}".format(freq_num, row_num)
        
        self.write_and_read(command)

    def write_fbs(self, unit, direction, pol, freq, row, code1, code2):
        if direction == "tx":
            direction = "1"
        else:
            direction = "2"
        if pol == "v":
            pol = "1"
        else:
            pol = "0"
        command = "aimctl glcmd bf_w_fbs {}_{}_{}_{}_{}{}{}".format(unit, direction, pol, freq, row, code1, code2)
        self.write_and_read(command)

    def set_apo_freq(self, freq):
        freq = (float)(freq)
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
        elif freq == 24.5:
            freq = 5
        elif freq == 25.5:
            freq = 6
        elif freq == 26.5:
            freq = 7
        elif freq == 27.5:
            freq = 8
        elif freq == 28.5:
            freq = 9
        elif freq == 29.5:
            freq = 10

        command = "aimctl glcmd bf_w_apo_freq {}".format(freq)
        self.write_and_read(command)


    def write_apo(self, unit, direction, code, freq=26):
        # freq 26->0, 25->1, 27->2, 28->3, 29->4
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
        elif freq == 24.5:
            freq = 5
        elif freq == 25.5:
            freq = 6
        elif freq == 26.5:
            freq = 7
        elif freq == 27.5:
            freq = 8
        elif freq == 28.5:
            freq = 9
        elif freq == 29.5:
            freq = 10

        if direction == "tx":
            direction = "1"
        else:
            direction = "2"
        command = "aimctl glcmd aim_w_phase_offset {}_{}_{}{}".format(unit, direction, freq, code)
        self.write_and_read(command)

    def set_cs(self, source):
        command = "aimctl glcmd aim_w_codebook_source {}".format(source)
        self.write_and_read(command)

    def write_eeprom_info(self, info):
        company = info["company"]
        sn = info["sn"].zfill(13)
        hw_ver = info["hw_ver"]
        cali_date = info["cali_date"]
        config_ver = info["config_ver"]

        self.write_and_read("aimctl glcmd aim_w_company {}".format(company))
        self.write_and_read("aimctl glcmd aim_w_sn {}".format(sn))
        self.write_and_read("aimctl glcmd tt_w_ver {}".format(hw_ver))
        self.write_and_read("aimctl glcmd aim_w_cal_date {}".format(cali_date))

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
        max_num_sec = "one"
        max_pow_ant = "50"
        min_pow_ant = "50"
        max_num_band = "one"
        max_pow_pa_ant = "50"
        min_pow_pa_ant = "50"
        self.write_and_read("aimctl glcmd aim_w_band {}".format(band))
        self.write_and_read("aimctl glcmd aim_w_max_sup_freq_dl {}".format(max_sup_freq_dl))
        self.write_and_read("aimctl glcmd aim_w_min_sup_freq_dl {}".format(min_sup_freq_dl))
        self.write_and_read("aimctl glcmd aim_w_max_sup_band_dl {}".format(max_sup_band_dl))
        self.write_and_read("aimctl glcmd aim_w_max_car_band_dl {}".format(max_car_band_dl))
        self.write_and_read("aimctl glcmd aim_w_min_car_band_dl {}".format(min_car_band_dl))
        self.write_and_read("aimctl glcmd aim_w_max_sup_freq_ul {}".format(max_sup_freq_ul))
        self.write_and_read("aimctl glcmd aim_w_min_sup_freq_ul {}".format(min_sup_freq_ul))
        self.write_and_read("aimctl glcmd aim_w_max_sup_band_ul {}".format(max_sup_band_ul))
        self.write_and_read("aimctl glcmd aim_w_max_car_band_ul {}".format(max_car_band_ul))
        self.write_and_read("aimctl glcmd aim_w_min_car_band_ul {}".format(min_car_band_ul))
        self.write_and_read("aimctl glcmd aim_w_max_num_sec {}".format(max_num_sec))
        self.write_and_read("aimctl glcmd aim_w_max_pow_ant {}".format(max_pow_ant))
        self.write_and_read("aimctl glcmd aim_w_min_pow_ant {}".format(min_pow_ant))
        self.write_and_read("aimctl glcmd aim_w_max_num_band {}".format(max_num_band))
        self.write_and_read("aimctl glcmd aim_w_max_pow_pa_ant {}".format(max_pow_pa_ant))
        self.write_and_read("aimctl glcmd aim_w_min_pow_pa_ant {}".format(min_pow_pa_ant))
        self.write_and_read("aimctl glcmd aim_w_conf_ver {}".format(config_ver))








