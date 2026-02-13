from device.ats_udc import ats_udc


class ats_udc0508(ats_udc):
    def __init__(self, config):
        super().__init__(config)

    def config_udc_mode(self, mode = "inter"):
        pass

    def config_udc_lo(self, lo):
        self.write("udc_s_lo {}".format(lo))

    def config_udc_channel(self, direction = "tx1"):
        pass

    