import time
from device.ats_m9384b import ats_m9384b
from device.ats_n9021b import ats_n9021b
from device.ats_udc import ats_udc


import pyvisa
rm = pyvisa.ResourceManager()
list_resource = rm.list_resources()
instu_name_m9384b = "M9384B"
instu_name_n9021b = "N9021B"
for resource in list_resource:
    instru = rm.open_resource(resource)
    idn = instru.query("*IDN?")
    print("idn={}".format(idn))
    if instu_name_m9384b in idn:
        sg = instru
    elif instu_name_n9021b in idn:
        sa = instru

idn = sg.query("*IDN?")
print("sg idn={}".format(idn))
idn = sa.query("*IDN?")
print("sa idn={}".format(idn))



def write_result(result_to_write, cable_id):
    py_path = os.path.dirname(os.path.realpath(__file__))
    csv_path = py_path + "\\"
    csv_path = self._csv_path + "cable_loss_" + cable_id + ".csv"
    csv_file = open(csv_path, "w")
    csvwriter = csv.writer(csv_file)
    
    row_to_write = ["freq", "loss"]
    csvwriter.writerow(row_to_write)
    for k,v in result_to_write.items():
        row_to_write = []
        row_to_write.append(k)
        row_to_write.append(v)
        csvwriter.writerow(row_to_write)
    csv_file.close()

# Calibrate in/out cable loss at IF and RF
# Loop to produce a freq/loss table

# unit MHz
if_start = 4000
if_end = 6000 + 1 # for range end
if_step = 100
if_range = range(if_start, if_end, if_step)

rf_start = 22000
rf_end = 26000 + 1 # for range end
rf_step = 100
rf_range = range(rf_start, rf_end, rf_step)

freq_loss = {}

sg.write("SYST:PRES")
sg.write("RF1:POW:AMPL 0dBm")
sg.write("RF1:OUTP:STAT ON")

sa.write("SYST:PRES")
sa.write("DISP:WIND:TRAC:Y:RLEV 10")
sa.write("FREQ:SPAN 1MHZ")

interval = 0.5

for freq in if_range:
    sg.write("RF1:FREQ:CW {}MHZ".format(freq))
    sa.write("CCAR:REF {}MHZ".format(freq))
    time.sleep(interval)
    sa.write("CALC:MARK:MAX")
    result = sa.query("CALC:MARK:Y?")
    print("if_freq {} result={}".format(freq, result))
    freq_loss[str(freq)] = str(float(result))

for freq in rf_range:
    sg.write("RF1:FREQ:CW {}MHZ".format(freq))
    sa.write("CCAR:REF {}MHZ".format(freq))
    time.sleep(interval)
    sa.write("CALC:MARK:MAX")
    result = sa.query("CALC:MARK:Y?")
    print("rf_freq {} result={}".format(freq, result))
    freq_loss[str(freq)] = str(float(result))

write_result(freq_loss, "001")




# Set 5G waveform
# 1. FR2 TM3.1a
# 2. Bandwidth
# 3. Modulation (auto 256QAM)
# 4. w/o freq. comp. (turn off)
# 5. Link SA

# 0
sg.write("SYSTem:PRESet")
sg.write("RF1:FREQuency:CW 28GHZ")
sg.write("RF1:POWer:AMPLitude -10dBm")
sg.write("SIGNal1:MODE NR")
sg.write("SIGNal1:NR5G:CCARrier:BWIDth FR2BW100M")
sg.write("SIGNal1:NR5G:CCARrier:SNUMerology MU3")
sg.write("SIGNal1:NR5G:CCARrier:DLINk:SSBLock:LMAX 64")
sg.write("SIGNal1:NR5G:CCARrier:DLINk:SSBLock:ACTive:INDices '0:7'")
sg.write("SIGNal1:NR5G:CCARrier:DLINk:SCH0:MCS 20")
sg.write("SIGNal1:NR5G:CCARrier:DLINk:SCH0:MCS:TABLe TABL52")
sg.write("SIGNal1:NR5G:WAVeform:GENerate")
sg.write("SIGNal1:NR5G:TRIGger:SYNC:MARKer M2")
sg.write("SIGNal1 ON")
sg.write("RF1:OUTPut ON")

# 1
sg.write("SYST:PRES")
sg.write("RF1:FREQ:CW 4GHZ")
sg.write("RF1:POW:AMPL -30dBm")
sg.write("SIGN:MODE NR")
sg.write("SIGN:NR5G:CCAR:CONF:DTM FR2BW100M")
sg.write("SIGN:NR5G:CCAR:SNUM MU3")
sg.write("SIGN:NR5G:CCAR:DLIN:SSBL:LMAX 64")
sg.write("SIGN:NR5G:CCAR:DLIN:SSBL:ACT:IND 0:7")
sg.write("SIGN:NR5G:CCAR:DLIN:SCH0:MCS 20")
sg.write("SIGN:NR5G:CCAR:DLIN:SCH0:MCS:TABL TABL52")
sg.write("SIGN:NR5G:WAV:GEN")
sg.write("SIGN:NR5G:TRIG:SYNC:MARK M2")
sg.write("SIGN ON")
sg.write("RF1:OUTP ON")


