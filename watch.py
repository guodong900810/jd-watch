import json, os, re, smtplib, ssl, time, sys
from email.message import EmailMessage
from pathlib import Path
from urllib.request import Request, urlopen
from playwright.sync_api import sync_playwright

env = os.environ
def send(body):
    title = '京东酒价提醒'
    if env.get('PUSHPLUS_TOKEN'):
        data = dict(token=env['PUSHPLUS_TOKEN'], title=title, content=body, template='txt')
        req = Request('https://www.pushplus.plus/send',json.dumps(data).encode(),{'Content-Type':'application/json'})
        with urlopen(req,timeout=20) as res:
            if json.load(res)['code'] != 200:
                raise RuntimeError('推送失败，请检查 PushPlus 配置')
    else:
        msg = EmailMessage()
        msg['From'] = env['SMTP_USER']
        msg['To'] = env.get('MAIL_TO') or msg['From']
        msg['Subject'] = title
        msg.set_content(body)
        with smtplib.SMTP_SSL(env['SMTP_HOST'],465,context=ssl.create_default_context(),timeout=20) as smtp:
            smtp.login(msg['From'],env['SMTP_PASS'])
            smtp.send_message(msg)

def extract(page,sku):
    selector = f'.summary-price .p-price .price, .J-p-{sku}, #jd-price, #price .price, [class*="priceWrap"] [class*="priceNum"]'
    texts = page.locator(selector).evaluate_all('els=>els.filter(e=>e.checkVisibility({visibilityProperty:true,opacityProperty:true})).map(e=>e.innerText.trim())')
    values = {round(float(m[1].replace(',',''))*100) for t in texts
              if (m:=re.fullmatch(r'[¥￥]?\s*((?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,2})?)\s*元?',t))}
    return values.pop() if len(values)==1 else None

def fetch(page,sku,url):
    page.goto(url,wait_until='domcontentloaded',timeout=30000)
    last = None
    for _ in range(6):
        page.wait_for_timeout(2000)
        if page.url.split('?')[0].split('#')[0]!=url:
            return None
        p = extract(page,sku)
        if p and p==last:
            return p
        last = p

def update(s,p,target,now):
    if not p:
        s['failed']=s.get('failed',0)+1
        return '未能读取公开价格，请检查商品、登录要求或页面变化' if s['failed'] in (1,3) else ''
    s['failed']=0
    h = s['history'] = [row for row in s.get('history',[]) if row[0]>=now-2592000]
    h.append([now,p])
    prices=[row[1] for row in h]
    stats=f'现价 ¥{p/100:.2f}，目标 ¥{target/100:.2f}，近30天已记录 {len(h)} 次，最低 ¥{min(prices)/100:.2f}，均价 ¥{sum(prices)/len(h)/100:.2f}'
    print(stats)
    alert=p<=target and s.get('hit')!=target
    s['hit']=target if p<=target else None
    return stats if alert else ''
