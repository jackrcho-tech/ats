import time
from device.ats_udc import ats_udc
from device.ats_gelato import ats_gelato
from device.ats_switch import ats_switch
from logic.ats_sync import ats_sync
from device.ats_switch import ats_switch

class gelato_core(object):
    def __init__(self):
        self._sync = ats_sync()
        self.action_initiate()
        self.status_gelato = False
        self.status_switch = False

        self.udc_port_name = "com"
        self.udc_baudrate = 38400
        self.udc_timeout = 2000.0
        self.udc = ats_udc(self.udc_port_name, self.udc_baudrate, self.udc_timeout)
        self.udc.open()
        self.gelato_port_name = "com"
        self.gelato = ats_gelato(self.gelato_port_name)
        self.switch = ats_switch("com")

        self.s_para = ""
        self.udc_trx_a_count = 0

        try:
            self.switch.open()
        except:
            print("exception error")

        self.run()

    def run(self):
        self.action_initiate()
        actions = [
            self.action_v_pol_tx_cal,
            self.action_h_pol_tx_cal,
            self.action_v_pol_rx_cal,
            self.action_h_pol_rx_cal
        ]
        
        for action in actions:
            action()

    def action_initiate(self):
        self.udc.phase_calibration_aim_initialization()
        self.gelato.phase_calibration_aim_initialization()

    def action_v_pol_tx_cal(self):
        start_time = time.time()
        self.switch.phase_calibration_v_pol_tx_cal()
        self.udc.phase_calibration_v_pol_tx_cal()
        self.gelato.phase_calibration_v_pol_tx_cal()
        end_time = time.time()
        udc_trx_a_time += end_time - start_time
        self.udc_trx_a_count += 1
        self.s_para = "S21"

    def action_h_pol_tx_cal(self):
        self.switch.phase_calibration_h_pol_tx_cal()
        self.gelato.phase_calibration_h_pol_tx_cal()
    
    def action_v_pol_rx_cal(self):
        start_time = time.time()
        self.switch.phase_calibration_v_pol_rx_cal()
        self.udc.phase_calibration_v_pol_rx_cal()
        self.gelato.phase_calibration_v_pol_rx_cal()
        end_time = time.time()
        udc_trx_a_time += end_time - start_time
        self.udc_trx_a_count += 1
        self.s_para = "S12"

    def action_h_pol_rx_cal(self):
        self.switch.phase_calibration_h_pol_rx_cal()
        self.gelato.phase_calibration_h_pol_rx_cal()

    def generate_csv():
        pass

