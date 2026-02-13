from device.ats_aim import ats_aim

class ats_titan_v2(ats_aim):
    def __init__(self, port_name, baudrate = 115200, read_timeout = 120):
        super().__init__(port_name, baudrate, read_timeout)
        self._end_string = "ATK_DONE_OK"

    def pluto_rft_init(self):
        pass
        
    def set_lo(self, lo):
        lo = 5143750
        self.write_and_read("aimctl ticmd synth_w_8x_16x 0_1_{}".format(lo))

    def set_phase_beam(self, polvBeam, polhBeam, direction="tx"):
        return self.write_and_read("aimctl ticmd bfr_w_beam_sw_hv {}_{}".format(polvBeam, polhBeam))

    def set_direction(self, direction):
        assert direction in ["tx", "rx"]
        if direction == "tx":
            self.write_and_read("aimctl ticmd titan_w_trx_set 0_0_0_0")
        else:
            self.write_and_read("aimctl ticmd titan_w_trx_set 1_0_0_0")

    