#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Tue June 13 9:52:37 2023

@author: Bielak Martin
bielak@optics.upol.cz

"""
import serial, platform, time
# NOT REFERENCED - 0
# CONFIGURATION - 1
# HOMING - 2
# MOVING - 3
# READY - 4
# DISABLE - 5
# JOGGING - 6

class SMC100CC:
    sleep = 10

    statusDict = {
        '0A' : 0,
        '0B' : 0,
        '0C' : 0,
        '0D' : 0,
        '0E' : 0,
        '0F' : 0,
        '10' : 0,
        '11' : 0,
        '14' : 1,
        '1E' : 2,
        '1F' : 2,
        '28' : 3,
        '32' : 4,
        '33' : 4,
        '34' : 4,
        '35' : 4,
        '3C' : 5,
        '3D' : 5,
        '3E' : 5,
        '46' : 6,
        '47' : 6
        }
    errorDict = {
        '@' : 'No error.',
        'A' : 'Unknown message code or floating point controller address.',
        'B' : 'Controller address not correct.',
        'C' : 'Parameter missing or out of range.',
        'D' : 'Command not allowed.',
        'E' : 'Home sequence already started.',
        'F' : 'ESP stage name unknown.',
        'G' : 'Displacement out of limits.',
        'H' : 'Command not allowed in NOT REFERENCED state.',
        'I' : 'Command not allowed in CONFIGURATION state.',
        'J' : 'Command not allowed in DISABLE state.',
        'K' : 'Command not allowed in READY state.',
        'L' : 'Command not allowed in HOMING state.',
        'M' : 'Command not allowed in MOVING state.',
        'N' : 'Current position out of software limit.',
        'S' : 'Communication Time Out.',
        'U' : 'Error during EEPROM access.',
        'V' : 'Error during command execution.',
        'W' : 'Command not allowed for PP version.',
        'X' : 'Command not allowed for CC version.'
        }

    def __init__(self, motPort, motIDs, initFlag = True):
        '''
        Constructor

        Parameters
        ----------
        motPort : int
            Serial port ID/index.
        motIDs : int or list or int
            Controller ID (or list of IDs) you want to operate.
        initFlag : boolean, optional
            Define if the checkStatus command is performed or not. The default is True.

        Returns
        -------
        None.
        '''
        OS = platform.system()
        if OS == 'Linux':
            print ('OS = Linux')
            self.motor = serial.Serial('/dev/ttyUSB'+str(motPort), baudrate=57600, bytesize=8, parity=serial.PARITY_NONE, stopbits=serial.STOPBITS_ONE, xonxoff=True, timeout=1, rtscts=False, dsrdtr=False)
        elif OS == 'Windows':
            print ('OS = Windows')
            self.motor = serial.Serial('COM'+str, baudrate=57600, bytesize=8, parity=serial.PARITY_NONE, stopbits=serial.STOPBITS_ONE, xonxoff=True, timeout=1, rtscts=False, dsrdtr=False)
        else:
            print ('unknown OS')
        if initFlag:
            self.statusCheck(motIDs)

    def __del__(self):
        '''
        Destructor
        '''
        self.motor.close()

    def serialWrite(self, motID, command):
        '''
        Serial communication

        Parameters
        ----------
        motID : int
            Controller ID you want to operate.
        command : str
            Command to be broadcasted to the device.

        Returns
        -------
        response : str
            Motor response string.
        '''
        self.motor.flush()
        self.motor.write(str.encode(str(motID) + str(command) + '\r\n'))
        self.motor.flush()
        response = self.motor.readline()
        response = response.decode().strip()
        return (response)

    def statusCheck(self, motIDs, printFlag = True, runIndex = 0):
        '''
        Check the status of the device (HOME device...).

        Parameters
        ----------
        motIDs : int or list or int
            Controller ID (or list of IDs) you want to operate.
        printFlag : boolean, optional
            If True, the status is printed.. The default is True.
        runIndex : int, optional
            Internal run counter. The default is 0.

        Returns
        -------
        statusList : dict value (int)
            List of self.statusDict values, for more info check: https://www.newport.com/medias/sys_master/images/images/h8d/h3a/8797263101982/SMC100CC-SMC100PP-User-Manual.pdf
        '''
        statusList = []
        motIDsErr = []
        waitFlag = False
        if isinstance(motIDs, int):
            motIDs = [motIDs]
        for motID in motIDs:
            try:
                status = self.isReferenced(motID)
                statusList.append(status)
                #print (status)
                if status == 0:
                    self.serialWrite(motID, "OR")
                    if printFlag:
                        print (motID, 'NOT REFERENCED', end='\t')
                        print ('-> HOMING')
                    waitFlag = True
                    motIDsErr.append(motID)
                elif status == 1:
                    self.serialWrite(motID, "PW0")
                    if printFlag:
                        print (motID, 'CONFIGURATION', end='\t')
                    time.sleep(1)
                    self.serialWrite(motID, "OR")
                    if printFlag:
                        print ('-> HOMING')
                    waitFlag = True
                    motIDsErr.append(motID)
                elif status == 2:
                    if printFlag:
                        print (motID, 'HOMING in progress')
                    waitFlag = True
                    motIDsErr.append(motID)
                elif status == 3:
                    if printFlag:
                        print (motID, 'MOVING')
                elif status == 4:
                    if printFlag:
                        print (motID, 'REFERENCED')
                elif status == 5:
                    if printFlag:
                        print (motID, 'DISABLE -> ENABLED')
                    self.serialWrite(motID, "MM1")
                    waitFlag = True
                    motIDsErr.append(motID)
                elif status == 6:
                    if printFlag:
                        print (motID, 'JOGGING')
                    waitFlag = True
                    motIDsErr.append(motID)
                else:
                    break
            except:
                print ('err', motID)
                time.sleep(self.sleep)
                self.statusCheck(motID)
        if waitFlag:
            #print ('wait flag', waitFlag)
            if runIndex > 3000:
                for motID in motIDsErr:
                    self.controlerReset(motID)
                time.sleep(self.sleep)
            print (statusList, motIDsErr, runIndex, end = '\t')
            time.sleep(0.1)
            return(self.statusCheck(motIDsErr, printFlag = False, runIndex = runIndex + 1))
        return (statusList)

    def isReferenced(self, motID):
        '''
        Get positioner error and controller state

        Parameters
        ----------
        motID : int
            Controller ID you want to operate.

        Returns
        -------
        None.
        '''
        response = self.serialWrite(motID, 'TS')
        #print (response)
        #status = self.statusDict[response[-2:]]
        try:
            return(self.statusDict[response[-2:]])
        except:
            print ('isReferenced error ID: ', motID, ', response: ',response)
            time.sleep(self.sleep)
            return(self.isReferenced(motID))

    def getRealPos(self, motID):
        '''
        Move absolute, command returns the target position value.

        Parameters
        ----------
        motID : int
            Controller ID you want to operate.

        Returns
        -------
        dict value (int)
            self.statusDict value, for more info check: https://www.newport.com/medias/sys_master/images/images/h8d/h3a/8797263101982/SMC100CC-SMC100PP-User-Manual.pdf
        '''
        try:
            response = self.serialWrite(motID, "PA?")
            return (float(response.split('PA')[1]))
        except:
            response = 'NO'
            print ('getRealPos error ID: ', motID, ', response: ',response)
            time.sleep(self.sleep)
            return(self.getRealPos(motID))

    def getMotionTime(self, motID, distance):
        '''
        Get motion time for a relative move

        Parameters
        ----------
        motID : int
            Controller ID you want to operate.
        distance : float
            Relative distance of the controller movement.

        Returns
        -------
        float
            Motion time for a relative move
        '''
        if distance == 0:
            return (0)
        else:
            try:
                response = self.serialWrite(motID, 'PT'+str(distance))
                return (float(response.split('PT')[1]))
            except:
                response = 'NO'
                print ('getMotionTime error ID: ', motID, ', response: ',response)
                print (motID, 'PT' + str(distance))
                self.statusCheck(motID)
                time.sleep(self.sleep)
                return(self.getMotionTime(motID, distance))

    def goToPos(self, motID, pos):
        '''
        Move absolute.

        Parameters
        ----------
        motID : int
            Controller ID you want to operate.
        pos : float
            Target position of the controler.

        Returns
        -------
        None.
        '''
        command = 'PA'+str(pos)
        self.motor.write(str.encode(str(motID) + str(command) + '\r\n'))

    def setPosWait(self, motIDs, posList, minWaitTime = 0, wainOffset = 0.1):
        '''
        Move absolutely and wait while the controller is moving

        Parameters
        ----------
        motIDs : int or list or int
            Controller ID (or list of IDs) you want to operate.
        posList : float or lost of floats
            Controller target (or list of targets) positions.
        minWaitTime : float, optional
            Minimum waiting time. The default is 0.
        wainOffset : float, optional
            Default waiting offset. The default is 0.1.

        Returns
        -------
        None.
        '''
        #start = time.time()
        timeSleep = [minWaitTime]
        if not(isinstance(motIDs, list)):
            motIDs = [motIDs]
        if not(isinstance(posList, list)):
            posList = [posList]
        #print (time.time() - start)
        for motID,posWanted in zip(motIDs,posList):
            posWanted = float(posWanted)
            self.statusCheck(motID, printFlag = False)
            #print (time.time() - start)
            posAct = self.getRealPos(motID)
            #print (time.time() - start)
            timeSleep.append(self.getMotionTime(motID, abs(posAct - posWanted)))
            #print (time.time() - start)
            #start = time.time()
            self.goToPos(motID, posWanted)
            #print (time.time() - start)
        #print (timeSleep)
        try:
            time.sleep(max(timeSleep) + wainOffset)
        except:
            self.motor.flush()
            response = self.motor.readline()
            print ('setPosWait error IDs: ', motIDs, ', response: ', response, 'timeSleep', timeSleep)
            time.sleep(self.sleep)
            self.setPosWait(motIDs, posList, minWaitTime, wainOffset)

    def controlerReset(self, motID):
        '''
        Reset controller.

        Parameters
        ----------
        motID : int
            Controller ID you want to operate.

        Returns
        -------
        None.

        '''
        self.serialWrite(motID, 'RS')
        time.sleep(self.sleep)

    def pairControllerMot(self):
        '''
        # supported when only one controller is connected
        Set/Get SmartStage configuration.

        Returns
        -------
        None.

        '''
        print ('Controler reset')
        self.controlerReset(1)
        print ('Pairing')
        self.serialWrite(1, 'PW1')
        time.sleep(1)
        self.serialWrite(1, 'ZX2')
        time.sleep(1)
        self.serialWrite(1, 'PW0')
        time.sleep(1)
        print ('Controller, ID is: ', self.serialWrite(1, 'SA?').split('SA')[-1])

    def setControllerID(self, motID):
        '''
        # supported when only one controller is connected
        Set/Get controller’s RS-485 address

        Parameters
        ----------
        motID : int
            Controller ID you want to operate.

        Returns
        -------
        None.

        '''
        print ('Controler reset')
        self.controlerReset(1)
        self.serialWrite(1, 'PW1')
        time.sleep(1)
        self.serialWrite(1, 'SA' + str(motID))
        time.sleep(1)
        self.serialWrite(1, 'PW0')
        time.sleep(1)
        print ('Controler reset')
        self.controlerReset(1)
        print ('Controller ID is: ', self.serialWrite(1, 'SA?').split('SA')[-1])

    def getError(self, motID, printFlag = True):
        '''
        Get last command error.

        Parameters
        ----------
        motID : int
            Controller ID you want to operate.
        printFlag : boolean, optional
            If True, the status is printed.. The default is True.

        Returns
        -------
        None.

        '''
        response = self.serialWrite(motID, 'TE')
        try:
            if printFlag:
                print('ID: ', motID, '-', self.errorDict[response.split('TE')[1]])
            return(response.split('TE')[1])
        except:
            print ('getError error ID: ', motID, ', response: ',response)
            time.sleep(self.sleep)
            return(self.getError(motID, printFlag = True))

if __name__ == "__main__":
    print ('Main')
    MOT = SMC100CC(0,[1],True)
    
    print (MOT.isReferenced(7))
    MOT.getError(7)
    print (MOT.getRealPos(7))
    print (MOT.getMotionTime(7,0.1))
    MOT.setPosWait(7,15,3)

    print ('ID 7 move from 15 to 15.1')
    start = time.time()
    MOT.setPosWait(7,15.1)
    print (time.time() - start)

    MOT.setPosWait(7,15)

    print ('IDs 7,6 move from 15 to 15.1')
    start = time.time()
    MOT.setPosWait([6,7],[15.1,15.1])
    print (time.time() - start)
    MOT.setPosWait([6,7],[15,15])

    for i in range(40000):
        print (i, end = '\t')
        MOT.setPosWait([7,6],[14.9,14.9])
        MOT.setPosWait([7,6],[15.1,15.1])
        if i%10 == 0:
            time.sleep(.5)
    
    del MOT