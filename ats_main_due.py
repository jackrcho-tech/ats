



import pyvisa
rm = pyvisa.ResourceManager()
due = rm.open_resource("TCPIP::192.168.99.10::5060::SOCKET")
idn = due.query("*IDN?")
print("idn={}".format(idn))







# from logic.ats_sequencer_due import ats_sequencer_due

# import argparse

# if __name__ == "__main__":
#     parser = argparse.ArgumentParser()
#     the_sequencer = ats_sequencer_due([])
#     the_sequencer.run_demo()
