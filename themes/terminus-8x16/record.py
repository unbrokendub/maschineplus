"""Read-only capture of both Maschine+ displays. Reuse an MCP session across frames."""
import base64,datetime,json,struct,time,urllib.request
from http.client import HTTPException
from pathlib import Path
from subprocess import SubprocessError
state=Path(__file__).resolve().parent/'state'

class Displays:
    def __init__(self):
        self.headers={'Content-Type':'application/json','Accept':'application/json, text/event-stream'}
        self.seq=0
        self.call('initialize',dict(protocolVersion="2025-03-26",capabilities={},clientInfo=dict(name='font-test',version='1')))
        self.call('notifications/initialized',{},notify=True)
    def call(self,method,params,notify=False):
        self.seq+=1
        data=dict(jsonrpc='2.0',method=method,params=params)
        if not notify:data['id']=self.seq
        req=urllib.request.Request('http://maschine-plus.local:3019/mcp',json.dumps(data).encode(),self.headers)
        with urllib.request.urlopen(req,timeout=5) as response:
            if response.headers.get('Mcp-Session-Id'):
                self.headers['Mcp-Session-Id']=response.headers['Mcp-Session-Id']
            body=response.read()
        if notify:return
        reply=json.loads(body)
        if 'error' in reply:raise ValueError('MCP '+str(reply['error'].get('code')))
        return reply['result']
    def grab(self):
        result=self.call('tools/call',dict(name='get_hardware_screenshot',arguments={}))
        for item in result.get('content',[]):
            if item.get('type')=='image':
                png=base64.b64decode(item['data'])
                if (png.startswith(b'\x89PNG\r\n\x1a\n') and png[16:24]==struct.pack('>II',960,272)
                        and png.endswith(b'IEND\xaeB\x60\x82')):
                    return png
        raise ValueError('MCP did not return a valid image of both displays.')

def capture(stamp=None,duration=150,source=Displays,folder=state,journal=None,clock=time):
    folder.mkdir(exist_ok=True)
    stamp=stamp or datetime.datetime.now().strftime('%H%M%S')
    print(f'Display capture {stamp}. Saving frames locally for {duration} seconds.')
    session=None
    last=None
    start=clock.monotonic()
    nextlog=4
    failures=0
    count=0
    while (elapsed:=clock.monotonic()-start)<duration:
        clock.sleep(0.20 if elapsed<30 else 0.55)
        try:
            if session is None:session=source()
            data=session.grab()
        except (OSError,ValueError,KeyError,HTTPException) as error:
            session=None
            failures+=1
            if failures in (1,4,8):print('Missing frame. Retrying.',error)
            if failures>=8:break
            clock.sleep(min(4,failures))
            continue
        failures=0
        elapsed=clock.monotonic()-start
        if data!=last:
            path=folder/f'screen{stamp}-{int(elapsed*1000):05d}.png'
            path.write_bytes(data)
            tmp=folder/f'.last-{stamp}.tmp'
            tmp.write_bytes(data)
            tmp.replace(folder/'latest.png')
            last=data
            count+=1
        if journal and elapsed>=nextlog:
            try:journal()
            except (OSError,SubprocessError):
                print('Logs are unavailable. Continuing display capture over MCP.')
                journal=None
            nextlog=elapsed+5
    if journal:
        try:journal()
        except (OSError,SubprocessError):print('Could not retrieve the log.')
    print('Distinct frames saved',count)
    if failures:print('Capture stopped after losing the connection. Installed files were left unchanged.')
    return count

if __name__=='__main__':
    print('Reading displays over MCP. The interface will stay running.')
    capture(journal=None)
