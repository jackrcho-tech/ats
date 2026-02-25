# Aether 5G ATS SW

---
## 1. 環境需求
### 1.1 Python
- Python 3.11 is currently using and 
- Install related packages via pip
```bash
python pip install module
```
### 1.2 OS
- Performed and validated on Windows

---
## 2. SW Architecture Overview
![sw overview](image/sw_overview.png)

---
## 3. Main Applications
### 3.1 Pluto Phase Calibration
#### 3.1.1 How to Run
```bash
python ~/aether5g/pluto_pc_app.py
```
#### 3.1.2 Main Window
![pluto pc main window](image/pluto_pc.png)
#### 3.1.3 Supported DUT
- IRIS
- GELATO
- IRIS HOYA
- GELATO HOYA
#### 3.1.4 Reference Branch
dev_pluto

### 3.2 Pluto RF Performance Test
#### 3.2.1 How to Run
```bash
python ~/aether5g/pluto_rf_test.py
```
#### 3.2.2 Main Window
![pluto rft main window](image/pluto_rft.png)
#### 3.2.3 Supported DUT
- IRIS
- GELATO
#### 3.2.4 Reference Branch
dev_pluto

### 3.3 UDC Performance Test
#### 3.3.1 How to Run
```bash
python ~/aether5g/udc_performance_app.py
```
#### 3.3.2 Main Window
![udc performance main window](image/udc_performance.png)
#### 3.3.3 Supported DUT
- UDC 2430
- UDC 3748
#### 3.3.4 Reference Branch
dev_udc_performance_sg

### 3.4 UDC Performance Test NTN Version
#### 3.4.1 How to Run
```bash
python ~/aether5g/udc_performance_app_ntn.py
```
#### 3.4.2 Main Window
![udc performance ntn main window](image/udc_ntn_1.png)
#### 3.4.3 Supported DUT
- UDC NTN
#### 3.4.4 Reference Branch
- dev_udc_ntn

### 3.5 CATR RD Sample Report
#### 3.5.1 How to Run
```bash
python ~/aether5g/rd_report.py
```
#### 3.5.2 Main Window
![rd report main window](image/rd_report.png)
#### 3.5.3 Supported DUT
- NOVA
- GELATO HOYA (RX only)
#### 3.5.4 Reference Branch
dev_rd_report

## 4. ORU Regression (with DUE)

### 4.1 How to Run
#### 4.1.1 DUE (192.168.17.11)
Step 1. terminate “UXB Studio”.
Step 2. launch “Oran Studio Server”.
![OSS](image/regression_1.png)
Step 3. make sure indicators of “Rest Service”, “PTP” and “Link” are green.
![RS](image/regression_2.png)
#### 4.1.2 build server (192.168.17.18)
Step 1. (optional) edit configurations by cases. (refer to 4.4 for details)
Step 2: launch ORU regression application for SCS120.
#### 4.1.3
Run ORU regression program (SCS60):
```bash
python ~/aether5g/ats_main_oru_regression.py
```
Run ORU regression program (SCS120):
```bash
python ~/aether5g/ats_main_oru_regression_scs120.py
```
### 4.2 Check Results
#### logs
Sequence log records details, step by step actions, for development and debug;
meanwhile CSV summarize testing items in pass/fail.
![logs](image/regression_3.png)
![logs](image/regression_4.png)
![logs](image/regression_5.png)
#### console
Application will display all testing items result while it’s ended.
![console](image/regression_6.png)
### 4.3 Interrupt
“Ctrl + c” in case we need to terminate application while running.
### 4.4 Frequently Used Configurations (in json)
There are many parameters listing in /config/oru_regression_config_scs120.json. Here we demonstrate some frequently used parameters.
#### 4.4.1 SW
![sw](image/regression_7.png)
##### log_enabled
“sequence log” , including running details. But will increase time
consumption. (test summary CSV will always be generated, not related to this
config)
##### loop
in case we need ro perform stress test.
#### 4.4.2 ORU
![oru](image/regression_8.png)
##### system_setup_enabled
change system images, reboot and assign needed files including XML, ru_ctr, rpu0_cufw, memread and library files.
##### system_setup_enabled_minor
except for system images and reboot, the same as “system_setup_enabled”.
#### 4.4.2 DUE
![due](image/regression_9.png)
##### system_setup_enabled
restart “REST Service” of Oran Studio Server.
#### 4.4.2 Testing Items
![ti](image/regression_10.png)
##### due_scp/orstx/pcap
specify the waveform and pcap files full path.
### 4.5 Reference Branch
dev_oru_regression_mb