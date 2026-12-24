"""One raised-wheel checkout, with the operator at the laptop and motor cutoff."""
import re
import time
from pathlib import Path


def ask(port, msg, prefix, timeout=1.1):
    if msg:
        port.write(msg)
    deadline = time.monotonic()+timeout
    while time.monotonic()<deadline:
        line = port.read_until(b"\n", size=180).strip()
        if line.startswith(prefix):
            return line
        if line.startswith((b'rst:', b'BENCH DENIED', b'BENCH LOCKED', b'BENCH END CHECK')):
            raise RuntimeError(line.decode(errors='replace'))
    raise RuntimeError("No reply. Leave the switch OFF. No automatic retry.")


def check(port):
    status = ask(port, b'W', b'ARC WHEELS ')
    if status != b'ARC WHEELS 1 DRIVER_CHECK':
        raise RuntimeError(status.decode())
    state = ask(port, b'E', b'ARC EN ')
    if not re.fullmatch(rb'ARC EN G18=0 G23=0 entry=00 high=00 samples=\d+ mode=LOW_ONLY', state):
        raise RuntimeError(state.decode())
    if ask(port, b'B', b'BENCH ') != b'BENCH 1 READY':
        raise RuntimeError('Bench locked or test already used.')
    return state.decode()


def range_label(mm):
    issues={-1:'waiting', -2:'G35 already HIGH', -3:'G35 no echo',
            -4:'G35 echo did not end', -5:'echo outside sensor limits'}
    if mm in issues:
        return issues[mm]
    return f'{mm/10:.1f} cm'


def preview(port, report, keyboard):
    last=None
    good=0
    while True:
        reading=ask(port, b'U', b'BENCH ')
        if not re.fullmatch(rb'BENCH RANGE -?\d+', reading):
            raise RuntimeError(reading.decode())
        mm=int(reading.split()[-1])
        good=good+1 if 600<=mm<=4000 else 0
        ready=good>=3
        line=range_label(mm)+('   READY - press F once' if ready else '   HOLD')
        print('  '+line.ljust(64), end='\r', flush=True)
        state=(mm if mm<0 else 0, ready)
        if state!=last:
            report(line)
            last=state
        time.sleep(.26)
        if keyboard.kbhit():
            key=keyboard.getwch()
            if key.lower()!='f':
                return False
            if ready:
                return True
            report('Key ignored. No motion queued. Wait for READY.')


def single(port, report):
    report(check(port))
    reading = ask(port, b'U', b'BENCH ')
    report(reading.decode())
    if not re.fullmatch(rb'BENCH RANGE \d+', reading) or not 600 <= int(reading.split()[-1]) <= 4000:
        raise RuntimeError('No valid clear front reading. No pulse.')
    time.sleep(.16)
    token = ask(port, b'@', b'BENCH ')
    if not re.fullmatch(rb'BENCH TOKEN [A-F0-9]{8}', token):
        raise RuntimeError('Controller declined the test.')
    start = ask(port, b'CHECKED RAISED FORWARD '+token[-8:]+b'\n', b'BENCH ', .6)
    report(start.decode())
    if not start.startswith(b'BENCH START 100 '):
        raise RuntimeError('Pulse request declined.')
    # Wait without writing. Any serial input during the pulse cancels it.
    stop = ask(port, b'', b'BENCH END ', .6)
    report(stop.decode())
    if stop != b'BENCH END LOW':
        raise RuntimeError('Stop unconfirmed.')
    report(ask(port, b'E', b'ARC EN ').decode())


def main():
    import serial
    from serial.tools.list_ports import comports
    import msvcrt
    import ctypes
    ctypes.windll.kernel32.SetConsoleTitleW("ARC | Raised wheel test")
    log = Path(__file__).resolve().parents[2]/'build'/'arc-wheel-session.log'
    with log.open('w', encoding='utf-8') as out:
        def report(msg):
            print(msg, flush=True)
            print(time.strftime('%H:%M:%S'), msg, file=out, flush=True)
        print('\n  ARC   /   ONE RAISED-WHEEL TEST\n')
        print('Start on USB only. Keep V5 and charger disconnected. Servo supply OFF.')
        print('Both driver enables must have been verified LOW through power transitions.')
        print('Keep all wheels in the air, hands and cables clear, cutoff within reach.\n')
        if not any((p.device,p.vid,p.pid,p.serial_number)==('COM9',0x10C4,0xEA60,'0001') for p in comports()):
            return report('Missing ARC USB. Leave motor power OFF.')
        port = serial.Serial(None,115200,timeout=.08,write_timeout=.25)
        port.dtr=port.rts=False
        port.port='COM9'
        with port:
            try:
                time.sleep(2.8)
                port.reset_input_buffer()
                report(check(port))
                report('Wheel outputs LOW. Live distance check. No automatic movement.')
                print('Use the switched battery connector only with the switch OFF.')
                print('Place a flat target 80-100 cm ahead. With the chassis secure, switch on.')
                print('If any wheel moves unexpectedly, cut motor power immediately and cancel.')
                print('When sensor power is on and wheels are still, press S for live distance.')
                print('Once READY, if still and clear, press F once for 100 ms forward. Any other key cancels.')
                print('Switch OFF immediately after the test. Keep USB plugged in.')
                while msvcrt.kbhit():
                    msvcrt.getwch()
                if msvcrt.getwch().lower()=='s' and preview(port, report, msvcrt):
                    report('Local operator requested one pulse.')
                    single(port,report)
                else:
                    report('Cancelled.')
            except (KeyboardInterrupt, RuntimeError, OSError) as e:
                report('STOP. Switch OFF. '+str(e))
            finally:
                try:
                    port.write(b'!')
                except OSError:
                    pass
                report('Switch OFF now. Disconnect motor battery before closing or removing USB.')
                input('Only after motor power is off, press Enter to close. ')
                report('Closed by operator.')


if __name__=='__main__':
    main()
