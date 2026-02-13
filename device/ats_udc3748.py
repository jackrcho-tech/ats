from device.ats_udc import ats_udc

UDC_CHANNEL = {"tx1": "udc_s_ch 1 tx",
               "tx2": "udc_s_ch 2 tx",
               "tx3": "udc_s_ch 3 tx",
               "tx4": "udc_s_ch 4 tx",
               "rx1": "udc_s_ch 1 rx",
               "rx2": "udc_s_ch 2 rx",
               "rx3": "udc_s_ch 3 rx",
               "rx4": "udc_s_ch 4 rx",
               "rx2tx1": ["udc_s_ch 2 rx", "udc_s_ch 1 tx"],
               "rx3tx4": ["udc_s_ch 3 rx", "udc_s_ch 4 tx"]}

UDC_MODE = { "none": 0,
             "gps": 1,
             "exter": 2,
             "inter": 3}


class ats_udc3748(ats_udc):
    def __init__(self, config):
        super().__init__(config)

    def config_udc_mode(self, mode = "inter"):
        mode = UDC_MODE[mode]
        self.write("udc_w_ckg-ref-mode {}".format(mode))

    def config_udc_lo(self, lo):
        self.write("udc_s_lo {}".format(lo))

    def config_udc_channel(self, direction = "tx1"):
        for k, v in UDC_CHANNEL.items():
            if direction == k:
                channel = v
                break
        if isinstance(channel, list) is True:
            for sub_channel in channel:
                self.write(sub_channel)
        else:
            self.write(channel)