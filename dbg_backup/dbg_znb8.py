from device.ats_znb8 import ats_znb8

sPara = "S21"
znb8 = ats_znb8()
phase = znb8.measure(sPara)
amplitude = znb8.measure(sPara)
print("phase = {}\namplitude = {}\n".format(phase, amplitude))
znb8.teardown()