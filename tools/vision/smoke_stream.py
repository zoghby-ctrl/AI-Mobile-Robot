import threading, time, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[2]
image = Path(sys.argv[1]).read_bytes()
requests = []
drop = threading.Event()
class Mock(BaseHTTPRequestHandler):
    def do_GET(self):
        requests.append(self.path)
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin","*")
        live = self.path == "/stream"
        self.send_header("Content-Type","multipart/x-mixed-replace;boundary=123" if live else "application/json")
        self.end_headers()
        if not live:
            self.wfile.write(b'{"face_detect":1,"framesize":5,"quality":10}')
            return
        try:
            while not drop.is_set():
                img = image
                header = f"\r\n--123\r\nContent-Type: image/jpeg\r\nContent-Length: {len(img)}\r\nX-Timestamp: 1.0\r\n\r\n".encode()
                self.wfile.write(header[:22])
                self.wfile.write(header[22:] + img[:513])
                self.wfile.write(img[513:])
                time.sleep(.1)
            drop.clear()
        except OSError:
            pass

server = ThreadingHTTPServer(('127.0.0.1',0),Mock)
threading.Thread(target=server.serve_forever,daemon=True).start()
url = 'http://127.0.0.1:'+str(server.server_port)
page = root/'build/Robot-Vision.html'
test = page.with_name('vision-test.html')
test.write_text(page.read_text(encoding='utf8').replace('http://192.168.4.1:81',url).replace("camera + ':81/stream'", "camera + '/stream'").replace('http://192.168.4.1',url),encoding='utf8')
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="msedge")
    tab = browser.new_context().new_page()
    errors = []
    tab.on('pageerror',lambda x: (errors.append(x),print(x)))
    tab.on('console',lambda msg: print(msg.text[:500]) if msg.type=='error' else None)
    tab.goto(test.as_uri())
    tab.wait_for_function('ready && !loadingProfiles')
    print(tab.locator('main').inner_text()[:450])
    tab.click('#connect')
    tab.wait_for_function("document.querySelector('#faces').textContent.includes('Face')")
    tab.check('#gray')
    tab.check('#recognize')
    tab.fill('#name','Tester')
    tab.wait_for_function("document.querySelector('#faces').textContent.includes('Unknown')")
    print(tab.locator('main').inner_text()[:550])
    tab.click('#enroll',timeout=2000)
    tab.wait_for_function("document.querySelector('#faces').textContent.includes('Tester')")
    print(tab.locator('main').inner_text()[:550])
    assert 'Tester' in tab.locator('#faces').inner_text()
    tab.uncheck('#lift')
    tab.wait_for_timeout(1300)
    assert 'Tester' in tab.locator('#faces').inner_text()
    tab.wait_for_function("saved.has('Tester')")
    url_file = tab.url
    context = tab.context
    new = context.new_page()
    tab.close()
    tab = new
    tab.on('pageerror',lambda x: (errors.append(x),print(x)))
    tab.goto(url_file)
    tab.wait_for_function("ready && !loadingProfiles")
    assert tab.is_checked('#recognize') and 'Tester' in tab.inner_text('#people')
    tab.click('#connect')
    tab.wait_for_function("document.querySelector('#faces').textContent.includes('Tester')")
    print('Reopen and match PASS')
    total = requests.count('/stream')
    drop.set()
    tab.wait_for_function("reconnects === 1 && active?.live", timeout=10000)
    assert requests.count('/stream') > total
    print('Reconnect PASS')
    tab.get_by_text('Forget',exact=True).click()
    tab.wait_for_function("document.querySelector('#faces').textContent.includes('Unknown')",timeout=7000)
    tab.select_option('#preset','5')
    tab.wait_for_function("document.querySelector('#empty').hidden")
    tab.click('#connect')
    tab.reload()
    tab.wait_for_function("ready && !loadingProfiles")
    assert tab.evaluate("people.size === 0")
    print('Persistent deletion PASS')
    assert '/control?var=face_detect&val=0' in requests and '/control?var=framesize&val=6' in requests
    assert '/control?var=quality&val=12' in requests
    tab.select_option('#source','usb')
    tab.evaluate("""bytes => {
        const packet = new Uint8Array(8+bytes.length);
        packet.set([69,67,85,86]);
        new DataView(packet.buffer).setUint32(4,bytes.length,true);
        packet.set(bytes,8);
        let timer;
        const port = {
          open:async opts=>{if(opts.baudRate!==1000000) throw Error('wrong rate')},
          close:async()=>{window.closedPort=true},
          readable:new ReadableStream({
            start(c){
              c.enqueue(new Uint8Array([90,3,82,10,69,67,85,86,0,0,7,0,255,216]));
              timer=setInterval(()=>{
                c.enqueue(packet.slice(0,3));
                c.enqueue(packet.slice(3,350));
                c.enqueue(packet.slice(350));
              },60);
            },
            cancel(){clearInterval(timer)}
          })
        };
        Object.defineProperty(navigator,'serial',{value:{requestPort:async()=>port}});
    }""",list(image))
    tab.click('#connect')
    tab.wait_for_function("document.querySelector('#faces').textContent.includes('Face')",timeout=9000)
    tab.click('#connect')
    tab.wait_for_function("window.closedPort")
    print('USB split frames and close PASS')
    assert not errors
    print('PASS')
    browser.close()
test.unlink()
