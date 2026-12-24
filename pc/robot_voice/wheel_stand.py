"""USB-only isolated drive pair check. Open and close with battery disconnected."""
from pathlib import Path
import re
import time
from .wheel_bench import ask


def status(port, msg, prefix):
    if msg not in (b'W', b'E', b'~'):
        raise ValueError('Status only')
    for n in range(3):
        time.sleep(.045)
        try:
            return ask(port,msg,prefix,.55)
        except RuntimeError as error:
            if n==2 or not str(error).startswith('No reply'):
                raise RuntimeError(f'Status {msg!r} unavailable. {error}') from error


def check(port):
    if status(port,b'W',b'ARC WHEELS ')!=b'ARC WHEELS 1 DRIVER_CHECK':
        raise RuntimeError('Controller not locked for stand test.')
    result=status(port,b'E',b'ARC EN ')
    if not re.fullmatch(rb'ARC EN G18=0 G23=0 entry=00 high=00 samples=\d+ mode=LOW_ONLY',result):
        raise RuntimeError(result.decode())
    return result.decode()


def expect(port, msg, expected):
    result = ask(port, msg, expected.split()[0]+b' ')
    if result != expected:
        raise RuntimeError('Unexpected reply '+result.decode('ascii', 'replace'))
    return result.decode()


def pulse(port, side, report):
    if side not in (b'A', b'B'):
        raise ValueError('Unknown driver channel')
    report(check(port))
    if status(port,b'~',b'STAND ')!=b'STAND 1 '+side:
        raise RuntimeError('Wrong channel or test already complete.')
    time.sleep(.045)
    token = ask(port, b'#', b'STAND ')
    if not re.fullmatch(b'STAND TOKEN '+side+rb' [0-9A-F]{8}', token):
        raise RuntimeError('Test declined. No retries.')
    report(expect(port, b'RAISED ISOLATED '+side+b' '+token[-8:]+b'\n',
                  b'STAND START '+side+b' 100'))
    report(expect(port, b'', b'STAND END '+side+b' LOW'))
    result=status(port,b'E',b'ARC EN ')
    report(result.decode())
    if not re.fullmatch(rb'ARC EN G18=0 G23=0 entry=00 high=00 samples=\d+ mode=LOW_ONLY',result):
        raise RuntimeError('Unexpected pin state.')


def run(port, report, keys, resume_b=False):
    report(check(port))
    sides=(b'B',) if resume_b else (b'A', b'B')
    if status(port,b'~',b'STAND ')!=b'STAND 1 '+sides[0]:
        raise RuntimeError('No matching unspent test. Keep power OFF.')
    print('\nAll four wheels supported clear of the surface. Servos and ultrasonic disconnected.')
    print('Keep USB in, external V5 and charger out. Keep hands and cables clear.')
    print('Use only the normal switched battery plug with switch OFF.')
    print('With the cutoff in reach, switch on. If anything moves by itself, cut power.')
    for side in sides:
        if side==b'B' and not resume_b:
            time.sleep(1.25)
            print('\nContinue only if A has stopped and everything is still clear.')
        while keys.kbhit():
            keys.getwch()
        report('READY   Press '+side.decode()+' once for 100 ms. Any other key cancels.')
        if keys.getwch().upper()!=side.decode():
            report('Cancelled.')
            return
        pulse(port,side,report)
    report('Complete. Both outputs returned LOW.')


def main():
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--resume-b',action='store_true')
    args=parser.parse_args()
    import serial
    import msvcrt
    import ctypes
    from serial.tools.list_ports import comports
    ctypes.windll.kernel32.SetConsoleTitleW("ARC | A and B | Wheels raised")
    path=Path(__file__).resolve().parents[2]/'build'/'arc-stand.log'
    with path.open('w',encoding='utf-8') as log:
        def report(line):
            print(line,flush=True)
            print(time.strftime('%H:%M:%S'),line,file=log,flush=True)
        report('ARC    /    RAISED WHEELS ONLY    /    NO AUTOMATIC START')
        if not any((p.device,p.vid,p.pid,p.serial_number)==('COM9',0x10c4,0xea60,'0001') for p in comports()):
            return report('COM9 unavailable. Keep motor power OFF.')
        port=serial.Serial(None,115200,timeout=.11,write_timeout=.25)
        port.dtr=port.rts=False
        port.port='COM9'
        with port:
            try:
                time.sleep(2.9)
                port.reset_input_buffer()
                run(port,report,msvcrt,args.resume_b)
            except (OSError,RuntimeError,KeyboardInterrupt) as error:
                report('STOP. Switch OFF now. '+str(error))
            finally:
                try:
                    port.write(b'!')
                except OSError:
                    pass
                report('Switch OFF now and disconnect the battery. Keep USB plugged in until then.')
                input('Press Enter only after battery disconnection to close. ')
                report('Closed by operator.')


if __name__=='__main__':
    main()
