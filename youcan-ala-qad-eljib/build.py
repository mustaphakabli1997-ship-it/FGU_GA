"""Builds sections.json (YouCan page builder) and preview.html (local mock) from src/."""
import json,pathlib
R=pathlib.Path(__file__).parent; S=lambda n:(R/'src'/n).read_text().strip()
urls=json.loads((R/'assets/urls.json').read_text()) if (R/'assets/urls.json').exists() else {}
def subst(t,u): return t.replace('{{LOGO}}',u.get('logo','assets/logo-word.webp')).replace('{{HERO}}',u.get('hero','assets/hero-pocket.webp')).replace('{{DESK}}',u.get('desk','assets/lamp-desk.webp')).replace('{{BEDROOM}}',u.get('bedroom','assets/lamp-bedroom.webp')).replace('{{STUDIO}}',u.get('studio','assets/lamp-studio.webp')).replace('{{HERO_H}}',str(H)).replace('{{BAR}}',S('bar.html'))
from PIL import Image
H=Image.open(R/'assets/hero-pocket.webp').height
def html(i,l,f,css='{ }',u=urls): return {'id':i,'name':'html-editor','label':l,'blocks':{'parameters':{'htmlText':subst(S(f),u)},'style':{'is-full-width':True,'css-content':css}}}
PID='01a2bf4b-d81b-7028-94d5-c395e8d8e638'; CAT='01a2bf4b-aa12-7b3b-a4d7-b69daadf343b'; PAGE='/pages/rgb-lamp'
n=lambda i,name,kids=None,**b:{'id':i,'name':name,'blocks':b,**({'children':kids} if kids else {})}
def show():
    x=n('aq-show','feature-product',[n('aq-spics','product-media',parameters={'arrows-style':'chevrons','icon-background-style':'circle'},style={'aspect-ratio':'square'}),
     n('aq-sinfo','group',[n('aq-stitle','product-title',parameters={'level':'h2'},style={'max-width':'none','text-alignment':'right','font-size':24,'text-color':'#101827'}),
      n('aq-stext','text',parameters={'content':'<p>إضاءة بألوان متعددة، ساعة رقمية بأرقام كبيرة، ومكان تضع عليه هاتفك.</p>'},style={'max-width':'none','text-alignment':'right','font-size':16}),
      n('aq-sprice','product-price',parameters={'show-sale-first':True},style={'text-alignment':'right','font-size':30,'text-color':'#2563EB'}),
      n('aq-sbtn','button',parameters={'label':'اطلب الآن','type':'external-link','target-external-section':PAGE},style={'accent-color':'#2563EB','font-size':18})],style={'alignment':'right','gap':8,'width-mode':'fill'})],
     parameters={'product-id':PID},style={'width':'page','media-position':'right','gap':0,'padding-top':0,'padding-bottom':0}); x['label']='عرض المنتج الرئيسي'; return x
def secs(u):
    return [html('aq-top','الهيدر والستايل','top.html',S('style.css'),u),html('aq-hero','الواجهة','hero.html',S('hero.css'),u),html('aq-products','عنوان المنتجات','products.html',u=u),show(),
    {'id':'aq-grid','name':'feature-collection-grid','label':'شبكة المنتجات','blocks':{'parameters':{'category-id':CAT,'carousel-on-mobile':False,'product-count':12,'columns':4,'mobile-columns':2,'horizontal-gap':12,'vertical-gap':12},'style':{'width':'page','alignment':'right','gap':0}},
     'children':[{'id':'aq-card','name':'feature-collection-product-card','blocks':{'style':{'vertical-gap':0}},'children':[{'id':'aq-media','name':'product-card-media','blocks':{'style':{'aspect-ratio':'square'}}},{'id':'aq-name','name':'product-title','blocks':{'parameters':{'level':'h3'},'style':{'max-width':'none','text-alignment':'right','text-color':'#111827'}}},{'id':'aq-price','name':'product-price','blocks':{'parameters':{'show-sale-first':True},'style':{'text-alignment':'right','text-color':'#101827'}}}]}]},
    html('aq-soon','رسالة مؤقتة (تختفي مع أول منتج)','soon.html',u=u),html('aq-life','الاستعمال اليومي','life.html',u=u),html('aq-steps','كيفاش تطلب','steps.html',u=u),html('aq-brand','تعريف المتجر','brand.html',u=u),html('aq-foot','الفوتر وشريط الهاتف','foot.html',u=u)]
