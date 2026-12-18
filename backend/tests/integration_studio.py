import os,sys,tempfile,threading,json,urllib.request,urllib.error,http.cookiejar
os.environ.pop('GROQ_API_KEY',None); os.environ.pop('GROQ_MODEL',None); tmp=tempfile.TemporaryDirectory(); os.environ['SHAADI_DB']=tmp.name+'/test.sqlite3';sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1]))
from seating.api import Handler,ThreadingHTTPServer
server=ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start();base='http://127.0.0.1:'+str(server.server_port)
def client():
    o=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    def call(path,b=None,code=200):
        req=urllib.request.Request(base+'/api/'+path,data=None if b is None else json.dumps(b).encode(),headers={'Content-Type':'application/json'})
        try:
            with o.open(req) as r: assert r.status==code;return json.load(r)
        except urllib.error.HTTPError as e:
            data=json.load(e);assert e.code==code,(path,e.code,data);return data
    return call
c=client();c('event',code=401);c('register',{'name':'Tester','email':'test@example.com','password':'password123'});d=c('event');eid=d['event_id'];assert not d['guests'];
def post(p,b={}):return c(p,{'event_id':eid,**b})
d=post('guest-bulk',{'guests':[{'name':'Asha Sharma','family':'Sharma','status':'Confirmed','side':'Bride','diet':'Vegan'},{'name':'Ravi Sharma','family':'Sharma','status':'Confirmed'},{'name':'Nina Jain','status':'Pending'}]});a,b,n=[g['id'] for g in d['guests']];assert d['guests'][0]['diet']=='Vegan' and not d['guests'][2]['rsvp'];d=post('table-add',{'name':'One','capacity':2});t=d['tables'][0]['id'];d=post('table-add',{'name':'Two','capacity':2});d=post('rule-add',{'a':a,'b':b,'kind':'apart','weight':50});d=post('compare');assert len(d['alternatives'])==4 and all(not x['plan']['hard_violations'] for x in d['alternatives']);d=post('plan-apply',{'id':d['alternatives'][0]['id']});assert d['plan']['assignment'][a]!=d['plan']['assignment'][b];
res=post('assistant',{'prompt':'Seat Asha Sharma and Ravi Sharma together'});assert res['proposals'][0]['kind']=='together';d=post('rules-apply',{'proposals':res['proposals']});assert d['rules'][0]['kind']=='together' and d['plan'] is None;d=post('solve');assert d['plan'];
d=post('layout-save',{'revision':0,'positions':{t:{'x':40,'y':50,'rotation':30,'scale':1.2}},'decor':[],'width':30,'length':25,'grid':True,'snap':True});assert d['layout']['positions'][t]['rotation']==30;c('layout-save',{'event_id':eid,'revision':0},code=400)
d=post('budget-set',{'amount':100000});d=post('expense-add',{'name':'Flowers','estimated':10000,'actual':9000,'paid':4000});d=post('vendor-add',{'name':'Decorator','cost':10000,'status':'Booked'});d=post('timeline-add',{'name':'Ceremony','date':'2027-02-03','time':'12:00','status':'Pending'});assert len(d['expenses'])==len(d['vendors'])==len(d['timeline'])==1
new=post('event-create',{'name':'Haldi','copy_guests':True});ne=new['event_id'];assert len(new['guests'])==3 and not new['tables'] and not new['expenses'];d=post('event-switch',{'id':eid});assert len(d['tables'])==2 and d['budget']==100000
c2=client();c2('login',{'email':'test@example.com','password':'password123'});assert c2('event')['layout']['positions'][t]['rotation']==30;c3=client();c3('register',{'name':'Other','email':'other@example.com','password':'password123'});c3('event-switch',{'id':eid},code=400);assert not c3('event')['guests'];print('API integration passed: accounts, events, guests, rules, comparison, AI fallback, layout conflict and cross-session persistence, finance, vendors, timeline')

server.shutdown(); server.server_close(); tmp.cleanup()
