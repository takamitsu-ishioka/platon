"""Stand-in for AivisSpeech: returns silence-like tones. Used only by kit_test.sh."""
import json,io,wave,sys
from http.server import *
from urllib.parse import *
sp=[{"name":"銀芽(ぎんが)","styles":[{"name":"ニュートラル","id":38453056}]},{"name":"まお","styles":[{"name":"おちつき","id":888753763}]},{"name":"コハク","styles":[{"name":"ノーマル","id":1878365376}]}]
class H(BaseHTTPRequestHandler):
    def log_message(s,*a):pass
    def out(s,b,t='application/json'):
        s.send_response(200);s.send_header('Content-Type',t);s.send_header('Content-Length',str(len(b)));s.end_headers();s.wfile.write(b)
    def do_GET(s): s.out(b'"1.3.0"' if s.path=='/version' else json.dumps(sp).encode())
    def do_POST(s):
        b=s.rfile.read(int(s.headers.get('Content-Length',0)));u=urlparse(s.path);q=parse_qs(u.query)
        if u.path=='/audio_query': s.out(json.dumps({"kana":q['text'][0],"speedScale":9}).encode())
        else:
            d=json.loads(b);assert d['speedScale']==1.0;o=io.BytesIO();w=wave.open(o,'wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(44100);w.writeframes(b'\1\1'*(len(d['kana'])*4410));w.close();s.out(o.getvalue(),'audio/wav')
ThreadingHTTPServer(('127.0.0.1',10101),H).serve_forever()