(R/'sections.json').write_text(json.dumps(secs(urls),ensure_ascii=False,indent=1))
def mock(n):
    if not n: return ''
    P=[('هاتف تجريبي 1','24500 د.ج','27000 د.ج'),('هاتف تجريبي باسم طويل باش نشوفو سطرين 128GB','31900 د.ج',''),('إكسسوار تجريبي','1800 د.ج',''),('هاتف تجريبي 4','118000 د.ج','125000 د.ج')]
    im="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 300 300'><rect x='95' y='30' width='110' height='240' rx='20' fill='%23cbd5e1'/><rect x='102' y='37' width='96' height='226' rx='14' fill='%2394a3b8'/></svg>"
    c=''.join(f"""<div><a href="/products/x" style="position:absolute;inset:0;z-index:3"></a><div id="aq-card"><div id="aq-media"><img style="width:100%;aspect-ratio:1;display:block" src="{im}"></div><div id="aq-name"><h3>{a}</h3></div><div id="aq-price"><div class="product-price-amounts"><span>{b}</span>{f'<del class="product-price-compare-at">{o}</del>' if o else ''}</div></div></div></div>""" for a,b,o in P)
    return f'<div id="aq-grid"><style>.g{{display:grid;grid-template-columns:1fr 1fr;gap:12px}}@media(min-width:1000px){{.g{{grid-template-columns:repeat(4,1fr)}}}}</style><div class="g">{c}</div></div>'
for cnt,name in ((1,'preview.html'),(0,'preview-empty.html')):
    b=''
    for s in secs({}):
        b+= mock(cnt) if s['id']=='aq-grid' else '' if s['id']=='aq-show' else f"<div id=\"{s['id']}\"><div>{s['blocks']['parameters']['htmlText']}</div></div>"
    (R/name).write_text(f"<!doctype html><html lang=ar dir=rtl><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><style>body{{margin:0}}#aq-top {S('style.css')}</style><body>{b}")
# Product page template (hidden page): same header/footer, YouCan feature-product + real order form.
slim='\n'.join(l for l in S('style.css').split('\n') if l.startswith('@media') or not any(k in l for k in('aq-grid','aq-stage','aq-deal','aq-hd','aq-box','aq-promo','aq-hero .','aq-products{','aq-products .','aq-bar','aq-up','view()','animation')))
B='#2563EB'
item=n('aq-item','feature-product',[
 n('aq-pics','product-media',parameters={'zoom-enabled':True,'arrows-style':'chevrons','icon-background-style':'circle'},style={'aspect-ratio':'square','corner-radius':0}),
 n('aq-info','group',[
  n('aq-ptitle','product-title',parameters={'level':'h1'},style={'max-width':'none','text-alignment':'right','font-size':26,'text-color':'#101827'}),
  n('aq-pprice','product-price',parameters={'show-sale-first':True},style={'text-alignment':'right','font-size':26,'text-color':B}),
  n('aq-lead','text',parameters={'content':'<p>مصباح بتصميم دائري مفتوح، إضاءته بألوان متعددة، وفي وسطه ساعة رقمية بأرقام كبيرة.</p>'},style={'max-width':'none','text-alignment':'right','font-size':16}),
  n('aq-vars','product-variants-picker',style={'alignment':'right','selected-color':B,'text-color':'#101827'}),
  n('aq-buy','product-buy-buttons',[n('aq-form','express-checkout',[
    n('aq-formhead','header-block',[n('aq-formh','heading',parameters={'content':'<p>اطلب الآن وادفع عند الاستلام</p>'},style={'font-size':20}),n('aq-formt','text',parameters={'content':'<p>أدخل معلوماتك وسنتصل بك لتأكيد الطلب.</p>'})],style={'alignment':'right','gap':2}),
    n('aq-fields','express-checkout-fields',style={'gap':12,'input-focus-border-color':B,'input-corner-radius':14})],
    parameters={'layout-mode':'inline','button-text':'اطلب الآن | Commander maintenant'},style={'button-background-color':B,'button-border-color':B,'button-hover-background-color':'#1D4ED8','button-hover-border-color':'#1D4ED8','button-corner-radius':16})],parameters={'stack-buttons':True},style={'full-width':True})],style={'alignment':'right','gap':14,'width-mode':'fill'})],
 parameters={'product-id':PID},style={'width':'page','media-position':'right','gap':40,'padding-top':14,'padding-bottom':30,'css-content':S('product.css')})
item['label']='المنتج (بدّل المنتج من هنا)'
foot=html('aq-foot','الفوتر','foot.html'); foot['blocks']['parameters']['htmlText']=foot['blocks']['parameters']['htmlText'].replace(S('bar.html'),'')
top=html('aq-top','الهيدر والستايل','top.html',slim); top['blocks']['parameters']['htmlText']=top['blocks']['parameters']['htmlText'].replace("href='#aq-products'","href='/#aq-products'").replace(" class='on'",'')
(R/'product-sections.json').write_text(json.dumps([top,item,html('aq-sure','ضمانات','sure.html'),html('aq-more','تفاصيل المنتج والشراء','more.html'),foot],ensure_ascii=False,indent=1))
