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
	response.close()
	time.sleep(10)

	url = "http://192.168.17.88/cgi-bin/control2.cgi?user=admin&passwd=admin&target=1&control=1"
	response = requests.get(url)
	write_csv_result([response.text])
	print(response.text)
	response.close()
	time.sleep(10)


# slide = None
# while True:
# 	try:
# 		slide = slide_module.ats_slide_m2()
# 	except:
# 		power_cycle()
# 	break
power_cycle()

# count = 0

# while True:
# 	slide = None
# 	try:
# 		slide = slide_module.ats_slide_m2()
# 		current_time = datetime.datetime.now()
# 		current_time = current_time.strftime("%Y_%m_%d_%H_%M_%S")
# 		print("count{}, {}".format(count, current_time))
# 		write_csv_result([count, current_time])
# 		for config in _action_config:
# 			slide.pmove([config["x"], config["y"]])
# 			time.sleep(0.3)
# 		slide.close_all()
# 		time.sleep(1)
# 		power_cycle()
# 		time.sleep(66)
# 		count += 1
# 	except Exception as e:
# 		write_csv_result([e])
# 		print("exception:{}".format(e))
# 		try:
# 			if slide is not None:
# 				write_csv_result(["slide.close_all()"])
# 				slide.close_all()
# 				del slide
# 		except Exception as e:
# 			write_csv_result(["slide.close_all() exception", e])
# 		try:
# 			power_cycle()
# 		except Exception as e:
# 			write_csv_result(["power_cycle() exception", e])


# # ==OK==
# from interface.slide_interface_wrapper import slide_interface_wrapper
# slide_ip = "192.168.1.55"
# serial = slide.ethcard_init_ip(slide_ip)
# slide.set_current_card(serial)
# slide.close_all()
# power_cycle()
# slide = slide_interface_wrapper()
# serial = slide.ethcard_init_ip(slide_ip)
# slide.set_current_card(serial)














