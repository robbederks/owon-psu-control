#!/usr/bin/env python3

__version__ = '0.0.6'
__author__ = 'Robbe Derks'

import serial

class OwonPSU:

  SUPPORTED_DEVICES = {"OWON,SPE", "OWON,SPM", "OWON,SPS", "OWON,P4","KIPRIM,DC"}

  MULTIMETER_FUNCTIONS = {
    "VOLT:DC": "VOLTage:DC",
    "VOLT:AC": "VOLTage:AC",
    "CURR:DC": "CURRent:DC",
    "CURR:AC": "CURRent:AC",
    "RES": "RESistance",
    "CAP": "CAPacitance",
    "DIOD": "DIODe",
    "CONT": "CONTinuity",
  }

  def __init__(self, port, default_timeout=0.5):
    self.ser = None
    self.port = port
    self.timeout = default_timeout

  def open(self):
    self.ser = serial.Serial(self.port, 115200, timeout=self.timeout)
    identity = self.read_identity()
    if not any([s in identity for s in self.SUPPORTED_DEVICES]):
      self.close()
      raise Exception("Not connected to a supported PSU!")

  def close(self):
    self.ser.close()

  def __enter__(self):
    self.open()
    return self

  def __exit__(self, *args, **kwargs):
    self.close()

  def _cmd(self, command, accept_silent=False, timeout=None):
    if self.ser == None:
      raise Exception("Connection is not open!")
    self.ser.write(bytes(command, 'utf-8') + b"\n")
    self.ser.timeout = timeout if timeout is not None else self.timeout
    ret = self.ser.readline().decode('utf-8', errors='ignore')
    ret = ret.strip()
    if len(ret) == 0 and not accept_silent:
      raise Exception(f"No response for command: '{command}'!")
    return ret

  def _silent_cmd(self, command, timeout=0.01):
    if self._cmd(command, accept_silent=True, timeout=timeout) == "ERR":
      raise Exception(f"Error while executing command: '{command}'")

  def read_identity(self):
    return self._cmd("*IDN?")

  def measure_voltage(self):
    return float(self._cmd("MEASure:VOLTage?"))

  def measure_current(self):
    return float(self._cmd("MEASure:CURRent?"))

  def get_voltage(self):
    return float(self._cmd("VOLTage?"))

  def get_current(self):
    return float(self._cmd("CURRent?"))

  def get_voltage_limit(self):
    return float(self._cmd("VOLTage:LIMit?"))

  def get_current_limit(self):
    return float(self._cmd("CURRent:LIMit?"))

  def set_voltage(self, voltage):
    return self._silent_cmd(f"VOLTage {voltage:.3f}")

  def set_current(self, current):
    return self._silent_cmd(f"CURRent {current:.3f}")

  def set_voltage_limit(self, voltage):
    return self._silent_cmd(f"VOLTage:LIMit {voltage:.3f}")

  def set_current_limit(self, current):
    return self._silent_cmd(f"CURRent:LIMit {current:.3f}")

  def get_output(self):
    ret = self._cmd(f"OUTPut?")
    if ret in ["0", "1"]:
      return ret == "1"

    if ret not in ["ON", "OFF"]:
      raise Exception(f"Unknown return for get output command: {ret}")
    return ret == "ON"

  def set_output(self, enabled):
    self._silent_cmd(f"OUTPut {'ON' if enabled else 'OFF'}")

  def get_multimeter_function(self):
    return self._cmd("FUNCtion?")

  def set_multimeter_function(self, function):
    if function not in self.MULTIMETER_FUNCTIONS:
      raise Exception(f"Unknown multimeter function: {function}")
    self._silent_cmd(f"FUNCtion:{self.MULTIMETER_FUNCTIONS[function]}")

  def measure_multimeter(self):
    ret = self._cmd("CONFigure?").split(" ", 1)[1]
    if ret in ["OL", "Open"]:
      return float("inf")
    return float(ret)

  # System Control Commands: equivalent to 'Keylock' button on P4000 series
  def set_keylock(self, enabled):
    if enabled:
      # Note: SYSTem:REMote does not work on P4603
      self._silent_cmd("SYST:REM")
    else:
      # Note: SYSTem:LOCal does not work on P4603
      self._silent_cmd("SYST:LOC")

if __name__ == "__main__":
  import sys
  port_name = sys.argv[1]

  # Use with context manager
  with OwonPSU(port_name) as opsu:
    print("Identity:", opsu.read_identity())
    print("Voltage:", opsu.measure_voltage())
    print("Current:", opsu.measure_current())
    opsu.set_voltage(20)
    opsu.set_current(2)
    opsu.set_voltage_limit(30)
    opsu.set_current_limit(3)
    print("Output enabled:", opsu.get_output())
    opsu.set_output(False)

  # Use without context manager
  opsu = OwonPSU(port_name)
  opsu.open()
  print("Identity:", opsu.read_identity())
  opsu.close()
