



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

scp = "C:\\Users\\andrew\\2022_0804\\case1b_FR2_200M_60K_TM31_phaseoff_40slots.scp"
orstx = "C:\\Users\\andrew\\2022_0804\\case1b_FR2_200M_60K_TM31_phaseoff_40slots.orstx"
module = "0"
pcap = "C:\\Users\\andrew\\2022_0804\\case1b_FR2_200M_60K_TM31_phaseoff_40slots.pcap"
rfra = "1"

due.write("ORAN:IMPOrt:WAVeform:CONFigure '{}','{}'".format(scp, orstx))
due.write("ORAN:REST:MODule{}:PCAP:LOAD '{}'".format(module, pcap))
due.write("ORAN:REST:MODule{}:PLAYer:RFRAme {}".format(module, rfra))
due.write("ORAN:REST:MODule{}:PLAYer:STARt".format(module))

