from device.ats_unicorn_jio import ats_unicorn_jio

class ats_titan(ats_unicorn_jio):
    def __init__(self, port_name="", baudrate=115200, read_timeout=50):
        super().__init__(port_name, baudrate, read_timeout)
        self._terminated_character = "\n"
        self._end_string = "ATK_DONE_OK"

    def init_aim(self):
        self.write_and_read("aimctl ticmd bfr_w_tc_enable 0")
        self.write_and_read("aimctl ticmd titan_w_atten_chain 1_0_0_0_0_0")
        self.write_and_read("aimctl ticmd titan_w_atten_chain 1_1_0_0_0_0")
        self.write_and_read("aimctl ticmd titan_w_trx_set 0_0_0_0")

    def set_rf_path(self, direction, pol, aim, unit, element, step = "0", offset = "0"):
        self.write_and_read("aimctl ticmd bfr_w_bypass_ch {}_{}_{}_{}_{}_{}_0_{}_0_0".format(aim, pol, direction, unit, element, step, offset))

    def queue_spi_write_stream(self, addr, stream1, stream2):
        self.write_and_read("aimctl ticmd titan_qspi_write_stream {}_{}_{}".format(addr, stream1, stream2))
        
    def erase_flash(self):
        self.write_and_read("aimctl ticmd titan_qspi_erase 0xF00000_0x400")   
    
    def set_serial_number(self, sn):
        self.write_and_read("aimctl ticmd titan_w_sn {}".format(sn))

    def set_lo(self, lo):
        self.write_and_read("aimctl ticmd synth_w_8x_16x 0_1_{}".format(lo*1000000))
    
    def temp_compensation(self): # phase calibration do not need 
        self.write_and_read("aimctl ticmd bfr_w_tc_enable 1") #turn on temperature compensation 

    def close_gps_calibration(self):
        self.write_and_read("aimctl ticmd synth_w_clk_offset_sync 0")
    
    def enable_rd_test(self):
        self.write_and_read("aimctl ticmd titan_mode_set 0x99")
        self.write_and_read("aimctl ticmd titan_mode_set 0xa8")

    def disable_rd_test(self):
        self.write_and_read("aimctl ticmd titan_mode_set 0x87")

    def set_ch_on_off(self, chip_id, channel_v, channel_h):
        self.write_and_read("aimctl ticmd bfr_w_ch_on_off {}_{}_{}".format(chip_id, channel_h, channel_v))
    
    def set_trx(self, direction):
        self.write_and_read("aimctl ticmd titan_w_trx_set {}_0_0_0".format(direction))          