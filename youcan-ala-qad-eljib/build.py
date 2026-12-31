"""Builds the YouCan page-builder sections from src/.
home.json / item.json hold what is sent to YouCan; with --dev DIR it also writes
DIR/dev-home.html and DIR/dev-item.html: the same blocks on top of real YouCan markup
(s-home.html / s-item.html snapshots), with images read from DIR/out/."""
import json, pathlib, re, sys
R = pathlib.Path(__file__).parent
S = lambda n: (R / 'src' / n).read_text().strip()
URL = json.loads((R / 'assets/urls.json').read_text())
CDN = 'https://cdn.jsdelivr.net/npm/'
PID = '01a2bf4b-d81b-7028-94d5-c395e8d8e638'      # the lamp
CAT = '01a2bf4b-aa12-7b3b-a4d7-b69daadf343b'      # الإكسسوارات
PAGE = {'home': '01a2bf25-8bdc-7133-952b-9acc1449bc38', 'item': '01a2bf37-5b55-7dce-ac9e-b2769a6d67ef'}
ORDER = '/pages/rgb-lamp#aq-form'
CTA = 'اطلب الآن | Commander maintenant'
COD = 'تدفع عند الاستلام', 'التوصيل حسب الولاية'      # beside the price on both pages
LAND = '(min-width:600px) and (max-width:999px) and (max-height:500px)'      # a phone held sideways

# ---- blocks: ours (html) and YouCan's own ----
def block(i, name, params=None, style=None, kids=None):
    b = {k: v for k, v in (('parameters', params), ('style', style)) if v}
    return {'name': name, 'id': i, 'blocks': b, **({'children': kids} if kids else {})}
own = lambda i: block(i, 'html-editor', {'htmlText': f'<i>{i}</i>'}, {'is-full-width': True})
product = lambda i, kids: block(i, 'feature-product', {'product-id': PID}, {'width': 'full', 'media-position': 'right', 'gap': 0, 'padding-top': 0, 'padding-bottom': 0}, kids)
group = lambda i, kids, **st: block(i, 'group', None, {'alignment': 'right', 'gap': 0, 'width-mode': 'fill', **st}, kids)
RT = {'max-width': 'none', 'text-alignment': 'right'}
title = lambda i, level: block(i, 'product-title', {'level': level}, RT)
price = lambda i: block(i, 'product-price', {'show-sale-first': True}, {'width': 'fit', 'text-alignment': 'right'})
text = lambda i, *lines: block(i, 'text', {'content': ''.join(f'<p>{x}</p>' for x in lines)}, RT)
head = lambda i, t: block(i, 'heading', {'content': f'<p>{t}</p>', 'level': 'h2'}, RT)
def button(i, label, to):
    return block(i, 'button', {'label': label, 'type': 'external-link', 'target-external-section': to})
gallery = lambda i, zoom: block(i, 'product-media', {'zoom-enabled': zoom, 'arrows-style': 'chevrons', 'icon-background-style': 'circle', 'pagination': 'dots'},
                                {'aspect-ratio': 'square', 'media-fit': 'cover', 'corner-radius': 0})
bar = lambda to: product('aq-buy', [group('aq-bin', [title('aq-btitle', 'p'), price('aq-bprice'), button('aq-bbtn', 'اطلب الآن', to)], direction='row')])

