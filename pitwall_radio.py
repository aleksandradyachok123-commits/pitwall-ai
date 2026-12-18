"""Local PitWall radio. Run from pitwall-ai with .radio-venv/bin/python pitwall_radio.py"""
import json, os, secrets, sys
from pathlib import Path
from datetime import timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
from dotenv import load_dotenv
from livekit import api

SITE = 'http://localhost:8765'
PAGE = r"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>PITWALL AI • Team Radio</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#0b0d13;color:white;font:14px system-ui;height:100dvh;display:flex;flex-direction:column}
header{padding:12px 18px;display:flex;align-items:center;gap:8px;flex-wrap:wrap;border-bottom:1px solid #343947;background:#141720}
b{font:italic 900 17px system-ui;letter-spacing:1px;padding-right:10px;border-left:5px solid #ff303f;padding-left:10px}
button,a{background:#242936;border:1px solid #41485b;border-radius:7px;color:white;font:700 12px system-ui;padding:9px 13px;cursor:pointer}
a{font-weight:500;text-decoration:none}button:hover{filter:brightness(1.25)}button:disabled{opacity:.42;cursor:default}
#join{background:#da1530;border-color:#da1530}#state{margin-right:auto;color:#bac4d7;font-weight:600}
#state[data-on=yes]{color:#5bf3b3}#msg{padding:6px 18px;font-size:12px;color:#cad3e2;background:#191e2a}iframe{width:100%;border:0;flex:1}
[hidden]{display:none}
</style>
<header><b>TEAM RADIO</b><span id="state">OFFLINE</span>
<button id="join">CONNECT RADIO</button><button id="listen" hidden>PLAY AUDIO</button>
<button id="mic" disabled>MUTE</button><button id="share" disabled>SHARE DASHBOARD</button>
<button id="end" disabled>END CALL</button><a href="__DASH__" target="_blank" rel="noopener">Dashboard ↗</a></header>
<div id="msg">Connect your microphone, then share only the PitWall tab. English radio.</div>
<iframe title="Race dashboard" src="__DASH__/?embed=true"></iframe>
<script>
const el=id=>document.getElementById(id);
const join=el('join'),mic=el('mic'),share=el('share'),end=el('end'),listen=el('listen');
const msg=s=>el('msg').textContent=s;
let room=null, sdk=null, timer;
function state(s,on=false){el('state').textContent=s;el('state').dataset.on=on?'yes':'no'}
function loadSDK(i=0){
 const urls=['https://cdn.jsdelivr.net/npm/livekit-client@2/dist/livekit-client.umd.min.js','https://unpkg.com/livekit-client@2/dist/livekit-client.umd.js'];
 if(i===urls.length){msg('LiveKit library unavailable. Check your internet and reload.');return}
 const s=document.createElement('script');s.src=urls[i];s.onload=()=>{sdk=window.LivekitClient||window.LiveKitClient;if(!sdk)loadSDK(i+1)};s.onerror=()=>loadSDK(i+1);document.head.append(s)
}
function closeCall(r,why){
 if(!r||room!==r)return;
 room=null;clearTimeout(timer);r.disconnect();
 document.querySelectorAll('audio').forEach(a=>a.remove());
 join.disabled=false;mic.disabled=share.disabled=end.disabled=true;
 listen.hidden=true;mic.textContent='MUTE';share.textContent='SHARE DASHBOARD';state('OFFLINE');msg(why)
}
end.onclick=()=>closeCall(room,'Call ended. Microphone and screen sharing stopped.');
window.addEventListener('pagehide',()=>closeCall(room,'Call ended.'));
join.onclick=async()=>{
 if(!sdk){msg('LiveKit is still loading. Retry in a few seconds.');return}
 if(room)return;
 const r=new sdk.Room();room=r;join.disabled=true;end.disabled=false;
 state('CONNECTING');msg('Allow microphone access in Chrome.');
 const E=sdk.RoomEvent;
 let audio=false;
 r.on(E.TrackSubscribed,(t)=>{
   if(room!==r||t.kind!=='audio')return;
   const a=t.attach();document.body.appendChild(a);audio=true;
   state('RADIO AUDIO CONNECTED',true);msg('Radio check. Share the PitWall tab to let the engineer see the race.');
   a.play().catch(()=>{listen.hidden=false})
 });
 r.on(E.TrackUnsubscribed,t=>t.detach().forEach(a=>a.remove()));
 r.on(E.Disconnected,()=>closeCall(r,'Disconnected. Check the pitwall worker terminal and reconnect.'));
 r.on(E.LocalTrackUnpublished,()=>{if(room===r)share.textContent=r.localParticipant.isScreenShareEnabled?'STOP SHARING':'SHARE DASHBOARD'});
 try{
   const res=await fetch('/join',{method:'POST',headers:{'X-Radio':'join'}});
   if(!res.ok)throw Error('Token unavailable. Check the radio terminal.');
   const x=await res.json();if(room!==r)return;
   await r.connect(x.url,x.token);
   if(room!==r){r.disconnect();return}
   if(!audio)state('WAITING FOR ENGINEER');
   try{await r.startAudio()}catch{listen.hidden=false}
   if(!r.canPlaybackAudio)listen.hidden=false;
   await r.localParticipant.setMicrophoneEnabled(true);
   if(room!==r){r.disconnect();return}
   mic.disabled=share.disabled=false;
   if(!audio)msg('Microphone on. Waiting for the pitwall agent.');
   timer=setTimeout(()=>{if(!audio&&room===r)msg('No agent audio yet. Check for registered worker and Percept-1 ready in the agent terminal.')},15000);
 }catch(e){closeCall(r,e.name==='NotAllowedError'?'Allow the microphone for localhost, then reconnect.':'Connection failed: '+(e.message||e.name).slice(0,120))}
};
listen.onclick=async()=>{if(room){await room.startAudio();await Promise.all([...document.querySelectorAll('audio')].map(a=>a.play()));listen.hidden=true}};
mic.onclick=async()=>{if(!room)return;const p=room.localParticipant;try{await p.setMicrophoneEnabled(!p.isMicrophoneEnabled);mic.textContent=p.isMicrophoneEnabled?'MUTE':'UNMUTE'}catch{msg('Check microphone permission.')}};
share.onclick=async()=>{
 if(!room)return;const p=room.localParticipant;const start=!p.isScreenShareEnabled;
 try{
   await p.setScreenShareEnabled(start,{audio:false,selfBrowserSurface:'include',preferCurrentTab:true});
   share.textContent=p.isScreenShareEnabled?'STOP SHARING':'SHARE DASHBOARD';
   msg(p.isScreenShareEnabled?'Sharing video. Ask about the visible lap or graph.':'Sharing stopped.')
 }catch{msg('Share cancelled or blocked. Allow screen recording for Chrome on macOS, or share the separate Dashboard tab.')}
};
loadSDK();
</script></html>"""

def issue():
    name='pitwall-'+secrets.token_hex(12)
    token=(api.AccessToken().with_identity('driver-'+secrets.token_hex(6))
        .with_ttl(timedelta(minutes=5))
        .with_grants(api.VideoGrants(room_join=True,room=name))
        .with_room_config(api.RoomConfiguration(agents=[api.RoomAgentDispatch(agent_name='pitwall')]))
        .to_jwt())
    return json.dumps({'url':os.environ['LIVEKIT_URL'],'token':token}).encode()

class Handler(BaseHTTPRequestHandler):
    def send(self,body,mime):
        self.send_response(200)
        for k,v in {'Cache-Control':'no-store','Content-Type':mime,'Content-Length':str(len(body)),
                    'X-Frame-Options':'DENY','Referrer-Policy':'no-referrer'}.items():
            self.send_header(k,v)
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        if self.headers.get('Host')!='localhost:8765' or self.path!='/':
            return self.send_error(404)
        self.send(PAGE.replace('__DASH__',dashboard).encode(),'text/html; charset=utf-8')
    def do_POST(self):
        if (self.path!='/join' or self.headers.get('Host')!='localhost:8765'
            or self.headers.get('Origin')!=SITE or self.headers.get('X-Radio')!='join'):
            return self.send_error(403)
        try:
            data=issue()
        except Exception as e:
            print('Token error:',type(e).__name__)
            return self.send_error(500)
        self.send(data,'application/json')

if __name__=='__main__':
    load_dotenv(Path.cwd()/'.env',override=True)
    for k in ('LIVEKIT_URL','LIVEKIT_API_KEY','LIVEKIT_API_SECRET'):
        if not os.getenv(k):sys.exit('Missing '+k+' in pitwall-ai/.env')
    if urlparse(os.environ['LIVEKIT_URL']).scheme!='wss':sys.exit('LIVEKIT_URL must start with wss://')
    dashboard='http://localhost:'+str(int(sys.argv[1]) if len(sys.argv)>1 else 8501)
    issue() # verify SDK methods locally without connecting
    with ThreadingHTTPServer(('127.0.0.1',8765),Handler) as server:
        print('PITWALL RADIO  '+SITE+'  |  Dashboard: '+dashboard,flush=True)
        try:server.serve_forever()
        except KeyboardInterrupt:pass
