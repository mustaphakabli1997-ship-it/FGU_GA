"""The short text pages and the product description, laid out for the new design. Same words as before
(pages-backup.json); headings that only repeated the page title are gone. YouCan drops <style> on these
pages, so everything is inline. python3 pages.py -> pages-new.json: content for update_page, description for update_product."""
import json, pathlib
from theme import R, INK, BLUE, TEL, el
URL = json.loads((R / 'assets/urls.json').read_text())
OLD = json.loads((R / 'pages-backup.json').read_text())
MUT, LINE = '#3B465C', '#DCE1EC'
LEAD = f'margin:0;font-size:clamp(20px,5vw,25px);line-height:1.75;font-weight:500;text-wrap:pretty;color:{INK}'
CARD = 'box-sizing:border-box;border-radius:28px;background:#fff;padding:clamp(24px,6.4vw,38px)'

def txt(color=MUT, size=17):
    return f'margin:0;font-size:{size}px;line-height:1.85;color:{color}'

def big(below=18):
    return f'margin:0 0 {below}px;font-size:clamp(30px,8vw,54px);line-height:1.35;font-weight:700;text-wrap:balance;color:{INK}'

def head(below=0):
    return f'margin:0 0 {below}px;font-size:20px;line-height:1.6;font-weight:700;color:{INK}'

def svg(d, s=24):
    return f'<svg viewBox="0 0 24 24" width="{s}" height="{s}" aria-hidden="true" style="flex:none;display:block" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{d}</svg>'
PHONE = svg('<path d="M6.2 3.8h2.9l1.6 4.3-2 1.5a12 12 0 0 0 5.7 5.7l1.5-2 4.3 1.6v2.9a2 2 0 0 1-2.1 2A15.9 15.9 0 0 1 4.2 5.9a2 2 0 0 1 2-2.1z"></path>', 22)
TICK = svg('<path d="m5 12.6 4.6 4.6L19.2 7.4"></path>', 20)

def num(size=''):
    return el('bdi', 'direction:ltr;unicode-bidi:isolate;white-space:nowrap' + size, '0799 85 89 48')

def call():
    return el('a', f'display:flex;align-items:center;justify-content:center;gap:12px;box-sizing:border-box;width:100%;min-height:58px;margin-top:22px;padding:8px 24px;border-radius:999px;background:{BLUE};color:#fff;font-size:20px;font-weight:700;text-decoration:none', PHONE + num(), href=TEL)

def split(right, left):
    """statement on the paper, action in a white card; side by side from about 760px"""
    return el('div', 'display:flex;flex-wrap:wrap;align-items:center;gap:32px 72px;padding-top:8px', el('div', 'flex:1.3 1 340px', right) + el('div', f'{CARD};flex:1 1 320px', left))

def wrap(html):
    return el('div', 'text-align:right', html, dir='rtl')

def check(t, first=False):
    return el('li', f'display:flex;gap:14px;margin:0;padding:15px 0;{"" if first else f"border-top:1px solid {LINE};"}font-size:17px;line-height:1.75;color:{INK}',
              el('span', f'flex:none;display:grid;place-items:center;width:30px;height:30px;border-radius:50%;background:#E3ECFF;color:{BLUE}', TICK) + el('span', '', t))

def faq(rows):
    out = ''
    for i, (q, a) in enumerate(rows):
        out += el('div', f'display:flex;flex-wrap:wrap;gap:6px 40px;padding:24px 0{"" if not i else f";border-top:1px solid {LINE}"}', el('h3', f'{head()};flex:1 1 300px', q) + el('p', f'{txt()};flex:1.3 1 320px', a))
    return el('div', CARD.replace('padding:', 'margin-top:8px;padding:clamp(8px,2vw,16px) '), out)

