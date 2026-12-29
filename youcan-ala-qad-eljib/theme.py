"""Header, footer and colours of YouCan's own pages (product, collection, search, cart, text pages).
The classic theme takes no <style>, so everything here is inline. python3 theme.py -> theme-new.json,
the exact argument for update_classic_theme. Rollback values: theme-backup.json."""
import json, pathlib
R = pathlib.Path(__file__).parent
LOGO = json.loads((R / 'assets/urls.json').read_text())['logo']
NT, INK, PAPER, BLUE = '#090C17', '#0F1526', '#F4F6FB', '#2563EB'
TEL = 'tel:+213799858948'
SHOP = [('المصباح', '/pages/rgb-lamp'), ('الإكسسوارات', '/collections/accessories')]
HELP = [('التوصيل', '/pages/shipping-delivery'), ('طرق الدفع', '/pages/how-to-pay'), ('الأسئلة المتكررة', '/pages/faq'), ('الاستبدال والاسترجاع', '/pages/return-policy'), ('من نحن', '/pages/about-us'), ('شروط الاستخدام', '/pages/terms-and-conditions')]
NAV = SHOP + [('التوصيل', '/pages/shipping-delivery'), ('الأسئلة المتكررة', '/pages/faq'), ('اتصل بنا', '/pages/contact-us')]

def el(tag, style='', inner='', **a):
    at = ''.join(f' {k.rstrip("_").replace("_", "-")}="{v}"' if v is not True else f' {k}' for k, v in a.items())
    s = f' style="{style}"' if style else ''
    return f'<{tag}{at}{s}>' + ('' if tag in ('img', 'input') else f'{inner}</{tag}>')

def icon(d):
    return f'<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true" style="display:block" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{d}</svg>'
FIND = icon('<circle cx="10.8" cy="10.8" r="6.6"></circle><path d="m15.8 15.8 4.4 4.4"></path>')
MENU = icon('<path d="M4 8.5h16M9 15.5h11"></path>')

SUM = 'display:grid;place-items:center;width:46px;height:46px;border-radius:50%;cursor:pointer;list-style:none;font-size:0;color:#fff'
PANEL = 'position:absolute;box-sizing:border-box;padding:22px;border-radius:30px;background:#0B0F1D;box-shadow:inset 0 0 0 1px rgb(255 255 255/.12),0 30px 60px -20px rgb(4 7 18/.8)'
PILL = 'position:fixed;z-index:90;right:0;left:0;margin:0 auto;box-sizing:border-box;display:flex;align-items:center;border-radius:999px;color:#fff;background:rgb(12 16 31/.9);-webkit-backdrop-filter:blur(20px) saturate(1.5);backdrop-filter:blur(20px) saturate(1.5);box-shadow:inset 0 0 0 1px rgb(255 255 255/.12),0 12px 32px -14px rgb(4 7 18/.7)'

def logo(h, w):
    return el('img', f'display:block;width:auto;height:{h}px;max-width:none', src=f'{LOGO}?width={w}', alt='على قد الجيب', width='640', height='177')

def find(where):
    form = el('form', 'display:flex;gap:8px;margin:0',
              el('input', f'flex:1;min-width:0;height:52px;box-sizing:border-box;margin:0;padding:0 18px;border:0;border-radius:999px;background:#fff;color:{INK};font:inherit;font-size:16px;text-align:right', type='search', name='q', required=True, placeholder='عن ماذا تبحث؟', aria_label='ابحث في المتجر')
              + el('button', f'flex:none;height:52px;padding:0 22px;border:0;border-radius:999px;background:{BLUE};color:#fff;font:inherit;font-size:16px;font-weight:700;cursor:pointer', 'بحث', type='submit'),
              action='/search', method='get', role='search')
    return el('details', 'flex:none', el('summary', SUM, FIND, aria_label='البحث') + el('div', f'{PANEL};{where}', form), name='aq-h')

