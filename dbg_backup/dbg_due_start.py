



import pyvisa
rm = pyvisa.ResourceManager()

# due = rm.open_resource("TCPIP::127.0.0.1::5060::SOCKET")
# due.set_write_termination("\n")
# due.set_read_termination("\n")

due = rm.open_resource("TCPIP::192.168.17.11::5060::SOCKET")


due.write_termination = "\n"
due.read_termination = "\n"


idn = due.query("*IDN?")
print("idn={}".format(idn))

scp = "C:\\Users\\ATS\\case1b\\case1b_FR2_200M_60K_TM31_phaseoff_40slots.scp"
orstx = "C:\\Users\\ATS\\case1b\\case1b_FR2_200M_60K_TM31_phaseoff_40slots_org.orstx"
module = "0"
pcap = "C:\\Users\\ATS\\case1b\\case1b_FR2_200M_60K_TM31_phaseoff_40slots_org.pcap"
rfra = "0"

due.query("ORAN:IMPOrt:WAVeform:CONFigure {},{};*OPC?".format(scp, orstx))
due.query("ORAN:REST:MODule{}:PCAP:LOAD {};*OPC?".format(module, pcap))
due.query("ORAN:REST:MODule{}:PLAYer:RFRAme {};*OPC?".format(module, rfra))
due.query("ORAN:REST:MODule{}:PLAYer:STARt;*OPC?".format(module))


