

from device.ats_cmw100 import ats_cmw100

cmw100 = ats_cmw100()
idn = cmw100.idn()
print(idn)

cmw100.gen_scen("R118, TX11")
cmw100.gen_conns("R118, OFF,OFF,OFF,OFF,OFF,OFF,OFF,OFF")
cmw100.gen_conn("R12,ON")
cmw100.gen_freq(3500)
cmw100.gen_level(-28)
cmw100.gen_bbmode("ARB")
cmw100.gen_sel_arb_file("@WAVEFORM\\3GPPDefault.wv")
cmw100.gen_stat("ON")

cmw100.meas_rf_enpower("-11")
cmw100.meas_rf_freq("3501")
cmw100.meas_rf_route("RF1C, RX1") #TBC
cmw100.meas_iqr_samples("1, 4000001")
cmw100.meas_iqr_file("@USERDATA\\iqrecorder\\IQSave_QQ.iqw")
cmw100.meas_iqr_filter_type("Bandpass")
cmw100.meas_iqr_filter_bw(160)
cmw100.meas_iqr_filter_ratio(1.0)
cmw100.meas_iqr_run()
import time
time.sleep(3)
cmw100.meas_iqr_stop()

    
