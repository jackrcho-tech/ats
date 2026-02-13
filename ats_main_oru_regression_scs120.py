from logic.ats_sequencer_oru_regression import ats_sequencer_oru_regression
import signal
import sys
from tool.pather import pather
from tool.jsoner import jsoner

regression = None

signal_received = False


def signal_handler(signal, frame):
    print("Received ctrl+c, terminating...")
    regression.stop()
    signal_received = True
    print("Received ctrl+c, terminated")
    sys.exit(0)

signal.signal(signal.SIGINT, signal_handler)

config_path = pather.gen_config_path("oru_regression_config_scs120.json")

jsoner = jsoner()
config = jsoner.read_json_file(config_path)



# while signal_received is False:
testing_count = config["sw"]["loop"]
for i in range(testing_count):
    if signal_received == True:
        break
    print("ROUND {}".format(i))
    if i > 0:
        config["oru"]["system_setup_enabled"] = "false"
        config["oru"]["system_setup_enabled_minor"] = "false"
    regression = ats_sequencer_oru_regression(config)
    if signal_received == True:
        break
    regression.run()
    if signal_received == True:
        break



















