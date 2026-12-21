import json, os, re, secrets, threading, time, logging
from pathlib import Path
from flask import Flask, request, abort
from waitress import serve
import watch

root = Path(__file__).resolve().parent
for line in (root/'.env').read_text().splitlines() if (root/'.env').exists() else []:
    if '=' in line and not line.startswith('#'):
        key, value = line.split('=',1)
        os.environ.setdefault(key.strip(), value.strip())
password = os.getenv('ADMIN_PASSWORD','')
if len(password)<12:
    raise SystemExit('请先在 .env 设置至少 12 位的 ADMIN_PASSWORD')
app = Flask(__name__,static_folder='web')
app.config.update(MAX_CONTENT_LENGTH=8192)
path = Path(os.getenv('DATA_FILE',root/'data.json'))
items = json.loads(path.read_text()) if path.exists() else {}
lock = threading.RLock()
wake = threading.Event()
interval = 300
status = '等待首次检查'
configured = bool(os.getenv('PUSHPLUS_TOKEN') or all(os.getenv(k) for k in ('SMTP_HOST','SMTP_USER','SMTP_PASS')))

def persist():
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(items,ensure_ascii=False))
    tmp.replace(path)

@app.before_request
def auth():
    a=request.authorization
    if not a or a.type!='basic' or a.username!='admin' or not secrets.compare_digest((a.password or '').encode(), password.encode()):
        return '请登录',401,{'WWW-Authenticate':'Basic realm="JD Watch"'}
    if request.method=='POST' and request.headers.get('X-Watch')!='1':
        abort(403)

@app.after_request
def protect(r):
    r.headers['Cache-Control']='no-store'
    r.headers['X-Frame-Options']='DENY'
    r.headers['Content-Security-Policy']="default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'"
    return r

@app.get('/')
def home():
    return app.send_static_file('index.html')

@app.get('/api')
def listing():
    with lock:
        rows=[]
        for i in items.values():
            h=[x for x in i.get('history',[]) if x[0]>=time.time()-2592000]
            prices=[x[1] for x in h]
            rows.append(dict(sku=i['sku'],name=i['name'],target=i['target']/100,
                failed=i.get('failed',0),last=h[-1] if h else None,error=i.get('error',''),
                low=min(prices) if h else None,avg=sum(prices)/len(h) if h else None))
        return dict(rows=rows,status=status,configured=configured)

@app.post('/api')
def change():
    d=request.get_json()
    if not isinstance(d,dict): abort(400)
    op=d.get('op')
    if op=='test':
        if not configured: return '尚未配置通知',400
        try: watch.send('酒价簿测试通知')
        except Exception: return '发送失败，请检查通知配置和网络',502
        return '测试已提交，请检查收件端'
    if op=='scan':
        wake.set()
        return '已请求检查'
    sku=str(d.get('sku',''))
    if not re.fullmatch('[0-9]{1,20}',sku): abort(400)
    with lock:
        if op=='delete':
            items.pop(sku,None)
        elif op=='save':
            name=d.get('name')
            value=str(d.get('target'))
            if not isinstance(name,str) or not 1<=len(name)<=80 or not re.fullmatch(r'[0-9]{1,8}(?:\.[0-9]{1,2})?',value) or float(value)<=0:
                return '请核对名称和目标价',400
            item=items.setdefault(sku,dict(sku=sku))
            item.update(name=name,target=round(float(value)*100),version=time.time_ns())
        else: abort(400)
        persist()
    if op=='save': wake.set()
    return '已保存'

def record(sku,version,p):
    with lock:
        i=items.get(sku)
        if not i or i['version']!=version: return
        old=i.get('hit')
        msg=watch.update(i,p,i['target'],int(time.time()))
        body=i['name']+'\n'+msg+'\nhttps://item.jd.com/'+sku+'.html'
        if not msg or not configured:
            if not configured: i['hit']=None
            persist()
            return
    try:
        watch.send(body)
        error=''
    except Exception:
        error='通知失败，请检查配置'
    with lock:
        if items.get(sku) is i and i['version']==version:
            i['error']=error
            if error: i['hit']=old
            persist()

def scan():
    with lock:
        batch=[(s,i['version']) for s,i in items.items()]
    if not batch: return
    with watch.sync_playwright() as pw:
        b=pw.chromium.launch(channel=os.getenv('BROWSER_CHANNEL') or None)
        for sku,version in batch:
            page=b.new_page(locale='zh-CN')
            try:
                p=watch.fetch(page,sku,'https://item.jd.com/'+sku+'.html')
            except Exception as e:
                logging.warning('%s %s',sku,type(e).__name__)
                p=None
            finally: page.close()
            record(sku,version,p)
        b.close()

def worker():
    global status
    while True:
        wake.clear()
        start=time.monotonic()
        status='检查中'
        try:
            scan()
            status='上轮完成 '+time.strftime('%H:%M:%S %Z')
        except Exception:
            logging.exception('检查异常')
            status='检查异常，请查看服务日志'
        wake.wait(max(0,interval-(time.monotonic()-start)))

if __name__=='__main__':
    os.umask(0o077)
    threading.Thread(target=worker,daemon=True).start()
    serve(app,host='127.0.0.1',port=int(os.getenv('PORT','8787')))
