"""Local authenticated wedding workspace (standard library only)."""
from __future__ import annotations
import hashlib, hmac, json, mimetypes, os, re, secrets, sqlite3, threading, time
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from dataclasses import asdict
from . import seed
from .models import Guest, Table, Rule
from .solver import Weights, solve
from . import studio

FRONTEND = Path(__file__).resolve().parents[2] / 'frontend'
DB = Path(os.environ.get('SHAADI_DB', str(Path(__file__).resolve().parents[1] / 'shaadi.sqlite3')))
LOCK = threading.RLock()
DEFAULT_WEIGHTS = {'warmth':1,'family':6,'stability':5}

def blank():
    return dict(guests=[], tables=[], rules=[], pins={}, weights=dict(DEFAULT_WEIGHTS), plan=None)

def connect():
    db = sqlite3.connect(DB)
    db.execute('CREATE TABLE IF NOT EXISTS accounts (id TEXT PRIMARY KEY, email TEXT UNIQUE NOT NULL, name TEXT NOT NULL, salt TEXT NOT NULL, password TEXT NOT NULL, state TEXT NOT NULL)')
    db.execute('CREATE TABLE IF NOT EXISTS sessions (token TEXT PRIMARY KEY, account TEXT NOT NULL, expires INTEGER NOT NULL)')
    return db

def digest(password, salt):
    return hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(salt), 600000).hex()

def textfield(body, key, maxlen=100, default=''):
    v=body.get(key,default)
    if not isinstance(v,str) or not v.strip() or len(v.strip())>maxlen: raise ValueError(f'Enter a valid {key}.')
    return v.strip()

def integer(body,key,low,high,default):
    v=body.get(key,default)
    if type(v) is not int or not low<=v<=high: raise ValueError(f'{key} must be between {low} and {high}.')
    return v

def boolean(body,key,default=False):
    v=body.get(key,default)
    if type(v) is not bool: raise ValueError(f'{key} must be true or false.')
    return v

def guest(body,id):
    name=textfield(body,'name'); family=textfield(body,'family',default=name.split()[-1]); extra=studio.guest_extra(body); status=extra['status'];
    if status not in ('Confirmed','Pending','Declined'): raise ValueError('Invalid RSVP status.')
    return {**asdict(Guest(id,name,family,integer(body,'age',0,120,30),boolean(body,'wheelchair'),boolean(body,'needs_warm'),status=='Confirmed')),**extra}

def table(body,id):
    cap=integer(body,'capacity',1,30,8)
    shape=body.get('shape','round')
    if shape not in ('round','rect','oval'): raise ValueError('Unknown table shape.')
    return {**asdict(Table(id,textfield(body,'name'),cap,integer(body,'warmth',1,5,3),integer(body,'draught',1,5,2),integer(body,'wheelchair_slots',0,cap,0),boolean(body,'near_stage'))),'shape':shape}

def optimize(s,keep=False):
    old=s['plan']; prev=old['assignment'] if keep and old else None
    w=s['weights']; tables=[Table(**{k:v for k,v in t.items() if k!='shape'}) for t in s['tables']]
    s['plan']=asdict(solve([studio.model(Guest,g) for g in s['guests']],tables,[Rule(**r) for r in s['rules']],prev=prev,pins=s['pins'],weights=Weights(warmth=w['warmth'],family=w['family'],churn=w['stability']*5 if prev else 0)))

