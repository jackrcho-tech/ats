from config.ats_config_oru import ats_config_oru


class ats_config_oru_fr2(ats_config_oru):

    def __init__(self):
        super().__init__()
        self._test_config = self._general_csv_reader("test_oru_fr2.csv")
        self._result_file_name = "result_oru_fr2.csv"