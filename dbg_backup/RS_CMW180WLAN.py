import threading
import pyvisa
import random
import time
 

import os
import sys
import numpy
import array
import csv
#import file
import json
import math

rm = pyvisa.ResourceManager()
rm.list_resources()
#('ASRL1::INSTR', 'ASRL2::INSTR', 'GPIB0::12::INSTR')
#instrumentVSA = rm.open_resource('TCPIP::127.0.0.1::hislip0::INSTR')
instrumentVSA = rm.open_resource('TCPIP::192.168.1.199::hislip0::INSTR')
'''
print(instrumentVSA)
print(rm)
'''
instrumentVSA.write('*RST') 
time.sleep(0.5)
instrumentVSA.write('*CLS') 
time.sleep(0.2)
#instrumentVSA.timeout=  5 
bufferin = instrumentVSA.query("*IDN?").split(',')
print(bufferin[1])
 
PwrArray = [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,
			0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,
			0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,
			0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,
			0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,
			0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,
			0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,
			0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,
   			0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,
			0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,
			0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,
			0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,
			0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,
			0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0]

#H/M/L channel
Channel = [4400000000,4400000000,4400000000]
'''
Channel = [2400000000, 
           5180000000, 
           6500000000,
           7500000000]

Channel = [700000000, 800000000, 900000000, 1000000000, 1100000000, 1200000000, 1300000000, 1400000000, 1500000000, 1600000000, 1700000000, 
1800000000, 1900000000, 2000000000, 2100000000, 2200000000, 2300000000, 2400000000, 2500000000, 2600000000, 2700000000, 
2800000000, 2900000000, 3000000000, 3100000000, 3200000000, 3300000000, 3400000000, 3500000000, 3600000000, 3700000000, 
3800000000, 3900000000, 4000000000, 4100000000, 4200000000, 4300000000, 4400000000, 4500000000, 4600000000, 4700000000, 
4800000000, 4900000000, 5000000000, 5100000000, 5200000000, 5300000000, 5400000000, 5500000000, 5600000000, 5700000000, 
5800000000, 5900000000]


Channel = [ 1000000000, 1100000000, 1200000000, 1300000000, 1400000000, 1500000000, 1600000000, 1700000000, 
1800000000, 1900000000, 2000000000, 2100000000, 2200000000, 2300000000, 2400000000, 2500000000, 2600000000, 2700000000, 
2800000000, 2900000000, 3000000000, 3100000000, 3200000000, 3300000000, 3400000000, 3500000000, 3600000000, 3700000000, 
3800000000, 3900000000, 4000000000, 4100000000, 4200000000, 4300000000, 4400000000, 4500000000, 4600000000, 4700000000, 
4800000000, 4900000000, 5000000000, 5100000000, 5200000000, 5300000000, 5400000000, 5500000000, 5600000000, 5700000000, 
5800000000, 5900000000]
'''

AttCableloss = 0	# Cable loss
PwrLevel =-19	#Instrument target power  
#VSG_RFPort = 1.3
VSA_RFPort = 1.5
Attenuator= 0
#Filepath  =log file
ti = time.localtime()
path = os.getcwd()
LogfilePath= path+'\\log'
print ('LogfilePath='+str(LogfilePath))
if not os.path.exists(LogfilePath):
    os.makedirs(LogfilePath)
    time.sleep(0.3)

tempstr ='BW160M'

filename = path+'log\\'+bufferin[1]+'_'+str(ti.tm_year)+str(ti.tm_mon)+str(ti.tm_mday)+str(ti.tm_hour)+str(ti.tm_min)+str(ti.tm_sec)+'_'+str(Attenuator)+'.'
print ('filename='+str(filename))

statistic_file = open(filename,'a')
statistic_file.write(str(ti.tm_year)+'.'+str(ti.tm_mon)+'.'+str(ti.tm_mday)+' '+str(ti.tm_hour)+':'+str(ti.tm_min)+':'+str(ti.tm_sec)+'\n')
statistic_file.write('=========================================================\n')
#instrumentVSA.query('SYST:PRE:ALL;*OPC?')
instrumentVSA.query('SYST:RES \'GPRF Meas\';*OPC?')
instrumentVSA.query('SYST:RES \'WLAN Meas\';*OPC?')
#VSG_RFPort = 1.3
instrumentVSA.write('ROUTe:GPRF:GEN:SPATh \'RF1.1-RF1.8\'')
instrumentVSA.write('CONF:GPRF:GEN:SPAT:USAG ON,OFF,OFF,OFF,OFF,OFF,OFF,OFF')
#VSA_RFPort = 1.8
instrumentVSA.write('ROUT:WLAN:MEAS:SPATh \'RF' + str(VSA_RFPort) + '\';*OPC?')

instrumentVSA.write('SOUR:GPRF:GEN:BBM ARB')
instrumentVSA.query('SOUR:GPRF:GEN:ARB:FILE \'@USERDATA\\waveform\\KV352_lib1_11be_EHT_MU_BW320_2xLTF_GI16_MCS11_LEN4096_LDPC.wv\';*OPC?')
print(str(instrumentVSA.query('SOUR:GPRF:GEN:ARB:FILE?')))
instrumentVSA.query('SOUR:GPRF:GEN:RFS:LEV '+str(PwrLevel)+';*OPC?')
instrumentVSA.write('SOUR:GPRF:GEN:RFS:EATT 0')
instrumentVSA.query('SOURce:GPRF:GEN:STATe ON;*OPC?')



