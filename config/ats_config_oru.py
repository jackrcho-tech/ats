from config.ats_config import ats_config


class ats_config_oru(ats_config):

    def __init__(self):
        super().__init__()
        self._test_config = self._general_csv_reader("test_oru.csv")
        self._oru_config = self._general_csv_reader("oru.csv")
        self._sa_config = self._general_csv_reader("sa.csv")
        self._specification_config = self._2_dict_csv_reader("specification_oru.csv")
        self._result_file_name = "result_oru.csv"

    @property
    def test_type(self):
        return "oru"

    @property
    def test_config(self):
        return self._test_config

    @property
    def sa_config(self):
        return self._sa_config

    @property
    def specification_config(self):
        return self._specification_config

    @property
    def oru_config(self):
        return self._oru_config
