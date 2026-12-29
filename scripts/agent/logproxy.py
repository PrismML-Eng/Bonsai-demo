#!/usr/bin/env python3
"""Wire-level transcript capture for any OpenAI-compatible harness -> server (llama-server here).

Records every /chat/completions exchange to JSONL: full message prefix (incl. tool schemas and
tool results), sampling params, usage, finish_reason, and the assistant reply. Handles BOTH
non-streamed JSON and SSE streams, relays chunks as they arrive (never buffers a long
generation), and logs in a finally block so a client disconnect still produces a record.

Usage: logproxy.py <listen_port> <upstream_host> <upstream_port> <out.jsonl>
"""
import http.client, json, os, random, sys, threading, time, urllib.request, urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
LISTEN=int(sys.argv[1]); UHOST=sys.argv[2]; UPORT=int(sys.argv[3]); OUT=sys.argv[4]
TURN=[0]

def parse_response(raw:bytes):
    """-> (usage, finish_reason, assistant_message, streamed?)"""
    txt=raw.decode("utf-8","replace")
    try:
        js=json.loads(txt); ch=(js.get("choices") or [{}])[0]
        u=js.get("usage"); t=js.get("timings")
        if t and isinstance(u,dict): u=dict(u, timings={k:t.get(k) for k in ("prompt_n","prompt_ms","predicted_n","predicted_ms","predicted_per_second","prompt_per_second","cache_n")})
        return u, ch.get("finish_reason"), ch.get("message"), False
    except Exception:
        pass
    content=""; reasoning=""; tools={}; usage=None; finish=None; timings=None
    # SSE lines end at CR, LF or CRLF. Unicode separators can be JSON string data.
    for line in _re.split(r"\r\n?|\n", txt):
        if not line.startswith("data:"): continue
        p=line[5:].strip()
        if not p or p=="[DONE]": continue
        try: ev=json.loads(p)
        except Exception: continue
        if ev.get("usage"): usage=ev["usage"]
        if ev.get("timings"): timings=ev["timings"]   # llama-server final chunk: prompt_n/prompt_ms/predicted_n/predicted_ms/predicted_per_second
        if ev.get("provider"): globals()["_LAST_PROVIDER"]=ev["provider"]
        c0=(ev.get("choices") or [{}])[0]
        if c0.get("finish_reason"): finish=c0["finish_reason"]
        d=c0.get("delta") or {}
        if d.get("content"): content+=d["content"]
        if d.get("reasoning_content"): reasoning+=d["reasoning_content"]   # llama.cpp --reasoning-format deepseek / vLLM reasoning parser stream thoughts here
        elif d.get("reasoning"): reasoning+=d["reasoning"]
        for tc in (d.get("tool_calls") or []):
            i=tc.get("index",0); e=tools.setdefault(i,{"function":{"name":"","arguments":""}})
            if tc.get("id"): e["id"]=tc["id"]
            fn=tc.get("function") or {}
            if fn.get("name"): e["function"]["name"]=fn["name"]
            if fn.get("arguments"): e["function"]["arguments"]+=fn["arguments"]
        if not txt.startswith("data:") and not content: pass
    msg={"role":"assistant","content":content}
    if reasoning: msg["reasoning_content"]=reasoning
    if tools: msg["tool_calls"]=[tools[k] for k in sorted(tools)]
    if timings and isinstance(usage,dict): usage=dict(usage, timings={k:timings.get(k) for k in ("prompt_n","prompt_ms","predicted_n","predicted_ms","predicted_per_second","prompt_per_second","cache_n")})
    return usage, finish, msg, True

