from config.ats_config import ats_config

class ats_config_pluto(ats_config):

    def __init__(self):
        super().__init__()
        self._test_config = self._general_csv_reader("test_pluto.csv")
        self._result_file_name = "result_pluto.csv"

    @property
    def test_type(self):
        return "pluto"

    @property
    def test_config(self):
        return self._test_config
