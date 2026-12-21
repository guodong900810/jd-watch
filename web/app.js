const $=id=>document.getElementById(id)
let rows=[]
const show=s=>$('message').textContent=s
function render(){
 $('count').textContent='我的清单 · '+rows.length
 $('list').innerHTML=rows.length?'':'<div id="empty">还没有添加酒款<p>粘贴京东商品详情页链接，设置整件商品的目标价。</p></div>'
 for(const row of rows){
 const el=document.createElement('article')
 el.innerHTML='<div><a target="_blank" rel="noopener"></a><p></p></div><b></b><button>编辑</button><button>删除</button>'
 el.querySelector('a').href='https://item.jd.com/'+row.sku+'.html'
 el.querySelector('a').textContent=row.name
 const last=row.last
 el.querySelector('p').textContent=[row.error,row.failed?'连续读价失败 '+row.failed+' 次':'',last?'上次 ¥'+(last[1]/100).toFixed(2)+' · '+new Date(last[0]*1000).toLocaleString()+' · 30天最低 ¥'+(row.low/100).toFixed(2)+' · 均价 ¥'+(row.avg/100).toFixed(2):'暂无报价'].filter(Boolean).join(' · ')
 el.querySelector('b').textContent='目标 ¥'+Number(row.target).toFixed(2)
 el.querySelector('button').onclick=()=>{$('link').value=row.sku;$('wine').value=row.name;$('price').value=row.target;$('price').focus();show('提交相同编号会更新原商品。')}
 el.lastChild.onclick=()=>{if(confirm('删除 '+row.name+'？'))post({op:'delete',sku:row.sku})}
 $('list').append(el)
 }
}
$('add').onsubmit=e=>{
 e.preventDefault()
 const v=$('link').value.trim(),sku=/^\d+$/.test(v)?v:v.match(/https?:\/\/item\.(?:m\.)?jd\.com\/(?:product\/)?(\d+)\.html(?:[?#\s]|$)/i)?.[1]
 if(!sku)return show('请打开短链接，复制商品详情页完整地址，或填写商品编号。')
 const item={sku,name:$('wine').value.trim()||'京东商品 '+sku,target:Number($('price').value)}
 post({op:'save',...item})
}
async function refresh(){
 try{
 const r=await fetch('/api')
 if(!r.ok)throw Error()
 const d=await r.json()
 rows=d.rows
 $('status').textContent='每 5 分钟检查 · '+d.status+(d.configured?'':' · 未配置通知')
 render()
 }catch{$('status').textContent='连接失败，请刷新页面重新登录'}
}
async function post(data){
 try{
 const r=await fetch('/api',{method:'POST',headers:{'Content-Type':'application/json','X-Watch':'1'},body:JSON.stringify(data)})
 show(await r.text())
 if(r.ok&&data.op==='save')$('add').reset()
 await refresh()
 }catch{show('请求失败，请检查网络')}
}
$('settings').onclick=()=>post({op:'test'})
$('download').onclick=()=>post({op:'scan'})
refresh()
setInterval(refresh,15000)
