import csv
from config.ats_config_oru import ats_config_oru


class ats_config_udc_performance(ats_config_oru):

    def __init__(self):
        super().__init__()
        self._test_config = self._general_csv_reader("test_udc_performance.csv")
        self._oru_config = self._general_csv_reader("oru_udc_performance.csv")