def mutate(s,path,b):
    gs=s['guests']; ts=s['tables']; gid=b.get('id'); tid=b.get('id')
    if path=='guest-add': gs.append(guest(b,secrets.token_hex(8)))
    elif path=='guest-edit':
        idx=next((i for i,g in enumerate(gs) if g['id']==gid),None)
        if idx is None: raise ValueError('Guest not found.')
        gs[idx]=guest(b,gid)
        if not gs[idx]['rsvp']: s['pins'].pop(gid,None)
    elif path=='guest-delete':
        if not any(g['id']==gid for g in gs): raise ValueError('Guest not found.')
        s['guests']=[g for g in gs if g['id']!=gid]; s['pins'].pop(gid,None); s['rules']=[r for r in s['rules'] if gid not in (r['a'],r['b'])]
    elif path=='table-add': ts.append(table(b,secrets.token_hex(8)))
    elif path=='table-edit':
        idx=next((i for i,t in enumerate(ts) if t['id']==tid),None)
        if idx is None: raise ValueError('Table not found.')
        ts[idx]=table(b,tid)
    elif path=='table-delete':
        if not any(t['id']==tid for t in ts): raise ValueError('Table not found.')
        s['tables']=[t for t in ts if t['id']!=tid]; s['pins']={g:t for g,t in s['pins'].items() if t!=tid}
    elif path=='rsvp':
        gs.append(guest(b,secrets.token_hex(8)))
        if s['plan'] and sum(g['rsvp'] for g in gs)<=sum(t['capacity'] for t in ts): optimize(s,True)
        else: s['plan']=None
        return
    elif path=='solve':
        for k in DEFAULT_WEIGHTS:
            if k in b: s['weights'][k]=integer(b,k,0,20,DEFAULT_WEIGHTS[k])
        optimize(s); return
    elif path=='pin':
        g=next((g for g in gs if g['id']==b.get('guest') and g['rsvp']),None); t=next((t for t in ts if t['id']==b.get('table')),None)
        if not g or not t: raise ValueError('Choose an attending guest and a valid table.')
        s['pins'][g['id']]=t['id']; optimize(s,True); return
    elif path=='unpin':
        s['pins'].pop(b.get('guest'),None)
        if s['plan']: optimize(s,True)
        return
    elif path=='clear-pins':
        s['pins']={}
        if s['plan']: optimize(s,True)
        return
    elif path=='reset': s.clear(); s.update(blank()); return
    elif path=='demo':
        g,t,r=seed.demo_wedding(); s.clear(); s.update(blank(),guests=list(map(asdict,g)),tables=list(map(asdict,t)),rules=list(map(asdict,r))); return
    else: raise LookupError('Unknown API action.')
    # Changes invalidate stale plans; pins remain except those explicitly removed.
    s['plan']=None

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def reply(self,data,status=200,cookie=None):
        raw=json.dumps(data).encode(); self.send_response(status); self.send_header('Content-Type','application/json'); self.send_header('Cache-Control','no-store'); self.send_header('Content-Length',str(len(raw)))
        if cookie: self.send_header('Set-Cookie',cookie)
        self.end_headers(); self.wfile.write(raw)
    def token(self):
        c=SimpleCookie(); c.load(self.headers.get('Cookie','')); return c['shaadi_session'].value if 'shaadi_session' in c else ''
    def account(self,db):
        return db.execute('SELECT a.id,a.name,a.email,a.state FROM accounts a JOIN sessions s ON a.id=s.account WHERE s.token=? AND s.expires>?',(hashlib.sha256(self.token().encode()).hexdigest(),int(time.time()))).fetchone()
    def static(self,head=False):
        rel=urlsplit(self.path).path.lstrip('/') or 'index.html'; p=(FRONTEND/rel).resolve()
        if not p.is_file() or FRONTEND.resolve() not in p.parents: self.send_error(404); return
        raw=p.read_bytes(); self.send_response(200); self.send_header('Content-Type',mimetypes.guess_type(p.name)[0] or 'application/octet-stream'); self.send_header('Content-Length',str(len(raw))); self.end_headers()
        if not head: self.wfile.write(raw)
    def do_HEAD(self): self.static(True)
    def do_GET(self):
        if urlsplit(self.path).path!='/api/event': self.static(); return
        with LOCK, connect() as db:
            a=self.account(db)
            if not a: self.reply({'error':'Sign in to your workspace.'},401); return
            w=studio.workspace(json.loads(a[3])); db.execute('UPDATE accounts SET state=? WHERE id=?',(json.dumps(w),a[0])); db.commit(); self.reply(studio.view(w,{'id':a[0],'name':a[1],'email':a[2]}))
    def do_POST(self):
        path=urlsplit(self.path).path
        if not path.startswith('/api/'): self.send_error(404); return
        action=path[5:]
        try:
            # Same-origin JSON mutations; reject foreign-origin browser requests.
            origin=self.headers.get('Origin')
            if origin and origin not in ('http://'+self.headers.get('Host',''),'https://'+self.headers.get('Host','')): self.reply({'error':'Origin rejected.'},403); return
            if self.headers.get('Content-Type','').split(';')[0]!='application/json': self.reply({'error':'JSON required.'},415); return
            length=int(self.headers.get('Content-Length','0'))
            if not 0<length<=1_000_000: raise ValueError('Invalid request size.')
            b=json.loads(self.rfile.read(length));
            if not isinstance(b,dict): raise ValueError('Expected an object.')
            with LOCK, connect() as db:
                if action in ('register','login'):
                    email=textfield(b,'email',254).lower(); password=b.get('password','')
                    if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email) or not isinstance(password,str) or not 8<=len(password)<=128: raise ValueError('Use a valid email and a password of 8–128 characters.')
                    if action=='register':
                        name=textfield(b,'name',80); aid=secrets.token_hex(16); salt=secrets.token_hex(16)
                        try: db.execute('INSERT INTO accounts VALUES (?,?,?,?,?,?)',(aid,email,name,salt,digest(password,salt),json.dumps(studio.workspace(blank()))))
                        except sqlite3.IntegrityError: raise ValueError('An account with this email already exists.')
                    else:
                        a=db.execute('SELECT id,salt,password FROM accounts WHERE email=?',(email,)).fetchone()
                        if not a or not hmac.compare_digest(digest(password,a[1]),a[2]): self.reply({'error':'Invalid email or password.'},401); return
                        aid=a[0]
                    token=secrets.token_urlsafe(32); db.execute('DELETE FROM sessions WHERE expires<=?',(int(time.time()),)); db.execute('INSERT INTO sessions VALUES (?,?,?)',(hashlib.sha256(token.encode()).hexdigest(),aid,int(time.time())+86400*7)); db.commit(); self.reply({'ok':True},cookie=f'shaadi_session={token}; Path=/; HttpOnly; SameSite=Strict; Max-Age=604800'+('; Secure' if os.environ.get('SHAADI_SECURE_COOKIES')=='1' else '')); return
                if action=='logout':
                    db.execute('DELETE FROM sessions WHERE token=?',(hashlib.sha256(self.token().encode()).hexdigest(),)); db.commit(); self.reply({'ok':True},cookie='shaadi_session=; Path=/; HttpOnly; SameSite=Strict; Max-Age=0'+('; Secure' if os.environ.get('SHAADI_SECURE_COOKIES')=='1' else '')); return
                a=self.account(db)
                if not a: self.reply({'error':'Sign in to your workspace.'},401); return
                w=studio.workspace(json.loads(a[3])); eid=b.get('event_id') or w['active'];
                if eid not in w['events']: raise ValueError('Event no longer exists. Refresh.')
                if action=='assistant':
                    snapshot=w['events'][eid]
                else:
                    eid=studio.mutate_extended(w,eid,action,b); db.execute('UPDATE accounts SET state=? WHERE id=?',(json.dumps(w),a[0])); db.commit(); self.reply(studio.view(w,{'id':a[0],'name':a[1],'email':a[2]},eid)); return
            if action=='assistant': self.reply(studio.assistant(snapshot,b))
        except (ValueError,TypeError,KeyError,OverflowError) as e: self.reply({'error':str(e)},400)
        except LookupError as e: self.reply({'error':str(e)},404)

def main():
    import argparse
    p=argparse.ArgumentParser(); p.add_argument('--port',type=int,default=8000); p.add_argument('--host',default='127.0.0.1'); args=p.parse_args(); print(f'Shaadi Studio -> http://{args.host}:{args.port}',flush=True); ThreadingHTTPServer((args.host,args.port),Handler).serve_forever()
if __name__=='__main__': main()
