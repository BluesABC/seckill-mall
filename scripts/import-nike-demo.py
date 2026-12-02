"""从已保存的Nike官网列表导入本地演示商品，不覆盖现有库存。"""
import json,re,urllib.request,io,time,argparse
from pathlib import Path
from bs4 import BeautifulSoup
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser();parser.add_argument('--base',default='http://127.0.0.1:18891');parser.add_argument('--env',default='build/wsl/support-lab.env');parser.add_argument('--limit',type=int,default=36);args=parser.parse_args()
base=args.base
env=dict(line.split('=',1) for line in (ROOT/args.env).read_text(encoding='utf-8').splitlines() if '=' in line and not line.startswith('#'))
def call(path,body=None,token=None):
 h={'Content-Type':'application/json'}
 if token:h['Authorization']='Bearer '+token
 req=urllib.request.Request(base+path,data=json.dumps(body).encode() if body is not None else None,headers=h,method="PATCH" if path.startswith("/api/admin/skus/") else None)
 with urllib.request.urlopen(req,timeout=40) as r:return json.load(r)
page=urllib.request.urlopen('https://www.nike.com.cn/w/shoes-y7ok',timeout=45).read().decode('utf-8')
soup=BeautifulSoup(page,'html.parser')
assets=ROOT/'src/web/public/assets/nike';assets.mkdir(parents=True,exist_ok=True)
records=json.loads((ROOT/'docs/NIKE-SOURCES.json').read_text(encoding='utf8'));seen={p['title'] for p in records}
for card in soup.select('.product-card'):
 title=card.select_one('.product-card__title').get_text(strip=True)
 if title in seen:continue
 seen.add(title)
 img=card.select_one('img');link=card.select_one('a[href]')['href']
 if not img or not img.get('src'):continue
 name=link.rstrip('/').split('/')[-1]+'.webp'
 data=urllib.request.urlopen(img['src'],timeout=40).read()
 image=Image.open(io.BytesIO(data)).convert('RGB');image.save(assets/name,'WEBP',quality=82,method=6)
 subtitle=card.select_one('.product-card__subtitle').get_text(strip=True)
 category='跑步' if '跑步' in subtitle else '篮球' if '篮球' in subtitle else '训练' if '训练' in subtitle else '休闲'
 records.append(dict(title=title,subtitle=subtitle,category=category,imageUrl='/assets/nike/'+name,source=link,sourceImage=img['src']))
 if len(records)>=args.limit:break
(ROOT/'docs/NIKE-SOURCES.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf8')
token=call('/api/auth/login',{'username':env.get('MALL_ADMIN_USERNAME','admin'),'password':env['MALL_ADMIN_PASSWORD']})['token']
existing=set();page=0
while True:
 result=call('/api/goods/catalog?size=48&page='+str(page))
 existing.update(x['title'] for x in result['items'])
 if not result['hasMore']:break
 page+=1
for p in records:
 if p['title'] in existing:continue
 g=call('/api/admin/goods',{'title':p['title'],'description':p['subtitle']+'。Nike官网图片，本地学习演示；价格、库存、尺码为虚拟配置，非官方销售。','imageUrl':p['imageUrl'],'priceFen':'99900','stock':'30'},token)
 call('/api/admin/skus/'+g['skuId'],{'sizeEu':'38','category':p['category'],'colorway':'官网展示配色'},token)
 for size in ['39','40','41','42','43','44','45']:
  call('/api/admin/goods/'+g['goodsId']+'/skus',{'sizeEu':size,'stock':'20'},token)
 print('Added',p['title'])
print('Selected',len(records))