SECTIONS = {
    'home': lambda: [
        own('aq-top'), own('aq-hero'),
        product('aq-show', [gallery('aq-spics', False), group('aq-sinfo', [
            title('aq-stitle', 'h2'),
            text('aq-stext', 'إضاءة بألوان متعددة، ساعة رقمية بأرقام كبيرة، ومكان تضع عليه هاتفك.'),
            price('aq-sprice'), text('aq-scod', *COD), button('aq-sbtn', 'اطلب الآن', ORDER), button('aq-sbtn2', 'شاهد كل التفاصيل', '/pages/rgb-lamp')])]),
        block('aq-grid', 'feature-collection-grid', {'category-id': CAT, 'carousel-on-mobile': False, 'product-count': 12, 'columns': 4, 'mobile-columns': 2, 'horizontal-gap': 12, 'vertical-gap': 30}, {'width': 'page', 'alignment': 'right', 'gap': 0}, [
            head('aq-gridh', 'الإكسسوارات'),
            block('aq-card', 'feature-collection-product-card', None, {'vertical-gap': 0}, [block('aq-media', 'product-card-media', None, {'aspect-ratio': 'square'}), title('aq-name', 'h3'), price('aq-price'), text('aq-cta', 'اطلب الآن')])]),
        own('aq-pocket'), own('aq-ask'), bar(ORDER), own('aq-foot')],
    'item': lambda: [
        own('aq-top'),
        product('aq-item', [gallery('aq-pics', True), group('aq-info', [
            title('aq-ptitle', 'h1'),
            group('aq-prow', [price('aq-pprice'), text('aq-pcod', *COD)], direction='row', gap=16),
            text('aq-lead', 'قوس مضيء بألوان متدرجة، ساعة رقمية بأرقام كبيرة، وسطح تضع عليه هاتفك. للمكتب أو بجانب السرير.'),
            block('aq-vars', 'product-variants-picker', None, {'alignment': 'right', 'selected-color': '#2563EB', 'text-color': '#101827'}),
            block('aq-buy0', 'product-buy-buttons', {'stack-buttons': True}, {'full-width': True}, [
                block('aq-form', 'express-checkout', {'layout-mode': 'inline', 'button-text': CTA},
                      {'button-background-color': '#2563EB', 'button-border-color': '#2563EB', 'button-hover-background-color': '#1D4ED8', 'button-hover-border-color': '#1D4ED8', 'button-corner-radius': 999}, [
                    block('aq-formhead', 'header-block', None, {'alignment': 'right', 'gap': 2}, [
                        block('aq-formh', 'heading', {'content': '<p>أين نوصل مصباحك؟</p>'}),
                        block('aq-formt', 'text', {'content': '<p>اكتب معلوماتك ونتصل بك لتأكيد الطلب.</p>'})]),
                    block('aq-fields', 'express-checkout-fields', None, {'gap': 14, 'input-focus-border-color': '#2563EB', 'input-corner-radius': 16})])])])]),
        own('aq-look'),
        block('aq-room', 'image-compare', None, {'direction': 'column', 'vertical-on-mobile': True, 'alignment': 'right', 'position': 'top', 'gap': 0, 'width': 'full', 'height': 'auto', 'padding-top': 0, 'padding-bottom': 0}, [
            group('aq-roomt', [head('aq-roomh', 'المصباح نفسه، والغرفة تتغير'), text('aq-roomp', 'اسحب الخط يمينا ويسارا.')]),
            block('aq-slide', 'comparison-slider', {'image-1': '{{wide-desk}}', 'image-2': '{{wide-bed}}', 'text-on-images-enabled': True, 'image-1-text': 'على المكتب', 'image-2-text': 'بجانب السرير'}, {'aspect-ratio': 'auto', 'width-mode': 'fill'})]),
        own('aq-more'), own('aq-pocket'), own('aq-ask'), bar('#aq-form'),
        product('aq-end', [group('aq-ein', [head('aq-eh', 'نوّر ركنك المفضل'), price('aq-eprice'), button('aq-ebtn', CTA, '#aq-form')])]),
        own('aq-foot')],
}
FILES = {'aq-top': 'top', 'aq-hero': 'film', 'aq-pocket': 'pocket', 'aq-ask': 'ask', 'aq-foot': 'foot', 'aq-look': 'look', 'aq-more': 'more'}
# our blocks carry the css; YouCan's own blocks are styled from aq-top (and from their neighbour: aq-room in more, aq-end in foot)
CSS = {'home': {'aq-top': 'base gallery shop buy', 'aq-hero': 'film', 'aq-pocket': 'pocket', 'aq-ask': 'ask', 'aq-foot': 'foot'},
       'item': {'aq-top': 'base gallery item buy', 'aq-look': 'look', 'aq-more': 'more', 'aq-pocket': 'pocket', 'aq-ask': 'ask', 'aq-foot': 'end foot'}}
mine = lambda page: [x['id'] for x in SECTIONS[page]() if x['name'] == 'html-editor']
def squeeze(t):
    t = re.sub(r'/\*.*?\*/', '', t, flags=re.S)
    t = re.sub(r'\s*\n\s*', '', t).replace(';}', '}')
    return re.sub(r'\s*([{};])\s*', r'\1', t).strip()

