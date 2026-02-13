

import os
import math
import time
import scipy.io
import numpy as np
import threading
import interface.iio_interface as iioi


from logic.ats_sequencer import ats_sequencer
from config.ats_config_oru import ats_config_oru
from config.ats_config_udc import ats_config_udc


# the_config = ats_config_oru()
# the_sequencer = ats_sequencer(the_config)
# the_sequencer.run_test_dummy_oru()


# print("\ngeneral:")
# print(the_config.general_config)




import csv


with open("/Users/yofan/Downloads/ats_udc_up_result.csv", newline='') as in_file:
    with open("/Users/yofan/Downloads/ats_udc_tx1_up_result.csv", 'w', newline='') as out_file:
        writer = csv.writer(out_file)
        for row in csv.reader(in_file):
            if row:
                writer.writerow(row)