sg.query("SIGN:MODE?")
sg.query("SIGN:NR5G:CCAR:BWID?")
sg.write("SIGN:NR5G:CCAR:PRES:DTMFR2BW100M")

sg.write("SIGN:NR5G:CCAR:CONF:DTM FR2BW100M")
sg.write("SIGN:NR5G:CCAR:CONF:FFIL FR2BW100M")

sg.write("SIGN:NR5G:CCAR:CONF:DTM 'Bandwidth: FR2BW100M'")
sg.write("SIGN:NR5G:CCAR:CONF:DTM 'Bandwidth: FR1BW90M, Numerology: MU1, DuplexType: TDD, TestModel: FR1TM12, PhaseCompensation:AUTO, PayloadData: PN23'")
sg.write("SIGN:NR5G:CCAR:CONF:DTM Bandwidth:FR1BW90M Numerology:MU1 DuplexType:TDD TestModel:FR1TM12 PhaseCompensation:AUTO PayloadData:PN23")

sg.write("SIGN:NR5G:CCAR:PRES:DTMFR2BW100M,MU3,TDD,FR2TM31A,OFF")
sg.write("SIGN:NR5G:CCAR:PRES:DTMFR2BW100M")

sg.write("SYST:PRES")
sg.write("SIGN:MODE NR")
sg.write("SIGN:NR5G:CCAR:CONF:DTM Bandwidth:FR2BW100M Numerology:MU2 DuplexType:TDD TestModel:FR1TM31A PhaseCompensation:OFF PayloadData:PN23")
sg.write("SIGN:NR5G:CCAR:CONF:DTM Bandwidth:FR2BW100M")

sg.write("SIGN:NR5G:CCAR:PRES:DTM FR1BW60M,MU1,TDD,FR1TM11")
sg.write("SIGN:NR5G:CCAR:PRES:DTM FR2BW100M,MU2,TDD,FR2TM31A,OFF")


# 2
sg.write("SIGN1:NR5G:CCAR:CONF:DTM FR2TM31A")
sg.write("SIGN:NR5G:CCAR:BWID FR2BW100M")

sg.write("SIGN:NR5G:CCAR:CONF:COMM QAM256")
sg.write("SIGN:NR5G:CCAR:PHAS:COMP OFF")
sg.write("SIGN:NR5G:WAV:GEN")
sg.write("SIGN ON")
sg.write("RF1:OUTP ON")


generate
enable
config analyzer

# UDC
# 1. Set ref clock (lock confirm)(input)
# udc_w_ckg-ref-mode [mode](0/1gps/2exter/3inter)
# 2. Set LO
# udc_s_lo [freq](23) (input)
# SG2-6
# UDC LO 22-26
# step input [] step/fixed all
# h limit 30
# l limit 24
# 3. Set Ch and T/Rx
# udc_s_tx 1/2/3/4
# udc_s_rx 1/2/3/4


import serial
serial_port = serial.Serial("/dev/tty.usbserial-AQ049RBD", 230400, timeout=3)
serial_port.write("udc_w_ckg-ref-mode 3\r\n".encode())
serial_port.write("udc_s_lo 23\r\n".encode())
serial_port.write("udc_s_tx 1\r\n".encode())

reading_line = serial_port.readline().decode()

config = {}
config["port_name"] = "/dev/tty.usbserial-A10M4D0S"
config["baudrate"] = 230400
config["read_timeout"] = 3
udc = ats_udc(config)
udc.write("udc_r_help")
reading_lines = udc.read()
print("reading_lines={}".format(reading_lines))
udc = ats_udc()
udc.write("udc_w_ckg-ref-mode 3")
reading_lines = udc.read()
print("reading_lines={}".format(reading_lines))
udc.write("udc_s_lo 23")
reading_lines = udc.read()
print("reading_lines={}".format(reading_lines))
udc.write("udc_s_tx 1")
reading_lines = udc.read()
print("reading_lines={}".format(reading_lines))

# SG
# 1. Set frequency
# high 2-6
# low 24-30
# 2. Power w/ loss (calibrated) (user input)
4
-30, (-1.26)
=> -28.74
sg.write("RF1:FREQ:CW 4GHZ")
sg.write("RF1:POW:AMPL -28.74dBm")
sg.write("RF1:OUTP:STAT ON")


# SA
# 1. Set frequency
# 2. Optimize EVM
# 3. Got EVM and power
# no peak
# choose average
# 4. Calculate gain(delta)

4+23
sa.write("CCAR:REF 27GHZ")
loss

sa.write("EVM:OPT")
sa.query("FETC:EVM?")
-18

power(active)-18
-18--28=10(gain, dB)
EVM(RMS)