def menu():
    big = ''.join(el('a', 'display:block;padding:9px 4px;font-weight:700;font-size:24px;line-height:1.6;color:#fff;border-bottom:1px solid rgb(255 255 255/.1)', t, href=u) for t, u in [('الرئيسية', '/')] + SHOP + [('اتصل بنا', TEL)])
    small = ''.join(el('a', 'display:block;padding:11px 4px;font-size:16px;line-height:1.75;color:#C9D2E6', t, href=u) for t, u in HELP)
    return el('details', 'flex:none', el('summary', SUM, MENU, aria_label='القائمة') + el('nav', f'{PANEL};top:66px;right:0;left:0', big + el('div', 'display:grid;grid-template-columns:1fr 1fr;gap:0 20px;margin-top:12px', small), aria_label='القائمة'), name='aq-h')

def header(phone):
    """above:false puts this under YouCan's own (empty, transparent) bar; the pill is fixed over it, as on the builder pages"""
    native = 60 if phone else 100
    # YouCan never uses its own body-background colour, so the page colour is a fixed layer behind everything
    band = el('div', f'position:fixed;z-index:-1;inset:0;background:{PAPER}') + el('div', f'position:absolute;z-index:0;top:0;right:0;left:0;height:{native + 1}px;background:{NT}')
    if phone:
        pill = el('div', f'{PILL};top:8px;gap:4px;width:calc(100vw - 24px);max-width:1240px;height:56px;padding:0 18px 0 8px',
                  el('a', 'flex:none;margin-inline-end:auto', logo(36, 320), href='/', aria_label='على قد الجيب، الصفحة الرئيسية') + find('top:66px;right:0;left:0') + menu())
    else:
        links = ''.join(el('a', 'padding:9px 15px;border-radius:999px;font-size:16px;font-weight:500;line-height:1.75;color:#DCE3F2', t, href=u) for t, u in NAV)
        pill = el('div', f'{PILL};top:12px;width:calc(100vw - 24px);max-width:1240px;height:64px;padding:0 24px 0 9px',
                  el('a', 'flex:none;margin-inline-end:auto', logo(40, 320), href='/', aria_label='على قد الجيب، الصفحة الرئيسية')
                  + el('nav', 'display:flex;gap:2px;margin-inline-end:auto', links, aria_label='القائمة الرئيسية') + find('top:74px;left:0;width:420px'))
    strip = el('div', f'position:relative;box-sizing:border-box;width:calc(100vw - {40 if phone else 72}px);max-width:1192px;display:flex;justify-content:space-between;gap:12px;white-space:nowrap;margin:{-1 if phone else -21}px 0 0;padding:0 0 {12 if phone else 14}px;font-size:13px;line-height:20px;color:#C9D2E6',
               el('span', '', 'الدفع نقدا عند الاستلام') + el('a', 'display:inline-block;margin:-8px 0;padding:8px 0;color:#fff;font-weight:500', 'اتصل بنا ' + el('bdi', 'direction:ltr;unicode-bidi:isolate', '0799 85 89 48'), href=TEL))
    r = 30 if phone else 48
    sheet = el('div', f'width:100%;height:{r - 15}px', el('div', f'position:absolute;right:0;left:0;height:{r + 1}px;background:{PAPER};border-radius:{r}px {r}px 0 0'))
    return el('div', 'display:flex;flex-direction:column;align-items:center;width:100%;text-align:right;line-height:1.75', band + pill + strip + sheet, dir='rtl')