def css(page, sec, urls):
    """YouCan puts #<section id> in front of the first rule and prints the rest as it is"""
    t = ('' if sec == 'aq-top' else '{display:block}') + squeeze('\n'.join(S(f + '.css') for f in CSS[page][sec].split()))
    ids = ','.join('#' + i for i in mine(page) if i != 'aq-top')
    t = re.sub(r'\{\{([a-z]+-[\w-]+)\}\}', lambda m: urls[m.group(1)], t)
    return t.replace('{{WIDE}}', f':is({ids}),:is({ids}) :has(>.aq,>*>.aq,>*>*>.aq)').replace('{{F}}', CDN).replace('{{LAND}}', LAND)

def html(sec, page, urls):
    f = R / 'src' / (FILES[sec] + '.html')
    if not f.exists(): return ''
    t = re.sub(r'>\s*\n\s*<', '><', f.read_text().strip())
    t = re.sub(r'\{\{@(home|item)\}\}(.*?)\{\{/@\}\}', lambda m: m.group(2) if m.group(1) == page else '', t, flags=re.S)
    def u(m):
        if m.group(1) not in urls: raise SystemExit('missing image ' + m.group(1))
        return urls[m.group(1)]
    return re.sub(r'\{\{([\w-]+)\}\}', u, t)

def dev(d):
    d = pathlib.Path(d)
    loc = {p.stem: 'out/' + p.name for p in (d / 'out').glob('*.webp')}
    loc = {**{k: v for k, v in URL.items()}, **loc}
    for page in SECTIONS:
        t = (d / f's-{page}.html').read_text()
        for i in mine(page):
            t = t.replace(f'<i>{i}</i>', html(i, page, loc), 1)
        for i in mine(page):                       # as on the live page: inside the block's own <style>, before the rules YouCan prints for nested blocks
            k = t.index('</style>', re.search(rf'<style[^>]*>\s*#{i} >', t).end())
            t = t[:k] + f'#{i} ' + css(page, i, loc) + t[k:]
        t = re.sub(r'(out/[\w-]+\.webp)\?width=\d+', r'\1', t)
        a = t.find('comparison-slider-track">')
        if a > 0:                                  # local stand-ins for the two slider photos
            b = t.index('comparison-slider-label', a); k = t[a:b]
            for n in ('desk', 'bed'): k = re.sub(r' src="https[^"]+" srcset="[^"]+"', f' src="{loc["wide-" + n]}"', k, count=1)
            t = t[:a] + k + t[b:]
        (d / f'dev-{page}.html').write_text(t)

LABEL = {'aq-top': 'الهيدر والستايل', 'aq-hero': 'الفيلم: المصباح في ثلاث غرف', 'aq-show': 'المنتج (بدّل المنتج من هنا)', 'aq-grid': 'شبكة الإكسسوارات (تظهر وحدها من منتجين)', 'aq-pocket': 'الدفع عند الاستلام',
         'aq-ask': 'أسئلة', 'aq-buy': 'شريط الشراء (بدّل المنتج من هنا)', 'aq-foot': 'الفوتر', 'aq-item': 'المنتج والاستمارة (بدّل المنتج من هنا)', 'aq-look': 'تفاصيل المصباح', 'aq-room': 'مقارنة الغرف', 'aq-more': 'المواصفات', 'aq-end': 'المشهد الأخير (بدّل المنتج من هنا)'}
def build(page, slots=False):
    """slots=True leaves the <i>id</i> markers, for a markup snapshot of YouCan's own blocks"""
    out = SECTIONS[page]()
    if slots: return out
    for x in out:
        x['label'] = LABEL[x['id']]
        if x['name'] != 'html-editor': continue
        x['blocks']['parameters']['htmlText'] = html(x['id'], page, URL)
        x['blocks']['style']['css-content'] = css(page, x['id'], URL)
    return json.loads(re.sub(r'\{\{([\w-]+)\}\}', lambda m: URL[m.group(1)], json.dumps(out, ensure_ascii=False)))

if __name__ == '__main__':
    if '--dev' in sys.argv: dev(sys.argv[sys.argv.index('--dev') + 1])
    elif '--slots' in sys.argv: print(json.dumps(build(sys.argv[-1], True), ensure_ascii=False, separators=(',', ':')))
    else:
        for page in SECTIONS:
            t = json.dumps(build(page), ensure_ascii=False, separators=(',', ':'))
            assert '{{' not in t and '<script' not in t, page
            (R / f'{page}.json').write_text(t)
            print(page, (R / f'{page}.json').stat().st_size)
