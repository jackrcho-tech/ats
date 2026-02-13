# from device.ats_slide_m2 import ats_slide_m2
import device.ats_slide_m2 as slide_module

import datetime
import time
import requests
import csv
import os

_action_config = [{"x": 0, "y": 30},
                  {"x": -30, "y": 0},
                  {"x": 0, "y": -30},
                  {"x": 30, "y": 0},
                  {"x": 0, "y": 0}]


py_path = os.path.dirname(os.path.realpath(__file__))
py_path = py_path + "\\"
csv_path = py_path + "loop_record.csv"

def write_csv_result(content):
	global csv_path
	with open(csv_path, mode='a', newline='') as csv_file:
		csv_writer = csv.writer(csv_file)
		csv_writer.writerow(content)

def power_cycle():
	url = "http://192.168.17.88/cgi-bin/control2.cgi?user=admin&passwd=admin&target=1&control=0"
	response = requests.get(url)
	write_csv_result([response.text])
	print(response.text)
	time.sleep(10)

	url = "http://192.168.17.88/cgi-bin/control2.cgi?user=admin&passwd=admin&target=1&control=1"
	response = requests.get(url)
	write_csv_result([response.text])
	print(response.text)
	time.sleep(10)

slide = slide_module.ats_slide_m2()
slide.close()












