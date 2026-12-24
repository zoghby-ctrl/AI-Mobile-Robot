"""One local, operator-started ARC routine on a stationary raised stand."""
import re
import time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from .wheel_stand import check
from .wheel_bench import ask
from . import ta_demo, autonomy
from .identity import GREETING


def stage(port, number, report, cancel):
    def receive(data, prefix, timeout):
        if cancel():
            raise InterruptedError("Cancelled")
        if data:
            port.write(data)
        until=time.monotonic()+timeout
        while time.monotonic()<until:
            if cancel():
                raise InterruptedError("Cancelled")
            line=port.readline().strip()
            if not line:
                continue
            if not line.startswith(prefix):
                raise RuntimeError("Unexpected controller response "+line.decode(errors='replace'))
            return line
        raise RuntimeError("Controller timeout, no retry")
    index=str(number).encode()
    token=receive(b'#', b'FINALE TOKEN ', .65)
    if not re.fullmatch(b'FINALE TOKEN '+index+rb' [A-F0-9]{8}',token):
        raise RuntimeError('Controller stage mismatch')
    if receive(b'RAISED SHOW '+index+b' '+token[-8:]+b'\n', b'FINALE START ', .7)!=b'FINALE START '+index:
        raise RuntimeError('Start declined')
    report(['Both wheel channels','Right arm wave','Head turn'][number])
    if receive(b'',b'FINALE END ',1.8)!=b'FINALE END '+index+b' LOW':
        raise RuntimeError('Stop unconfirmed')
    report('   Outputs LOW')


def showtime(port, report, cancel, greet):
    try:
        stage(port,0,report,cancel)
        with ThreadPoolExecutor(max_workers=1) as pool:
            greeting=pool.submit(greet)
            try:
                stage(port,1,report,cancel)
                stage(port,2,report,cancel)
            finally:
                port.write(b'!')
            greeting.result()
    finally:
        port.write(b'!')


def main():
    import msvcrt
    import serial
    from serial.tools.list_ports import comports
    log=Path(__file__).resolve().parents[2]/'build'/'arc-finale.log'
    log.write_text('')
    def report(msg):
        print(msg,flush=True)
        with log.open('a',encoding='utf8') as out:
            print(time.strftime('%H:%M:%S'),msg,file=out)
    def cancel():
        return msvcrt.kbhit() and msvcrt.getwch() in ('\x1b','!','q','Q')
    report('ARC   /   ECU   /   LIVE SHOWCASE')
    print('Keep switch OFF and battery disconnected during startup. Laptop USB only.')
    print('All wheels raised. Secure screen. Free joints. Keep cutoff within reach.')
    if not any((p.device,p.vid,p.pid,p.serial_number)==('COM9',0x10c4,0xea60,'0001') for p in comports()):
        raise RuntimeError('ARC missing on COM9')
    chat=ta_demo.Chat()
    ta_demo.SYSTEM=ta_demo.PERSONA+(
        " Speak in the visitor’s language in one or two short sentences. "
        "You have a TFT face, a head, arms and four wheels. The ultrasonic sensor is disconnected. "
        "The laptop handles speech and local inference. The stand routine is operator controlled. "
        "You cannot move in response to speech or verify hardware. Never claim that you did.")
    ta_demo.prepare_greeter(chat)
    report('Local voice and '+ta_demo.OLLAMA_MODEL+' loaded')
    p=serial.Serial(None,115200,timeout=.065,write_timeout=.25)
    p.dtr=p.rts=False
    p.port='COM9'
    with p:
        def show(code):
            p.write({b'I':b'0',b'L':b'1',b'T':b'2',b'S':b'3'}[code])
        try:
            time.sleep(2.8)
            p.reset_input_buffer()
            report(check(p))
            state=ask(p,b'~',b'FINALE 1 ')
            if state!=b'FINALE 1 0 LOW':
                raise RuntimeError('Not at start. Power down before resetting the demo.')
            show(b'I')
            print('V5, charger and damaged sensor stay disconnected. Keep USB connected.')
            print('Use the switched battery plug with switch OFF. Switch on only when clear.')
            print('If motion starts on its own or a joint binds, cut power immediately.')
            print('Escape or ! cancels. Do not type during motion.')
            while msvcrt.kbhit():
                msvcrt.getwch()
            report('READY    Press SPACE once for the full show. T for conversation only.')
            key=msvcrt.getwch().lower()
            if key not in (' ','t'):
                return
            if key==' ':
                report(check(p))
                try:
                    showtime(p,report,cancel,lambda:ta_demo.speak(GREETING))
                except RuntimeError as exc:
                    report('STOP. Switch OFF and disconnect battery. '+str(exc))
                    if input('After power is off, T for voice only or Enter to exit > ').strip().lower()!='t':
                        return
                else:
                    report('Motion finished. Switch OFF motor power now. Leave USB in for conversation.')
            else:
                autonomy._say(GREETING,chat,show)
            while True:
                report('Qwen conversation. Speak on green. Say goodbye to finish.')
                if not autonomy._talk(chat,show,cancel):
                    break
                report('Blue idle. Enter for another visitor, Q to finish.')
                if msvcrt.getwch()!='\r':
                    break
                chat.history.clear()
                autonomy._say(GREETING,chat,show)
        except (OSError, RuntimeError, KeyboardInterrupt, ValueError) as exc:
            report('STOP. Cut motor power. '+str(exc))
        finally:
            try:
                p.write(b'!')
            except OSError:
                pass
            report('Switch OFF and disconnect motor battery before closing or unplugging USB.')
            input('Press Enter after power is off. ')


if __name__=='__main__':
    main()
