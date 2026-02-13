
from logic.ats_sequencer_udc_3748 import ats_sequencer_udc_3748

import argparse

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("channel", help="udc channel, e.g. 'tx1', 'rx1'")
    args = parser.parse_args()
    the_sequencer = ats_sequencer_udc_3748([])
    the_sequencer.cali_cable_loss(args.channel)
