from logic.aim_phase_calibration_core import aim_phase_calibration_core


class aim_phase_calibration_core_iris(aim_phase_calibration_core):
    def __init__(self):
        super().__init__()
        self.freq_list = ["28.0"]
        self.udc_lo = 24