INJECT_KW = {}
# Optional remote upstream instead of host:port, e.g. UPSTREAM_URL=https://openrouter.ai/api  (+ UPSTREAM_KEY bearer).
UPSTREAM_URL = os.environ.get("UPSTREAM_URL")
# PRESERVE_REASONING=1 ("reasoning kept across turns", the setting of the games in demos/games/): Hermes never writes
# reasoning back into its history, so every earlier assistant turn would render as an empty <think></think>. With this
# on, the proxy remembers each response's reasoning and re-inserts it as `reasoning_content` on the matching assistant
# message of later requests. A message with tool calls is matched by its tool-call ids (unique per response, and stable
# when Hermes compacts the history); a message without tool calls by its text (the nth repeat gets the nth reasoning).
# Pair it with chat_template_kwargs {"preserve_thinking": true} so the template renders it. Off (default) = unchanged.
PRESERVE_REASONING = os.environ.get("PRESERVE_REASONING", "0") == "1"
_REASON = {}      # text key -> [reasoning, ...] in response order (messages without tool-call ids)
_REASON_ID = {}   # tool-call id -> reasoning
# A reply is relayed to the client first and parsed/stored in the handler's finally block. A long streamed turn (tens of
# thousands of tokens) takes seconds to parse, and the client can run a fast tool (e.g. write_file) and send its next
# request before the store lands, so that turn's reasoning was reported missing for one request. Tool-bearing requests in
# flight are counted; a lookup that misses waits until the entry appears or none are in flight (REPLAY_WAIT_S in total per
# request). This holds for both kinds of entry: tool-call ids, and the text key of a reply that ended without tool calls.
import threading as _th
_PEND_CV = _th.Condition(); _PEND = [0]
REPLAY_WAIT_S = float(os.environ.get("REPLAY_WAIT_S", "120"))
def _pend_add(h):
    with _PEND_CV: _PEND[0] += 1
    h._pend = True
def _pend_done(h):
    if getattr(h, "_pend", False):
        h._pend = False
        with _PEND_CV: _PEND[0] -= 1; _PEND_CV.notify_all()
def _lookup_reason(ids, end):
    with _PEND_CV:
        while True:
            r = next((_REASON_ID[i] for i in ids if i in _REASON_ID), None)
            if r is not None or _PEND[0] <= 0: return r
            left = end - time.time()
            if left <= 0: return None
            _PEND_CV.wait(left)
def _lookup_text(k, n, end):
    """The n-th stored reasoning for a message without tool-call ids (a reply that ended in text or was cut off).
    The client sends its next request right after such a reply, so it races the store the same way; same wait."""
    with _PEND_CV:
        while True:
            l = _REASON.get(k) or []
            if n < len(l) or _PEND[0] <= 0: return l[n] if n < len(l) else None
            left = end - time.time()
            if left <= 0: return None
            _PEND_CV.wait(left)
def _rkey(msg):
    calls = []
    for tc in (msg.get("tool_calls") or []):
        fn = tc.get("function") or {}
        a = fn.get("arguments")
        try: a = json.dumps(json.loads(a), sort_keys=True) if isinstance(a, str) else json.dumps(a, sort_keys=True)
        except Exception: a = (a or "").strip() if isinstance(a, str) else str(a)
        calls.append((fn.get("name") or "", a))
    return json.dumps([(msg.get("content") or "").strip(), calls])
UPSTREAM_KEY = os.environ.get("UPSTREAM_KEY")
# Optional JSON object merged into every /chat/completions body, e.g. {"reasoning":{"max_tokens":12288},"provider":{"order":["Venice"],"allow_fallbacks":false}}
INJECT_BODY = {}
_ib = os.environ.get("INJECT_BODY")
if _ib:
    try: INJECT_BODY = json.loads(_ib); sys.stderr.write("logproxy: injecting body %s\n" % (INJECT_BODY,))
    except Exception as e: sys.stderr.write("logproxy: bad INJECT_BODY (%r)\n" % (e,))
