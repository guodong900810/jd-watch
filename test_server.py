import tempfile,os,secrets
from unittest.mock import patch
with tempfile.TemporaryDirectory() as d:
    os.environ.update(ADMIN_PASSWORD=secrets.token_hex(16),DATA_FILE=d+'/data.json')
    import server as s
    c=s.app.test_client()
    auth=('admin',s.password)
    def post(**kw):
        return c.post('/api',json=kw,auth=auth,headers={'X-Watch':'1'})
    assert c.get('/').status_code==401
    assert c.get('/',auth=auth).status_code==200
    assert c.get('/web/app.js',auth=auth).status_code==200
    assert c.post('/api',auth=auth,json={}).status_code==403
    assert post(op='save',sku='abc').status_code==400
    assert post(op='save',sku='123',name='测试酒',target=99).status_code==200
    v=s.items['123']['version']
    s.configured=True
    with patch.object(s.watch,'send') as send:
        for p in [10000,9900,9800,11000,9800]:
            s.record('123',v,p)
        assert send.call_count==2
    assert c.get('/api',auth=auth).json['rows'][0]['low']==9800
    assert post(op='delete',sku='123').status_code==200 and not s.items
print('API PASS')
