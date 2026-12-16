import socket
import threading
import time
from datetime import datetime

#Communication protocol is described here: https://bookstack.vps-da8d40f3.arunmicro.com/books/smd4-user-manual/page/communications-protocol
# We always assume the motor is driven in unit 'steps'!
# Replies are defined as CR LF (0x0D, 0x0A). On ethernet the same body often
# arrives with LF only, CR only, or with the peer closing after the payload.
# Waiting solely for CR LF then treats that close as a hard error and blocks
# the GUI until the timeout.

# Dashboard temperature poll runs on the GUI thread. A slow or missing
# MOTOR:T reply is skipped; this is not the 10 s control-window timeout.
FILTER_WHEEL_GUI_READ_TIMEOUT_S = 0.5


class SMDSessionBusy(Exception):
    """The SMD4 already has a TCP session open. Do not open another."""


def _split_smd_reply(buffer: bytes) -> bytes | None:
    """Return the reply body if a CR or LF terminator is present."""
    cr = buffer.find(b"\r")
    lf = buffer.find(b"\n")
    if cr < 0 and lf < 0:
        return None
    if cr < 0 or (lf >= 0 and lf < cr):
        end = lf
    else:
        end = cr
    return buffer[:end]


class SMD_driver_ethernet:
    # One TCP client at a time. A second connect while this is held is skipped.
    _io_lock = threading.Lock()

    def __init__(self, ip, port=11312, *, connect: bool = True, timeout_s: float = 10):
        self.ip = ip
        self.port = port
        self.timeout_s = timeout_s

        #Check the connection (skipped for a one-shot temperature read)
        if connect:
            self.get_status()

    def _send_message(self, msg, *, quiet: bool = False):
        if not SMD_driver_ethernet._io_lock.acquire(blocking=False):
            raise SMDSessionBusy(
                "SMD4 session already open; not opening a second connection"
            )
        try:
            return self._send_message_locked(msg, quiet=quiet)
        finally:
            SMD_driver_ethernet._io_lock.release()

    def _send_message_locked(self, msg, *, quiet: bool = False):
        #For now, create and destroy the socket for each message
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(self.timeout_s)
            s.connect((self.ip, self.port))
            if not quiet:
                print(f"Sending message: {msg}")
            s.sendall(msg.encode())
            if msg.startswith("SYS:FLAGSV"):
                #This one has multiple line breaks so use a sleep statement to ensure you have the whole answer
                time.sleep(1)
                answer = s.recv(1024).decode()
            else:
                #Otherwise, read until you get a line break
                answer = self.recv_until_end_of_message(s).decode()

        if not quiet:
            print(f"Answer: {answer}")
        return answer

    def recv_until_end_of_message(self, sock: socket.socket) -> bytes:
        """Read one reply. CR LF, LF, CR, or a close after the payload all count.

        An empty close means there was no reply (the controller often does
        this when another client already holds the session). A timeout with
        no bytes is the same kind of skip, not a reason to keep waiting.
        """
        buffer = bytearray()
        while True:
            line = _split_smd_reply(buffer)
            if line is not None:
                return line
            try:
                chunk = sock.recv(1024)
            except socket.timeout as exc:
                if buffer.strip():
                    return bytes(buffer.strip())
                raise TimeoutError("SMD4 reply timed out") from exc
            if not chunk:
                if buffer.strip():
                    return bytes(buffer.strip())
                raise ConnectionError(
                    "SMD4 closed the socket with no reply"
                )
            buffer.extend(chunk)
    
    def _send_and_parse_message(self, msg, *, quiet: bool = False):
        # See documentation at https://bookstack.vps-da8d40f3.arunmicro.com/books/smd4-user-manual/page/communications-protocol
        # Responses are in the form <address prefix>,<SFLAGS>,<EFLAGS>,<data 1>,<data 2>,<data n>…<CR><LF>
        # address prefix is optional, and we assume it is not used
        # Error response is <address prefix>,<SFLAGS>,<EFLAGS>,<error code><CR><LF>

        answer = self._send_message(msg, quiet=quiet)
        answer = answer.removesuffix("\r\n")

        if answer == "":
            #It seems that when the connection is held by another source, we can still connect the socket, but there is no reply
            raise Exception("No answer received - please check if the connection to the filterwheel is held by another source")

        tokens = [part.strip() for part in answer.split(",")]
        if len(tokens) < 2:
            raise ConnectionError(f"Incomplete SMD4 reply: {answer!r}")
        flags = tokens[0]
        self.status = flags
        eflags = tokens[1]
        self.estatus = eflags
        results = tokens[2:]
        # For now, ignore the flags and return the result

        if len(results) > 0 and results[0].startswith("ERR"):
            raise Exception(f"Exception from filterwheel: {results[0]}")
        return results
    
    def get_position(self, *, quiet: bool = False):
        pos_string = self._send_and_parse_message("MOTOR:PACT\r\n", quiet=quiet)[0]
        return float(pos_string)

    def set_position(self, pos):
        return self._send_and_parse_message(f"MOTOR:PACT,{pos}\r\n")
    
    #Untested
    def move_relative(self, steps:int):
        message = f"MCON:RUNR,{steps}\r\n"
        self._send_and_parse_message(message)
    
    def move_absolute_steps(self, steps:int):
        message = f"MCON:RUNA,{steps}\r\n"
        self._send_and_parse_message(message)

    def move_to_spectrograph_pos(self):
        """Move to spectrograph position - filterwheel must be properly homed"""
        self.move_absolute_steps(0)
    
    def move_to_open_pos(self):
        """Move to open position - filterwheel must be properly homed"""
        self.move_absolute_steps(40)
    
    def move_to_closed_pos(self):
        """Move to closed position - filterwheel must be properly homed"""
        self.move_absolute_steps(80)
    
    def move_to_home(self, direction:bool = True):
        dir = '+' if direction else '-'
        self._send_and_parse_message(f"MCON:RUNH,{dir}\r\n")
    
    def stop(self):
        self._send_and_parse_message(f"MCON:STOP\r\n")
    
    #Untested
    def set_speed(self, speed:float):
        #TODO
        #Set speed of the motor, in degrees/s
        self._send_and_parse_message(f"MOTOR:VMAX,{speed}\r\n")
    
    def set_acceleration(self, acc:float):
        #TODO
        #Set acceleration in steps/s
        return
    
    #Untested
    def set_mode(self, mode:int):
        #Set the operation mode
        # 0:Step/direction
        # 1: Normal
        # 3: Bake
        self._send_and_parse_message(f"SYS:MODE,{mode}\r\n")
    
    def get_readable_status(self):
        return self._send_message("SYS:FLAGSV\r\n")
    
    def get_status(self):
        return self._send_and_parse_message("SYS:FLAGS\r\n")
    
    def get_uptime(self):
        #Unit is ms
        uptime_str = self._send_and_parse_message("SYS:UPTIME\r\n")[0]
        return int(uptime_str)
    
    def get_temperature(self, *, quiet: bool = False):
        """Motor temperature from SMD4 ``MOTOR:T``, in degrees Celsius.

        This is the only filter-wheel temperature the control software reads.
        The cryo PLC does not publish a separate filter-wheel diode.
        The manual example reply is ``0x0000,0x0000,25`` then CR LF.
        ``quiet`` suppresses the per-command log used by the control window;
        the dashboard poll sets it so a missing reply is not printed every
        status refresh.
        """
        results = self._send_and_parse_message("MOTOR:T\r\n", quiet=quiet)
        if not results:
            raise ConnectionError("MOTOR:T reply had no temperature")
        return float(results[0])
    
    def get_acceleration_current(self):
        #Unit is A
        current_str = self._send_and_parse_message("MOTOR:IA\r\n")[0]
        return float(current_str)

    def get_hold_current(self):
        #Unit is A
        current_str = self._send_and_parse_message("MOTOR:IH\r\n")[0]
        return float(current_str)

    def get_run_current(self):
        #Unit is A
        current_str = self._send_and_parse_message("MOTOR:IR\r\n")[0]
        return float(current_str)
    
    def get_target_speed(self):
        #Unit is step/s
        speed_str = self._send_and_parse_message("MOTOR:VMAX\r\n")[0]
        return float(speed_str)
    
    def get_start_speed(self):
        #Unit is step/s
        speed_str = self._send_and_parse_message("MOTOR:VSTART\r\n")[0]
        return float(speed_str)
    
    def get_stop_speed(self):
        #Unit is step/s
        speed_str = self._send_and_parse_message("MOTOR:VSTOP\r\n")[0]
        return float(speed_str)
    
    def get_acceleration(self):
        #Unit is step/s2
        acc_str = self._send_and_parse_message("MOTOR:AMAX\r\n")[0]
        return float(acc_str)

    def get_deceleration(self):
        #Unit is step/s2
        dec_str = self._send_and_parse_message("MOTOR:DMAX\r\n")[0]
        return float(dec_str)
    
    #For troubleshooting only; unit should be "steps" (0)
    def get_units(self):
        unit_str = self._send_and_parse_message("SYS:UNITS\r\n")[0]
        return int(unit_str)
    
    #Should trigger error
    def get_unit(self):
        return self._send_and_parse_message("SYS:UNIT\r\n")
    
    def get_global_limit_switch(self):
        state_str = self._send_and_parse_message("LIMIT:EN\r\n")[0]
        return state_str == "1"
    
    def get_positive_limit_switch(self):
        state_str = self._send_and_parse_message("LIMIT:EN+\r\n")[0]
        return state_str == "1"

    def toggle_global_limit_switch(self, val):
        val_int = 1 if val else 0
        return self._send_and_parse_message(f"LIMIT:EN,{val_int}\r\n")[0]
    
    def toggle_positive_limit_switch(self, val):
        val_int = 1 if val else 0
        return self._send_and_parse_message(f"LIMIT:EN+,{val_int}\r\n")[0]
    
    #Testing not finished, as there was a problem with the limit switch
    def run_homing_procedure(self):
        if not self.get_global_limit_switch():
            self.toggle_global_limit_switch(True)
        if not self.get_positive_limit_switch():
            self.toggle_positive_limit_switch(True)
        
        self.move_to_home()

        start = datetime.now()
        #Wait until in position
        while(True):
            time.sleep(1)
            if self.is_limit_positive_active():
                break
            
            if (datetime.now() - start).total_seconds() > 10:
                self.stop()
                raise Exception("Not homed after 10s - stop waiting")
        
        #Ok, we are now at home position
        self.toggle_global_limit_switch(False)
        self.set_position(0)

    
    def is_limit_positive_active(self):
        self.get_status()
        #Extract bit 2 from status

        int_status = int(self.status, 16)
        b_status = "{0:016b}".format(int_status)
        #bits are in reverse order, so check bit 2 starting from the end of the string
        return b_status[15-2] == "1"
    
    def is_error_active(self):
        int_err_status = int(self.estatus, 16)
        return int_err_status != 0


def read_filter_wheel_temperature_c(
    ip: str,
    port: int,
    timeout_s: float = FILTER_WHEEL_GUI_READ_TIMEOUT_S,
    *,
    quiet: bool = False,
) -> float:
    """Read ``MOTOR:T`` (°C) without the status check used by the control window.

    Raises if the controller does not answer, if the reply times out, or if
    another session already holds the SMD4 (``SMDSessionBusy``). Does not
    open a socket in that last case.
    """
    driver = SMD_driver_ethernet(ip, int(port), connect=False, timeout_s=timeout_s)
    return driver.get_temperature(quiet=quiet)


def read_filter_wheel_position_steps(
    ip: str,
    port: int,
    timeout_s: float = FILTER_WHEEL_GUI_READ_TIMEOUT_S,
    *,
    quiet: bool = False,
) -> float:
    """Read ``MOTOR:PACT`` (steps) without the control-window status check.

    Same session rule as the temperature read: a busy, closed, or slow
    socket raises, and a second connection is not opened.
    """
    driver = SMD_driver_ethernet(ip, int(port), connect=False, timeout_s=timeout_s)
    return driver.get_position(quiet=quiet)
