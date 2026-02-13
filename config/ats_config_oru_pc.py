import csv
from config.ats_config_oru import ats_config_oru


class ats_config_oru_pc(ats_config_oru):

    def __init__(self):
        super().__init__()
        self._test_config = self._general_csv_reader("test_oru_pc.csv")
        self._result_file_name = "result_oru_pc.csv"

    def write_result(self, result_to_write):
        csv_path = self._csv_path + self._result_file_name
        csv_file = open(csv_path, "w")
        csvwriter = csv.writer(csv_file)
        row_to_write = ["test_item", "EVM", "Power"]
        csvwriter.writerow(row_to_write)
        for k,v in result_to_write.items():
            row_to_write = []
            row_to_write.append(k)
            for k2,v2 in v.items():
                row_to_write.append(v2)
            if len(row_to_write):
                csvwriter.writerow(row_to_write)

        csv_file.close()