# RESEED_REPEATS (default 1): a request that the patched Hermes marks as an empty-reply resample (header
# "X-Agent-Resample: <n>", hermes_prism_empty_recovery.patch) is sent with a different seed: the request's seed (after
# INJECT_BODY) + n, or a random seed when it has none. A resample is the identical request, so with a fixed seed
# (INJECT_BODY {"seed": 42}, or llama-server -s 42) the server would return the same empty reply again. Only marked
# requests are re-seeded; every other request keeps its seed, repeated or not. The header is never forwarded.
# RESEED_REPEATS=0 forwards marked requests with their seed unchanged.
RESEED_REPEATS = os.environ.get("RESEED_REPEATS", "1") != "0"
RESAMPLE_HEADER = "X-Agent-Resample"
def _reseed(rq, n):
    """Sets rq["seed"] for the n-th resample (n >= 1) of a request."""
    base = rq.get("seed")
    rq["seed"] = (int(base) + n) % (2**32 - 1) if isinstance(base, int) and not isinstance(base, bool) else random.randrange(1, 2**31)
# Optional: route the PLANNING turn (a request whose messages are only system+user) to a
# different upstream, e.g. a llama-server started with a larger --reasoning-budget.
# FIRST_TURN_UPSTREAM="host:port" (as reachable from this machine).
FIRST_UP = None
_ftu = os.environ.get("FIRST_TURN_UPSTREAM")
if _ftu and ":" in _ftu:
    FIRST_UP = (_ftu.rsplit(":",1)[0], int(_ftu.rsplit(":",1)[1]))
    sys.stderr.write("logproxy: planning turn -> %s:%d\n" % FIRST_UP)
_ikw = os.environ.get("INJECT_TEMPLATE_KWARGS", "").strip()
if _ikw:
    try:
        INJECT_KW = json.loads(_ikw)
        sys.stderr.write("logproxy: injecting chat_template_kwargs=%s\n" % (INJECT_KW,))
    except Exception as e:
        sys.stderr.write("logproxy: bad INJECT_TEMPLATE_KWARGS (%r)\n" % (e,))

# Inline images (data:image/... URLs, e.g. screenshots sent to a vision-capable main model) are logged by reference: each
# distinct image is written once to <transcript dir>/wire_images/<sha256[:20]>.<ext> and the logged copy carries
# "wireimg:<file>". Every later request repeats the whole history, so logging the base64 inline would grow the
# transcript by every earlier image on every turn. The forwarded request is unchanged.
# Only an exact data:image/<type>;base64,<payload> string is replaced; the file name is the payload hash plus an
# extension from a fixed list, so nothing from the request reaches the path. If decoding or writing fails, the original
# string is logged.
import hashlib as _hl, base64 as _b64, binascii as _ba, re as _re
_IMG_URL = _re.compile(r"data:image/([A-Za-z0-9.+-]{1,32});base64,([A-Za-z0-9+/]+={0,2})")
_IMG_EXT = {"png": "png", "jpeg": "jpg", "jpg": "jpg", "webp": "webp", "gif": "gif", "bmp": "bmp", "svg+xml": "svg"}
def _log_images(obj, out_dir, cnt):
    if isinstance(obj, str):
        m = _IMG_URL.fullmatch(obj) if obj.startswith("data:image/") else None
        if m:
            ext = _IMG_EXT.get(m.group(1).lower(), "img")
            fn = "%s.%s" % (_hl.sha256(m.group(2).encode()).hexdigest()[:20], ext)
            fp = os.path.join(out_dir, fn)
            if not os.path.exists(fp):
                try:
                    raw = _b64.b64decode(m.group(2), validate=False)
                    os.makedirs(out_dir, exist_ok=True)
                    tmp = "%s.tmp.%d" % (fp, threading.get_ident())   # per thread: two requests may save the same new image
                    with open(tmp, "wb") as f: f.write(raw)
                    os.replace(tmp, fp)
                except (OSError, ValueError, _ba.Error) as e:
                    sys.stderr.write("wireimg write failed, logging the image inline: %r\n" % (e,))
                    return obj
            cnt[0] += 1
            return "wireimg:" + fn
        return obj
    if isinstance(obj, list): return [_log_images(x, out_dir, cnt) for x in obj]
    if isinstance(obj, dict): return {k: _log_images(v, out_dir, cnt) for k, v in obj.items()}
    return obj
