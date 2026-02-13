
from logic.ats_sequencer_udc import ats_sequencer_udc


# the_sequencer = ats_sequencer_udc([])

# the_sequencer.config_sync()

# the_sequencer.run_test("001", "002", "up")

import argparse

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    # parser.add_argument("cable_sg", help="cable id on SG side, e.g. '001'")
    # parser.add_argument("cable_sa", help="cable id on SA side, e.g. '002'")
    parser.add_argument("direction", help="up or down convert, e.g. 'tx' or 'rx'")
    parser.add_argument("sn", help="device sn")
    # parser.add_argument("mode", help="mode, input 0~3, none: 0, gps: 1, exter: 2, inter: 3")
    # parser.add_argument("channel", help="channel, input tx1~4 or rx1~4")
    args = parser.parse_args()
    the_sequencer = ats_sequencer_udc([])
    # the_sequencer.run_test(args.cable_sg, args.cable_sa, args.direction, args.mode, args.channel)
    the_sequencer.run_test(args.direction, args.sn)