PAGES = {
    'shipping-delivery': split(
        el('p', LEAD, 'بعد ما تسجل طلبك، يتحضر الهاتف ويتبعث للعنوان اللي كتبتو في الاستمارة. تأكد بلي رقم هاتفك والولاية والبلدية صحاح.'),
        el('p', txt(INK), 'باش تعرف سعر التوصيل ومدتو لولايتك، اتصل بنا:') + call()),
    'how-to-pay': split(
        el('h2', big(), 'الدفع عند الاستلام') + el('p', LEAD, 'تطلب الهاتف من الموقع، وتخلّص كي يوصلك لعنوانك. ما تحتاج لا بطاقة بنكية لا دفع مسبق.'),
        el('p', txt(INK), 'عندك سؤال؟ اتصل بنا:') + call()),
    'return-policy': split(
        el('p', LEAD, 'إذا وصلك هاتف فيه مشكل، اتصل بنا في أقرب وقت على الرقم ' + el('a', f'color:{BLUE};font-weight:700;text-decoration:none', num(), href=TEL) + ' ونشوفو معاك الاستبدال أو الاسترجاع.'),
        el('h2', head(8), 'قبل ما تتصل، حضّر:') + el('ul', 'margin:0;padding:0;list-style:none', check('رقم الطلب والاسم اللي طلبت بيه.', True) + check('صور الهاتف والعلبة.') + check('الهاتف في حالتو الأصلية، بعلبتو وكامل الملحقات.'))),
    'about-us': split(
        el('h2', big(), 'هواتف بأسعار في متناول الجميع') + el('p', LEAD, '«على قد الجيب» متجر جزائري لبيع الهواتف. فكرتنا بسيطة: تلقى تليفون مليح بسعر يناسب جيبك، سواء كنت طالب، عائلة، أو تحوس على قيمة مليحة بلا ما تخلّص غالي.'),
        el('p', txt(INK), 'السعر مكتوب على كل هاتف قبل ما تطلب، وإذا عندك أي سؤال اتصل بنا مباشرة.') + call()),
    'faq': faq([
        ('كيفاش نطلب هاتف؟', 'اختار الهاتف، عمّر الاسم ورقم الهاتف والولاية والبلدية، ومن بعد اضغط «اطلب الآن».'),
        ('كيفاش ندفع؟', 'الدفع عند الاستلام.'),
        ('شحال سعر التوصيل لولايتي؟', 'اتصل بنا ونقولولك السعر والمدة حسب ولايتك.'),
        ('وصلني هاتف فيه مشكل، واش ندير؟', 'اتصل بنا في أقرب وقت، وخلي معاك رقم الطلب وصور الهاتف.'),
        ('كيفاش نتواصل معاكم؟', 'على الرقم ' + el('a', f'color:{BLUE};font-weight:700;text-decoration:none', num(), href=TEL) + '.')]),
    'contact-us': split(
        el('h2', big(0), 'عندك سؤال على هاتف أو على طلبك؟'),
        el('p', txt(INK), 'اتصل بنا مباشرة على الرقم:') + call()),
}

def fact(t, d, first=False):
    return el('li', f'margin:0;padding:14px 0;{"" if first else f"border-top:1px solid {LINE};"}font-size:16px;line-height:1.75;color:{MUT}', el('strong', f'display:block;font-size:17px;color:{INK}', t) + d)

DESC = wrap(
    el('p', f'margin:8px 0 22px;font-size:19px;line-height:1.8;font-weight:500;color:{INK}', 'مصباح بتصميم دائري مفتوح يضيء بألوان متعددة، وفي وسطه ساعة رقمية بأرقام كبيرة. وفوقه مكان تضع عليه هاتفك.')
    + el('img', 'display:block;width:100%;height:auto;margin:0;border-radius:28px', src=URL['bedroom'] + '?width=1024', alt='المصباح على طاولة بجانب السرير', width='1024', height='1024', loading='lazy')
    + el('h3', f'margin:30px 0 4px;font-size:22px;line-height:1.5;color:{INK}', 'ما الذي ستحبه فيه')
    + el('ul', 'margin:0;padding:0;list-style:none', fact('إضاءة ملونة', 'ألوان متدرجة على طول القوس.', True) + fact('ساعة رقمية', 'أرقام بيضاء كبيرة على شاشة سوداء.') + fact('زر للمنبه', 'في واجهة المصباح مباشرة.') + fact('مكان للهاتف', 'سطح فوق الساعة تضع عليه هاتفك.'))
    + el('div', f'{CARD};margin-top:22px', el('h3', head(6), 'الطلب والتوصيل') + el('p', txt(size=16), 'أدخل اسمك ورقم هاتفك وولايتك وبلديتك. نتصل بك لتأكيد الطلب، وتدفع نقدا عند الاستلام.')))

if __name__ == '__main__':
    out = {'pages': {k: {**OLD['pages'][k], 'content': wrap(v)} for k, v in PAGES.items()}, 'product': {'id': OLD['product']['id'], 'description': DESC}}
    (R / 'pages-new.json').write_text(json.dumps(out, ensure_ascii=False, indent=1))
    # the words must be the ones that were there
    import re
    words = lambda h: re.findall(r'[^\s.,،:؟«»]+', re.sub(r'<[^>]+>', ' ', h))
    for k, v in PAGES.items():
        a, b = words(OLD['pages'][k]['content']), words(v)
        print(k, len(v), 'gone:', [w for w in a if w not in b], 'new:', [w for w in b if w not in a])
    print('product', len(DESC))