#CMP: CONF:WLAN:MEAS:RFS:FREQ:BAND B24Ghz
#DSSS | LOFDm | HTOFdm | VHTofdm | HEOFdm | EHTofdm
instrumentVSA.query('CONF:WLAN:MEAS:ISIG:STAN EHT;RMOD SISO;BWID BW32mh;*OPC?')
instrumentVSA.query('CONF:WLAN:MEAS:ISIG:BWID BW32mhz;*OPC?')
instrumentVSA.write('CONF:WLAN:MEAS:MEV:RES ON,OFF,OFF,OFF,OFF,OFF,OFF,OFF')
instrumentVSA.write('CONF:WLAN:MEAS:MEV:RES:MSC ON;PVT ON;TSM ON;SFL ON')
instrumentVSA.write('CONF:WLAN:MEAS:RFS:FREQ 6500.0e+6;EATT 0;ENP 9;UMAR 0.0')
instrumentVSA.write('CONF:WLAN:MEAS:MEV:COMP:CEST PRE')
#CMP: CONF:WLAN:MEAS:MEV:COMP:CEST PAYL 
#CMP: CONF:WLAN:MEAS:ISIG:OFDM:ELEN 1000
instrumentVSA.write('CONF:WLAN:MEAS:MEV:MOEX OFF')
instrumentVSA.write('CONF:WLAN:MEAS:MEV:SCO:MOD 3;PVT 3;TSM 3')
#CMP: TRIG:WLAN:MEAS:MEV:SOURce 'IF Power' 
#CMP: TRIGger:WLAN:MEAS:MEV:CATalog:SOURce?
instrumentVSA.write('TRIG:WLAN:MEAS:MEV:SOURce \'GPRF Gen1: Restart Marker\'') 
instrumentVSA.write('TRIG:WLAN:MEAS:MEV:SLOP REDGe')
instrumentVSA.write('TRIG:WLAN:MEAS:MEV:THR -30')
instrumentVSA.write('TRIG:WLAN:MEAS:MEV:TOUT 1S')
#CMP: TRIG:WLAN:MEAS:MEV:MTG 0.02ms
instrumentVSA.write('CONF:WLAN:MEAS:RFS:LRST;*OPC?')
#CMP.query('CONF:WLAN:MEAS:RFS:ENP '+str(DLPWR+15) +';*OPC?')
#CMP: SYST:ERR:ALL?
instrumentVSA.query('*OPC?')

print(instrumentVSA.query('SYST:ERR:ALL?'))
 
for icount in range(0,len(Channel)):
   
    if Channel[icount] >7000000:
        instrumentVSA.query('SOUR:GPRF:GEN:RFS:LEV '+str(PwrLevel)+';*OPC?')
    instrumentVSA.query('SOUR:GPRF:GEN:RFS:FREQ '+str(Channel[icount])+';*OPC?')

    time.sleep(0.1)
    instrumentVSA.write('CONF:WLAN:MEAS:RFS:FREQ '+str(Channel[icount])+';*OPC?')
    
    instrumentVSA.write('CONF:WLAN:MEAS:RFS:LRST;*OPC?')
    time.sleep(0.5)
    instrumentVSA.query('INIT:WLAN:MEAS:MEV;*OPC?')
    time.sleep(1)
    bufferout =instrumentVSA.query('FETCh:WLAN:MEAS:MEValuation:MODulation:AVERage?').split(',')
    EVM= bufferout[16]

    TXpower= bufferout[12]
    print('EVM:'+ EVM)
    print('TXOWR:'+ TXpower)
     
    time.sleep(0.3)

for icount in range(0,len(Channel)):
    if icount==0:
        tempstr= str(Channel[icount])+', EVM,'+str(round(float(EVM),2))+'dB, TXPWER, '+str(round(float(TXpower),2))+'dBm'
        tempstr1= str(Channel[icount])+', EVM,'+str(round(float(EVM),2))+'dB, TXPWER, '+str(round(float(TXpower),2))+'dBm'
         
    else:
        tempstr= tempstr+"\n"+ str(Channel[icount])+', EVM,'+str(round(float(EVM),2))+'dB, TXPWER, '+str(round(float(TXpower),2))+'dBm'
        tempstr1= tempstr+"\n"+ str(Channel[icount])+', EVM,'+str(round(float(EVM),2))+'dB, TXPWER, '+str(round(float(TXpower),2))+'dBm'
'''    

for icount in range(0,len(Channel)):
    if icount==0:
        tempstr= str(Channel[icount])+','+ str(round(float(PwrLevel)-float(PwrArray[icount]),2))
        tempstr1= str(Channel[icount])+','+ PwrArray[icount]
         
    else:
        tempstr= tempstr+','+ str(Channel[icount])+','+str(round(float(PwrLevel)-float(PwrArray[icount]),2))
        tempstr1= tempstr+','+ str(Channel[icount])+','+PwrArray[icount]
'''
 
#statistic_file.write(str(ti.tm_hour)+':'+str(ti.tm_min)+':'+str(ti.tm_sec)+'--------->Test Model, , CH, ' +str(Channel[icount])+'MHz\n')				
statistic_file.write("WLAN_11BE\n"+tempstr+'\n')		
#statistic_file.write("GRPRF_Result=     "+tempstr1+'\n')
statistic_file.write('=========================================================\n')
statistic_file.close()
print ('filename='+str(filename))


    
    

