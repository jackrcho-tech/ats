
from logic.ats_sequencer_udc_0508 import ats_sequencer_udc_0508

import argparse

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("direction", help="up or down convert, e.g. 'tx1' or 'rx1'")
    parser.add_argument("sn", help="device sn")
    args = parser.parse_args()
    the_sequencer = ats_sequencer_udc_0508([])
    the_sequencer.run_test(args.direction, args.sn)