LCD = (R / 'assets/tel.path').read_text().strip()
def footer():
    col = lambda t, links: el('div', 'flex:1 1 120px', el('strong', 'display:block;margin-bottom:6px;font-size:16px;color:#fff', t) + ''.join(el('a', 'display:block;padding:8px 0;color:#C3CDE2', x, href=u) for x, u in links))
    # YouCan's footer box is off-white with a grey line on top: a strip in the page colour covers it, then the rounded edge
    cap = el('div', 'height:72px', el('div', f'position:absolute;right:0;left:0;height:73px;margin-top:-1px;background:{PAPER}') + el('div', f'position:absolute;right:0;left:0;height:36px;margin-top:38px;background:{NT};border-radius:34px 34px 0 0'))
    tel = el('a', 'display:block;margin-top:16px;color:#fff', f'<svg viewBox="0 0 876 100" width="876" height="100" aria-hidden="true" style="display:block;width:100%;max-width:430px;height:auto" fill="currentColor"><path d="{LCD}"></path></svg>', href=TEL, aria_label='اتصل بالرقم 0799 85 89 48')
    ask = el('div', 'flex:1.25 1 300px', el('h2', 'margin:0;font-size:clamp(28px,7vw,46px);line-height:1.35;font-weight:700;color:#fff', 'سؤال؟ اتصل بنا') + tel + el('p', 'margin:14px 0 0', 'نساعدك على اختيار المنتج المناسب لك ولجيبك.'))
    links = el('div', 'flex:1 1 300px;display:flex;gap:20px;padding-top:26px;border-top:2px dashed rgb(34 211 238/.4)',
               col('المتجر', SHOP + [('من نحن', '/pages/about-us'), ('الأسئلة المتكررة', '/pages/faq')])
               + col('المساعدة', [('الشحن والتسليم', '/pages/shipping-delivery'), ('طرق الدفع', '/pages/how-to-pay'), ('الاستبدال والاسترجاع', '/pages/return-policy'), ('سياسة الخصوصية', '/pages/confidentiality'), ('شروط الاستخدام', '/pages/terms-and-conditions')]))
    end = el('div', 'flex:1 1 100%;display:flex;align-items:center;justify-content:space-between;gap:16px;font-size:14px', el('a', 'flex:none', logo(42, 400), href='/', aria_label='الصفحة الرئيسية') + el('small', 'font-size:14px', '© 2026 على قد الجيب'))
    body = el('div', f'position:relative;display:flex;flex-wrap:wrap;gap:40px 72px;padding:34px 0 44px;font-size:16px;line-height:1.75;text-align:right;color:#C3CDE2;background:{NT};box-shadow:0 0 0 100vmax {NT};clip-path:inset(0 -100vmax -100vmax)', ask + links + end)
    return el('div', '', cap + body, dir='rtl')

def settings():
    bar = {'left': [], 'center': [], 'right': [], 'color': {'background': 'transparent', 'icons': '#FFFFFF'}, 'border': {'exists': False, 'color': NT}}
    note = lambda phone: {'above': False, 'enabled': True, 'content': header(phone), 'color': '#C9D2E6', 'bgColor': NT}
    return {
        'store_settings': {'header': {'notice': {'mobile': note(True), 'desktop': note(False)}, 'mobile': bar, 'desktop': bar},
                           'footer': {'custom': True, 'style': {'color': {'background': NT, 'text': '#FFFFFF'}, 'border': {'exists': False, 'color': NT}}, 'content': footer()}},
        'colors_settings': {'primary': BLUE, 'light-primary': '#3B82F6', 'dark-primary': '#1D4ED8', 'secondary': '#22D3EE', 'body-background': PAPER, 'success': '#16A34A', 'danger': '#DC2626'},
        'product_settings': {'style': {'background': {'color': PAPER}, 'text': {'color': '#3B465C'}, 'link': {'color': BLUE}, 'title': {'color': INK}, 'price': {'before': {'color': '#566178'}, 'after': {'color': INK}},
                                       'addToCart': {'text': {'color': '#FFFFFF'}, 'background': {'color': BLUE}, 'border': {'color': BLUE}, 'hover': {'text': {'color': '#FFFFFF'}, 'background': {'color': '#1D4ED8'}, 'border': {'color': '#1D4ED8'}}},
                                       'primary': {'color': BLUE}, 'secondary': {'color': '#22D3EE'}, 'option': {'border': {'color': BLUE}}}},
        'checkout_settings': {'colors': {'page_background_color': PAPER, 'page_foreground_color': INK, 'header_background_color': '#FFFFFF', 'sum_box_background_color': '#FFFFFF', 'sum_box_foreground_color': INK, 'accent_color': BLUE}},
    }

if __name__ == '__main__':
    t = json.dumps(settings(), ensure_ascii=False, indent=1)
    (R / 'theme-new.json').write_text(t)
    s = settings()['store_settings']
    print({k: len(v['content']) for k, v in s['header']['notice'].items()}, 'footer', len(s['footer']['content']))
