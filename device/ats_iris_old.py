from device.ats_aim import ats_aim


class ats_iris_old(ats_aim):
    def __init__(self, port_name, baudrate = 230400, read_timeout = 120):
        super().__init__(port_name, baudrate, read_timeout)
        self._end_string = "ok" + self._terminated_character

    def _gain_compensation(self):
        return self.write_and_read("tt_s_atc_on")
        
    def _set_tx(self):
        return self.write_and_read("tt_s_if_tx")

    def _phase_beam_mode(self):
        return self.write_and_read("tt_s_txfbs_on")

    def set_phase_beam(self, polhFreq, polhBeam, polvFreq, polvBeam):
        command = "tt_w_txfbs_beam_" + str(polhFreq) + "_" + str(polhBeam) + "_" + str(polvFreq) + "_" + str(polvBeam)
        return self.write_and_read(command)
    
    def set_fw_mode(self):
        print("\n[IRIS]: tt_w_mb_mode_2\n")
        return self.write_and_read("tt_w_mb_mode_2")
    
    def set_hs_mode(self, pol, hs):
        if pol == "v":
            _pol = "18"
        if pol == "h":
            _pol = "19"
        if hs == "low":
            _hs = "0"
        if hs == "high":
            _hs = "1"
        command = "tt_w_imixer_{}_{}_234_234".format(_pol, _hs)
        return self.write_and_read(command)

    def initialize(self):
        self.write_and_read("tt_w_mb_mode_2")
        self.write_and_read("tt_w_lo_6")
        self.write_and_read("tt_w_mixeriq_18_0_234_234")
        self.write_and_read("tt_w_mixeriq_19_0_234_234")
        self.write_and_read("tt_s_if_tx")
        self.write_and_read("tt_s_atc_on")
        self.write_and_read("tt_s_txfbs_on")
 
    def save_fbs(self):
        command = "aim_s_fbs_freq_list"
        rtn = self.write_and_read(command)
        return rtn.split("\r\nok")[0]