def _wire_messages(handler, rq, body):
    """The request's messages as logged (images by reference); the count goes to handler._nimg for n_images."""
    cnt = [0]; msgs = rq.get("messages")
    if body and b"data:image/" in body: msgs = _log_images(msgs, os.path.join(os.path.dirname(os.path.abspath(OUT)), "wire_images"), cnt)
    handler._nimg = cnt[0]
    return msgs

class H(BaseHTTPRequestHandler):
    protocol_version="HTTP/1.1"
    def log_message(self,*a): pass
    def _proxy(self,method):
        ln=int(self.headers.get("Content-Length") or 0)
        body=self.rfile.read(ln) if ln else b""
        # Hermes has no chat_template_kwargs knob. When INJECT_TEMPLATE_KWARGS is set
        # (JSON object), merge it into every /chat/completions request so the served
        # template can be driven explicitly, e.g. {"enable_thinking": true}.
        if INJECT_KW and body and self.path.endswith("/chat/completions"):
            try:
                _rq=json.loads(body)
                _kw=dict(_rq.get("chat_template_kwargs") or {})
                _kw.update(INJECT_KW)
                _rq["chat_template_kwargs"]=_kw
                body=json.dumps(_rq).encode()
            except Exception as _e:
                sys.stderr.write("inject failed: %r\n"%(_e,))
        self._preserve=None
        # Cut tool-call recovery (hermes_prism_cut_recovery.patch): the turn whose tool call was cut by the output limit
        # comes back without its tool call and carries its own reasoning under "prism_cut_reasoning". The key never
        # reaches the server: with PRESERVE_REASONING=1 it becomes that message's reasoning_content (the cut turn keeps
        # its thinking like every other turn, and it does not take a text-matched slot below); otherwise it is dropped.
        _cut=0; _cut_in=0; _cut_idx=set()
        if body and b"prism_cut_reasoning" in body and self.path.endswith("/chat/completions"):
            try:
                _rq=json.loads(body)
                for _i,_m in enumerate(_rq.get("messages") or []):
                    if not isinstance(_m,dict) or "prism_cut_reasoning" not in _m: continue
                    _cr=_m.pop("prism_cut_reasoning"); _cut+=1; _cut_idx.add(_i)   # skipped by the re-insertion below
                    if PRESERVE_REASONING and _cr and not _m.get("reasoning_content"): _m["reasoning_content"]=_cr; _cut_in+=1
                body=json.dumps(_rq).encode(); self._preserve={"cut_turns":_cut,"cut_reinserted":_cut_in}
            except Exception as _e:
                sys.stderr.write("cut-turn handling failed: %r\n"%(_e,))
        if PRESERVE_REASONING and body and self.path.endswith("/chat/completions"):
            try:
                _rq=json.loads(body); _hit=0; _miss=0; _seen={}; _deadline=time.time()+REPLAY_WAIT_S   # one wait budget per request
                for _i,_m in enumerate(_rq.get("messages") or []):
                    if _m.get("role")!="assistant" or _i in _cut_idx: continue
                    _ids=[tc.get("id") for tc in (_m.get("tool_calls") or []) if tc.get("id")]
                    if _ids:
                        if _m.get("reasoning_content"): continue
                        _r=_lookup_reason(_ids, _deadline)
                        if _r: _m["reasoning_content"]=_r; _hit+=1
                        else: _miss+=1
                        continue
                    _k=_rkey(_m); _n=_seen.get(_k,0); _seen[_k]=_n+1
                    if _m.get("reasoning_content"): continue
                    _r=_lookup_text(_k, _n, _deadline)
                    if _r: _m["reasoning_content"]=_r; _hit+=1
                    else: _miss+=1
                self._preserve={"reinserted":_hit,"missing":_miss,**({"cut_turns":_cut,"cut_reinserted":_cut_in} if _cut else {})}
                body=json.dumps(_rq).encode()
            except Exception as _e:
                sys.stderr.write("preserve failed: %r\n"%(_e,))
        _up=(UHOST,UPORT)
        if FIRST_UP and body and self.path.endswith("/chat/completions"):
            try:
                _m=json.loads(body).get("messages") or []
                if sum(1 for x in _m if x.get("role")!="system")<=1: _up=FIRST_UP
            except Exception: pass
        self._upstream="%s:%d"%_up
        if INJECT_BODY and body and self.path.endswith("/chat/completions"):
            try:
                _rq=json.loads(body); _rq.update(INJECT_BODY); body=json.dumps(_rq).encode()
            except Exception as _e: sys.stderr.write("inject body failed: %r\n"%(_e,))
        self._resample=None
        _mark=(self.headers.get(RESAMPLE_HEADER) or "").strip()
        if _mark and body and self.path.endswith("/chat/completions"):
            try:
                self._resample=max(1,int(_mark))
                if RESEED_REPEATS:
                    _rq=json.loads(body); _reseed(_rq,self._resample); body=json.dumps(_rq).encode()
            except Exception as _e: sys.stderr.write("reseed failed: %r\n"%(_e,))
        if UPSTREAM_URL:
            url=UPSTREAM_URL.rstrip("/")+self.path; self._upstream=UPSTREAM_URL
        else:
            url="http://%s:%d%s"%(_up[0],_up[1],self.path)
        _hdrs={k:v for k,v in self.headers.items() if k.lower() not in ("host","content-length","accept-encoding",RESAMPLE_HEADER.lower())}
        if UPSTREAM_KEY: _hdrs["Authorization"]="Bearer "+UPSTREAM_KEY
        self._pend=False
        if PRESERVE_REASONING and body and self.path.endswith("/chat/completions") and b'"tools"' in body: _pend_add(self)
        req=urllib.request.Request(url,data=body or None,method=method,headers=_hdrs)
        chunks=[]; self._sent=False
        try:
            try:
                try:
                    r=urllib.request.urlopen(req,timeout=3600)
                except (urllib.error.URLError, ConnectionResetError, OSError) as _ce:
                    if isinstance(_ce, urllib.error.HTTPError): raise
                    sys.stderr.write("logproxy: upstream connect failed (%r), retrying once in 3s\n"%(_ce,)); time.sleep(3)
                    req=urllib.request.Request(url,data=body or None,method=method,headers=_hdrs)
                    r=urllib.request.urlopen(req,timeout=3600)
                code=r.status; ctype=r.headers.get("Content-Type","application/json")
            except urllib.error.HTTPError as e:
                data=e.read(); chunks=[data]
                self.send_response(e.code); self._sent=True; self.send_header("Content-Type",e.headers.get("Content-Type","application/json"))
                self.send_header("Content-Length",str(len(data))); self.end_headers(); self.wfile.write(data)
                return
            if "text/event-stream" in (ctype or ""):
                self.send_response(code); self._sent=True; self.send_header("Content-Type",ctype)
                self.send_header("Transfer-Encoding","chunked"); self.send_header("Cache-Control","no-cache"); self.end_headers()
                # If the upstream connection is cut mid-stream (seen 3x today: forwarded connections to a
                # node dropped at one instant), do NOT propagate the reset -- Hermes dies on it.  Close the
                # SSE stream cleanly with finish_reason=length so Hermes treats it as a truncated turn
                # and continues with its normal "response was truncated" nudge.
                try:
                    while True:
                        buf=r.read(4096)
                        if not buf: break
                        chunks.append(buf)
                        self.wfile.write(("%X\r\n"%len(buf)).encode()+buf+b"\r\n"); self.wfile.flush()
                except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError, TimeoutError, OSError, http.client.HTTPException) as _ue:
                    sys.stderr.write("logproxy: upstream stream cut (%r) -> closing SSE as finish_reason=length\n"%(_ue,))
                    tail=(b'data: {"id":"proxy-cut","object":"chat.completion.chunk","choices":[{"index":0,"delta":{},"finish_reason":"length"}],"proxy_upstream_error":"%s"}\n\ndata: [DONE]\n\n' % type(_ue).__name__.encode())
                    chunks.append(tail)
                    try: self.wfile.write(("%X\r\n"%len(tail)).encode()+tail+b"\r\n"); self.wfile.flush()
                    except Exception: pass
                self.wfile.write(b"0\r\n\r\n"); self.wfile.flush()
            else:
                data=r.read(); chunks=[data]
                self.send_response(code); self._sent=True; self.send_header("Content-Type",ctype)
                self.send_header("Content-Length",str(len(data))); self.end_headers(); self.wfile.write(data)
            r.close()
        except Exception as _e:
            # an upstream that never answered (connection refused twice, DNS, bad URL): answer the client
            # with a 502 instead of closing silently, which some clients wait on
            sys.stderr.write("logproxy: upstream error %r\n"%(_e,))
            if not self._sent:
                try:
                    data=json.dumps({"error":{"message":"logproxy: upstream error: %s"%(_e,),"type":"upstream_error","code":502}}).encode()
                    chunks=[data]
                    self.send_response(502); self._sent=True; self.send_header("Content-Type","application/json")
                    self.send_header("Content-Length",str(len(data))); self.end_headers(); self.wfile.write(data)
                except Exception: pass
        finally:
            if self.path.endswith("/chat/completions") and body:
                try:
                    rq=json.loads(body)
                    usage,finish,msg,streamed=parse_response(b"".join(chunks))
                    TURN[0]+=1
                    if PRESERVE_REASONING and isinstance(msg,dict) and rq.get("tools"):   # agent replies only; empty reasoning kept to hold the count
                        _ids=[tc.get("id") for tc in (msg.get("tool_calls") or []) if tc.get("id")]
                        with _PEND_CV:
                            for _i in _ids: _REASON_ID[_i]=msg.get("reasoning_content") or ""
                            if not _ids: _REASON.setdefault(_rkey(msg),[]).append(msg.get("reasoning_content") or "")
                    _pend_done(self)
                    rec={"ts":time.time(),"turn":TURN[0],"model":rq.get("model"),
                         "n_messages":len(rq.get("messages") or []),"has_tools":bool(rq.get("tools")),
                         "sampling":{k:rq.get(k) for k in ("temperature","top_p","top_k","min_p","max_tokens","stream","presence_penalty","frequency_penalty","repeat_penalty","repeat_last_n","reasoning_effort","reasoning","seed") if k in rq},
                         "chat_template_kwargs":rq.get("chat_template_kwargs"),
                         "usage":usage,"finish_reason":finish,"streamed":streamed,
                         "messages":_wire_messages(self,rq,body),"n_images":getattr(self,"_nimg",0),"tools":rq.get("tools"),"response_message":msg,"upstream":getattr(self,"_upstream",None),"provider":globals().get("_LAST_PROVIDER"),"preserve_reasoning":getattr(self,"_preserve",None),"resample":getattr(self,"_resample",None)}
                    with open(OUT,"a",encoding="utf-8") as f: f.write(json.dumps(rec,ensure_ascii=False)+"\n")
                except Exception: pass
    def do_POST(self):
        try: self._proxy("POST")
        finally: _pend_done(self)
    def do_GET(self): self._proxy("GET")

if __name__=="__main__":
    print("logproxy :%d -> %s:%d  transcript -> %s"%(LISTEN,UHOST,UPORT,OUT),flush=True)
    ThreadingHTTPServer(("127.0.0.1",LISTEN),H).serve_forever()
