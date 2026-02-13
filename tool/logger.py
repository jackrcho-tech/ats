import csv
import os
import datetime
import sys
import os
from tool.pather import pather
import pandas as pd
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
from openpyxl.styles import Alignment
import openpyxl
import threading
import time
import queue

class Logger:
    _instance = None
    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance.enable_seq = False
            cls._instance.sys_log_path = pather.gen_log_path("log_sequence.log")
            cls._instance.seq_msg_queue = queue.Queue()
            cls._instance.stop_thread_event = threading.Event()
            cls._instance.thread_seq = threading.Thread(target=cls._instance.thread_seq_writing_worker)
            cls._instance.thread_seq.start()
        return cls._instance

    # def __init__(self):
    #     self.sys_log_path = pather.gen_log_path("log_sequence.log")

    def thread_seq_writing_worker(self):
        with open(self.sys_log_path, 'a') as file:
            while self.stop_thread_event.is_set() is False:
                try:
                    msg = self.seq_msg_queue.get(timeout=0.1)
                    file.write(msg)
                    file.flush()
                except queue.Empty:
                    continue

    def seq_close(self):
        self.stop_thread_event.set()
        self.thread_seq.join()

    def seq(self, message, category=""):
        if self.enable_seq is False:
            return
        current_time = datetime.datetime.now()
        current_time = current_time.strftime("%Y_%m_%d_%H_%M_%S.%f")
        message = current_time + "\t\t" + message + '\n'
        self.seq_msg_queue.put(message)
        # with open(self.sys_log_path, 'a') as file:
        #     file.write(message)

    def csv(self, title, csv_time, csv_lines, the_mode="w"):
        if the_mode == "w":
            csv_path = pather.gen_log_path(title + "_" + csv_time + ".csv")
        elif the_mode == "a":
            csv_path = pather.gen_log_path(title + ".csv")
        with open(csv_path, mode=the_mode, newline='') as csv_file:
            csv_writer = csv.writer(csv_file)
            csv_writer.writerows(csv_lines)

    def xlsx_read_sheet(self, file_path, sheet_name):
        return pd.read_excel(file_path, sheet_name=sheet_name)

    def xlsx_update_row(self, df, channel, lo, rf, dict_data):
        # print("xlsx_update_row channel={}, lo={}, rf={}, dict_data={}, df={}".format(channel, lo, rf, dict_data, df))
        rows = df[
            (pd.to_numeric(df["Channel"], errors="coerce") == int(channel)) &
            (pd.to_numeric(df["LO (GHz)"], errors="coerce") == float(lo)) &
            (pd.to_numeric(df["RF (GHz)"], errors="coerce") == float(rf))
        ]

        if rows.empty:
            raise ValueError("not found Channel={}, LO={}, RF={}".format(channel, lo, rf))

        row_index = rows.index[0]
        for col_name, value in dict_data.items():
            df.at[row_index, col_name] = value

        return df

    def xlsx_write_sheet(self, file_path, df, sheet_name):
        # print("xlsx_write_sheet sheet_name={}, df={}".format(sheet_name, df))
        df = df.reset_index(drop=True)
        if os.path.exists(file_path):
            with pd.ExcelWriter(
                file_path,
                mode="a",
                engine="openpyxl",
                if_sheet_exists="replace"
            ) as writer:
                df.to_excel(writer, index=False, sheet_name=sheet_name)
        else:
            with pd.ExcelWriter(
                file_path,
                mode="w",
                engine="openpyxl",
            ) as writer:
                df.to_excel(writer, index=False, sheet_name=sheet_name)

        self.xlsx_auto_fit(file_path, sheet_name)

        return file_path

    def xlsx_auto_fit(self, file_path, sheet_name, scale=200):
        wb = load_workbook(file_path)
        ws = wb[sheet_name]
        
        for i, col in enumerate(ws.columns, 1):
            max_length = 0
            for cell in col:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            ws.column_dimensions[get_column_letter(i)].width = max_length + 2

        ws.sheet_view.zoomScale = scale

        wb.save(file_path)

    def xlsx_merge_row(self, file_path, sheet_name, start_row, start_column, row_len, column_len):
        wb = load_workbook(file_path)
        ws = wb[sheet_name]
        end_row = start_row + row_len - 1
        end_column = start_column + column_len - 1
        ws.merge_cells(start_row=start_row, start_column=start_column, end_row=end_row, end_column=end_column)
        wb.save(file_path)

    def xlsx(self, title, xlsx_time, data_frame, sheet_name="Sheet1", type="7"):
        file_path = pather.gen_log_path(title + "_" + xlsx_time + ".xlsx")
        data_frame.to_excel(file_path, index=False, header=False, sheet_name=sheet_name)
        wb = load_workbook(file_path)
        ws = wb.active
        for column in ws.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if cell.value is not None:
                        max_length = max(max_length, len(str(cell.value)))
                except:
                    print("exception")
            adjusted_width = (max_length + 2)
            ws.column_dimensions[column_letter].width = adjusted_width
        if type == "7":
            for i in range(1, 33, 4):
                start_col = openpyxl.utils.get_column_letter(i)
                end_col = openpyxl.utils.get_column_letter(i + 3)
                ws.merge_cells(f"{start_col}1:{end_col}1")
        wb.save(file_path)

    def xlsx_general(self, title, xlsx_time, data_frame, sheet_name="Sheet1"):
        file_path = pather.gen_log_path(title + "_" + xlsx_time + ".xlsx")
        file_exists = os.path.exists(file_path)

        if file_exists:
            writer = pd.ExcelWriter(
                file_path,
                engine="openpyxl",
                mode="a",
                if_sheet_exists="replace"
            )
        else:
            writer = pd.ExcelWriter(
                file_path,
                engine="openpyxl",
                mode="w"
            )

        with writer:
            data_frame.to_excel(
                writer,
                index=False,
                header=False,
                sheet_name=sheet_name
            )

        wb = load_workbook(file_path)
        ws = wb[sheet_name]

        for column in ws.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                if cell.value is not None:
                    max_length = max(max_length, len(str(cell.value)))
            ws.column_dimensions[column_letter].width = max_length + 2
        wb.save(file_path)

    @property
    def enable_seq(self):
        # print("get enable_seq: {}".format(self._enable_seq))
        return self._enable_seq

    @enable_seq.setter
    def enable_seq(self, value):
        # print("set enable_seq: {}".format(value))
        self._enable_seq = value

    def print(self, message, category="INFO"):
        current_time = datetime.datetime.now()
        time_string = current_time.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        print("{}\t\t[{}] {}".format(time_string, category, message))
        self.seq("[{}] {}".format(category, message))

logger = Logger()



