from config.ats_config import ats_config


class ats_config_iris_pc(ats_config):

    def __init__(self):
        super().__init__()
        self._test_config = self._general_csv_reader("test_iris_pc.csv")
        self._sa_config = self._general_csv_reader("sa_iris_pc.csv")
        self._result_file_name = "result_iris_pc.csv"

    @property
    def test_type(self):
        return "iris_pc"
    
    @property
    def test_config(self):
        return self._test_config

    @property
    def sa_config(self):
        return self._sa_config