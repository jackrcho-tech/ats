import csv
import os
import platform
from tool.pather import pather


class ats_config(object):
    _instance = None
    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def _general_csv_reader(self, filename):
        csv_file = open(pather.gen_config_path(filename))
        csvreader = csv.reader(csv_file)
        csv_rows = []
        for row in csvreader:
            if len(row):
                csv_rows.append(row)

        rtn_list = []
        for row in range(1, len(csv_rows)):
            temp_dict = {}
            for column in range(0, len(csv_rows[0])):
                temp_dict[csv_rows[0][column]] = csv_rows[row][column]
            rtn_list.append(temp_dict)

        csv_file.close()

        return rtn_list

    def _2_dict_csv_reader(self, filename):
        csv_file = open(pather.gen_config_path(filename))
        csvreader = csv.reader(csv_file)
        csv_rows = []
        for row in csvreader:
            if len(row):
                csv_rows.append(row)

        rtn_dict = {}
        for row in range(1, len(csv_rows)):
            rtn_dict[csv_rows[row][0]] = {}
            for column in range(1, len(csv_rows[0])):
                rtn_dict[csv_rows[row][0]][csv_rows[0][column]] = csv_rows[row][column]

        csv_file.close()
        
        return rtn_dict


    def __init__(self):
        self._general_config = self._general_csv_reader("general.csv")
        

    def write_result(self, result_to_write):
        csv_path = pather.gen_config_path(self._result_file_name)
        csv_file = open(csv_path, "w")
        csvwriter = csv.writer(csv_file)
        row_to_write = ["test_item", "TS 38.141-1", "high_limit", "low_limit", "value", "unit", "result"]
        csvwriter.writerow(row_to_write)
        for k,v in result_to_write.items():
            row_to_write = []
            row_to_write.append(k)
            for k2,v2 in v.items():
                row_to_write.append(v2)
            csvwriter.writerow(row_to_write)

        csv_file.close()

    @property
    def general_config(self):
        return self._general_config
