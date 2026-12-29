"""Builds sections.json (YouCan page builder) and preview.html (local mock) from src/."""
import json,pathlib
R=pathlib.Path(__file__).parent; S=lambda n:(R/'src'/n).read_text().strip()
urls=json.loads((R/'assets/urls.json').read_text()) if (R/'assets/urls.json').exists() else {}
def subst(t,u): return t.replace('{{LOGO}}',u.get('logo','assets/logo-word.webp')).replace('{{HERO}}',u.get('hero','assets/hero-pocket.webp')).replace('{{HERO_H}}',str(H))
from PIL import Image
H=Image.open(R/'assets/hero-pocket.webp').height
def html(i,l,f,css='{ }',u=urls): return {'id':i,'name':'html-editor','label':l,'blocks':{'parameters':{'htmlText':subst(S(f),u)},'style':{'is-full-width':True,'css-content':css}}}
def secs(u):
    return [html('aq-top','الهيدر والستايل','top.html',S('style.css'),u),html('aq-hero','الواجهة','hero.html',S('hero.css'),u),html('aq-products','عنوان المنتجات','products.html',u=u),
    {'id':'aq-grid','name':'feature-collection-grid','label':'شبكة المنتجات','blocks':{'parameters':{'category-id':'01a2ba0b-757c-7e35-afa7-4805fed4ebd5','carousel-on-mobile':False,'product-count':12,'columns':4,'mobile-columns':2,'horizontal-gap':12,'vertical-gap':12},'style':{'width':'page','alignment':'right','gap':0}},
     'children':[{'id':'aq-card','name':'feature-collection-product-card','blocks':{'style':{'vertical-gap':0}},'children':[{'id':'aq-media','name':'product-card-media','blocks':{'style':{'aspect-ratio':'square'}}},{'id':'aq-name','name':'product-title','blocks':{'parameters':{'level':'h3'},'style':{'max-width':'none','text-alignment':'right','text-color':'#111827'}}},{'id':'aq-price','name':'product-price','blocks':{'parameters':{'show-sale-first':True},'style':{'text-alignment':'right','text-color':'#2563EB'}}}]}]},
    html('aq-soon','رسالة مؤقتة (تختفي مع أول منتج)','soon.html',u=u),html('aq-steps','كيفاش تطلب','steps.html',u=u),html('aq-foot','الفوتر وشريط الهاتف','foot.html',u=u)]
(R/'sections.json').write_text(json.dumps(secs(urls),ensure_ascii=False,indent=1))
def mock(n):
    if not n: return ''
    P=[('هاتف تجريبي 1','24500 د.ج','27000 د.ج'),('هاتف تجريبي باسم طويل باش نشوفو سطرين 128GB','31900 د.ج',''),('إكسسوار تجريبي','1800 د.ج',''),('هاتف تجريبي 4','118000 د.ج','125000 د.ج')]
    im="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 300 300'><rect x='95' y='30' width='110' height='240' rx='20' fill='%23cbd5e1'/><rect x='102' y='37' width='96' height='226' rx='14' fill='%2394a3b8'/></svg>"
    c=''.join(f"""<div><a href="/products/x" style="position:absolute;inset:0;z-index:3"></a><div id="aq-card"><div id="aq-media"><img style="width:100%;aspect-ratio:1;display:block" src="{im}"></div><div id="aq-name"><h3>{a}</h3></div><div id="aq-price"><div class="product-price-amounts"><span>{b}</span>{f'<del class="product-price-compare-at">{o}</del>' if o else ''}</div></div></div></div>""" for a,b,o in P)
    return f'<div id="aq-grid"><style>.g{{display:grid;grid-template-columns:1fr 1fr;gap:12px}}@media(min-width:1000px){{.g{{grid-template-columns:repeat(4,1fr)}}}}</style><div class="g">{c}</div></div>'
for n,name in ((1,'preview.html'),(0,'preview-empty.html')):
    b=''
    for s in secs({}):
        b+= mock(n) if s['id']=='aq-grid' else f"<div id=\"{s['id']}\"><div>{s['blocks']['parameters']['htmlText']}</div></div>"
    (R/name).write_text(f"<!doctype html><html lang=ar dir=rtl><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><style>body{{margin:0}}#aq-top {S('style.css')}</style><body>{b}")
