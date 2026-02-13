


import pyvisa
rm = pyvisa.ResourceManager()

sa = rm.open_resource("TCPIP0::192.168.17.68::INSTR", timeout=30000)
idn = sa.query("*IDN?")
print("idn={}".format(idn))

path = "D:/ORU_ATS/case1b_64QAM_40slots_20231121.screen"
sa.query("MMEM:LOAD:SCON '{}';*OPC?".format(path))

# sa.query("EVM:OPT;*OPC?")
result_evm = sa.query("FETC:EVM?")
result_evm = result_evm.strip()
list_evm = result_evm.split(",")
print("EVM (RMS)={}, Channel Power (Total)={}".format((float)(list_evm[1]), (float)(list_evm[0])))


sa.close()