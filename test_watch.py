from watch import update,extract,sync_playwright
s={}
assert [bool(update(s,x,10000,i)) for i,x in enumerate([11000,10000,9000,12000,9500])]==[False,True,False,False,True]
assert update(s,None,10000,8) and len(s['history'])==5
assert not update(s,9000,10000,3000000) and len(s['history'])==1
with sync_playwright() as pw:
    b=pw.chromium.launch(channel=__import__('os').getenv('BROWSER_CHANNEL') or None)
    page=b.new_page()
    for html,value in [('<span id="jd-price">￥1,299.50</span>',129950),('<div class="J-p-123">99</div><div id="jd-price">100</div>',None),('请登录',None)]:
        page.set_content(html)
        assert extract(page,'123')==value
    b.close()
print('PASS')
