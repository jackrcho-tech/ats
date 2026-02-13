



import pyvisa
rm=pyvisa.ResourceManager()
vse=rm.open_resource("TCPIP::127.0.0.1::hislip8::INSTR")
vse.write("DEV:DEL:ALL")
vse.write("*RST")
vse.query("*OPC?")
vse.write("SYST:DISP:UPD ON")
vse.write("INST NR5G")
vse.write("MMEM:LOAD:TMOD:CC1 'NR-FR2-TM3_1a__TDD_100MHz_120kHz'")
vse.write("CONF:UL:CC1:PLC:CID 1")
vse.write("CONF:UL:CC1:RFUC:STAT OFF")
vse.write("INST:BLOC:CHAN:FILE:IQW 'C:\\temp\\IQSave.iqw',98.304MHz, 122.88MHz,IQIQ;*OPC?")
vse.write("INIT:CONT OFF")
vse.write("INIT:IMM;*WAI")
vse.query("SYST:ERR?")
vse.query("FETC:SUMM:FERR?")
vse.query("FETC:SUMM:POW?")






from device.ats_cmw100 import ats_cmw100

cmw100 = ats_cmw100()
idn = cmw100.idn()
print(idn)






cmw100.write("CONFigure:GPRF:MEAS:IQRecorder:IQFile '@USERDATA\\iqrecorder\\IQSave_1.iqw'")
# cmw100.write("CONFigure:GPRF:MEAS:IQRecorder:WTFile ON")

cmw100.write("INITiate:GPRF:MEAS:IQRecorder")
# cmw100.write("FORMAT:BASE:DATA REAL, 32")
# result = cmw100.query("FETCh:GPRF:MEAS:IQRecorder?")
# print("result={}".format(result))
# cmw100.write("FORMAT:BASE:DATA ASCII")



# Performing a Measurement
# // *************************************************************************
# // Query the sampling rate.
# // Start a measurement and return the results in ASCII format.
# // *************************************************************************
# FETCh:GPRF:MEAS:IQRecorder:SRATe?
# READ:GPRF:MEAS:IQRecorder?

# // *************************************************************************
# // Query the reliability indicator.
# // *************************************************************************
# FETCh:GPRF:MEAS:IQRecorder:RELiability?

# // *************************************************************************
# // Select a file for storing I/Q data. Use memory and file for storage.
# // *************************************************************************
# CONFigure:GPRF:MEAS:IQRecorder:IQFile '@USERDATA\iqrecorder\IQSave_1.iqw'
# CONFigure:GPRF:MEAS:IQRecorder:WTFile ON

# // *************************************************************************
# // Restart the measurement. Retrieve the results in REAL (binary) format.
# // *************************************************************************
# INITiate:GPRF:MEAS:IQRecorder
# FORMAT:BASE:DATA REAL, 32
# FETCh:GPRF:MEAS:IQRecorder?
# FORMAT:BASE:DATA ASCII