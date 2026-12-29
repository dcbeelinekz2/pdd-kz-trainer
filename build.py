#!/usr/bin/env python3
"""Собирает src/ в один HTML-файл для приложения."""
import base64, json, pathlib, random

root = pathlib.Path(__file__).parent
T = {'pere':('Перекрёстки',3),'stop':('Остановка и стоянка',3),'obgon':('Обгон',3),'signal':('Светофор и регулировщик',3),'znak':('Дорожные знаки',2),'speed':('Скорость',2),'manevr':('Манёвры и полосы',2),'prior':('Переходы, переезды, приоритет',2),'mark':('Дорожная разметка',2),'duty':('Обязанности и ДТП',1),'first':('Первая помощь',2),'law':('Штрафы и ответственность',1),'tech':('Допуск и опознавательные знаки',1),'light':('Свет и буксировка',1),'other':('Прочее',1),'card':('Все знаки: карточки',1)}

def d(m, **k): return dict(k='d', m=m, **k)
def v(t, **k): return dict(k='v', t=t, **k)
# Схемы для текстовых вопросов: начало вопроса -> схема
SCENES = {
 'Ближе какого расстояния от края пересекаемой': d('cross'),
 'Остановка перед пешеходным': d('zebra'),
 'Ближе какого расстояния от остановочной': d('bus'),
 'Стоянка у железнодорожного': d('rail'),
 'Остановка вблизи опасного': d('turn'),
 'Обгон перед железнодорожным': d('rail'),
 'Между вашим авто и сплошной': d('', solid=1),
 'Можно ли обгонять на регулируемом': dict(k='o', on=1),
 'Нерегулируемый перекрёсток, вы на главной': dict(k='o', sign='2.1'),
 'Водитель впереди подал сигнал': dict(k='o'),
 'Автомобиль впереди сам': dict(k='o', on=1),
 'Вас обгоняют': dict(k='o'),
 'Обгон — это': dict(k='o', on=1),
 'Максимальная скорость легкового': v('Населённый пункт'),
 'Максимальная скорость грузовика': v('Населённый пункт', truck=1),
 'Скорость в жилой зоне': v('Жилая зона'),
 'Легковой автомобиль на автомагистрали': v('Автомагистраль', sign='5.1'),
 'Легковой автомобиль вне населённого': v('Есть разделительная полоса'),
 'Легковой автомобиль на обычной': v('Обычная загородная дорога'),
 'Легковой автомобиль с прицепом': v('Загородная дорога, прицеп', tow=1),
 'Грузовик до 3,5': v('Автомагистраль, до 3,5 т', truck=1, sign='5.1'),
 'Грузовик свыше 3,5': v('Свыше 3,5 т, разделительная', truck=1),
 'Максимальная скорость при буксировке': v('Буксировка', tow=1),
 'Дальний свет нужно': dict(k='n'),
}

Q, topic = [], None
for line in (root/'src/questions.txt').read_text(encoding='utf-8').splitlines():
    line = line.strip()
    if not line: continue
    if line.startswith('#'): topic = line[1:]; continue
    p = line.split('|')
    q = {'id':len(Q),'t':topic,'q':p[0],'o':p[1:4],'e':p[4],'h':int(len(p)>5 and p[5]=='!')}
    if len(p) > 6:
        if p[6].startswith('{'): q['s'] = json.loads(p[6])
        else: q['i'] = p[6]
    for start, scene in SCENES.items():
        if p[0].startswith(start): q['s'] = scene
    Q.append(q)

load = lambda name: json.loads((root/'src'/name).read_text(encoding='utf-8'))
X, SD, MD = load('explain.json'), load('signdesc.json'), load('markdesc.json')
# Что означает группа знаков — добавляется к объяснению карточки
GROUP = {
 '1':'Предупреждающий знак ничего не запрещает: он сообщает об опасном участке впереди, где нужно снизить скорость и быть готовым остановиться.',
 '2':'Знак приоритета определяет, кто проезжает первым. Он важнее правила «помехи справа».',
 '3':'Запрещающий знак вводит или отменяет ограничение. Нарушать его нельзя, кроме случаев, оговорённых для самого знака.',
 '4':'Предписывающий знак указывает, куда или как разрешено двигаться. Другие варианты запрещены.',
 '5':'Информационно-указательный знак вводит особый режим движения или сообщает о расположении объектов.',
 '6':'Знак сервиса только сообщает об объекте рядом и ничего не предписывает.',
 '7':'Табличка не действует сама по себе: она уточняет или ограничивает знак, вместе с которым стоит.'}
REF = {}
def ref(key):
    if key not in REF:
        kind, _, k = key.rpartition(':')
        if kind == 'def': REF[key] = ['Определение из правил', X['defs'][k]]
        elif kind == 'base': REF[key] = ['Основные положения по допуску ТС, из книги', X['base'][k]]
        elif kind == 'sign': REF[key] = [f'Знак {k} в книге', SD[k]]
        elif kind == 'mark': REF[key] = [f'Разметка {k} в книге', MD[k]]
        else:
            sec, point = k.split('.', 1)
            REF[key] = [f'Правила, раздел {sec}, пункт {point}', X['rules'][k]]
    return key
for i, q in enumerate(Q):
    q['e'] = X['why'].get(str(i), q['e'])
    keys = X['refs'].get(str(i), [])
    if keys: q['r'] = [ref(k) for k in dict.fromkeys(keys)]
    if str(i) in X['hl']: q['l'] = X['hl'][str(i)]

# Карточки: по вопросу на каждый знак из src/signs.json
signs = json.loads((root/'src/signs.json').read_text(encoding='utf-8'))
rnd = random.Random(1)
for code, name in signs.items():
    group = code.split('.')[0]
    near = sorted({n for c, n in signs.items() if c.split('.')[0] == group and n != name})
    if len(near) < 2: near = sorted(set(signs.values()) - {name})
    Q.append({'id':'z'+code,'t':'card','q':'Что означает этот знак?','o':[name]+rnd.sample(near,2),'e':f'Знак {code} «{name}». {GROUP[group]}','h':0,'w':0.25,'i':code,**({'r':[ref('sign:'+code)]} if code in SD else {})})

# Карточки разметки
marks = json.loads((root/'src/marking.json').read_text(encoding='utf-8'))
for code, name in marks.items():
    group = code.split('.')[0]
    near = sorted({n for c, n in marks.items() if n != name})
    Q.append({'id':'m'+code,'t':'mark','q':'Что означает эта разметка?','o':[name]+rnd.sample(near,2),'e':f'Разметка {code}. {name}.','h':0,'w':0.4,'i':'m'+code,'r':[ref('mark:'+code)]})

I = {}
for f in [*sorted((root/'src/img').iterdir()), *sorted((root/'src/signs').iterdir()), *sorted((root/'src/mark').iterdir())]:
    mime = 'png' if f.suffix == '.png' else 'jpeg'
    I[f.stem] = f'data:image/{mime};base64,' + base64.b64encode(f.read_bytes()).decode()
missing = [q['i'] for q in Q if 'i' in q and q['i'] not in I]
assert not missing, f'нет картинок: {missing}'

data = f'const REF={json.dumps(REF,ensure_ascii=False)},SD={json.dumps(SD,ensure_ascii=False)},MD={json.dumps(MD,ensure_ascii=False)},SG={json.dumps(signs,ensure_ascii=False)},MK={json.dumps(marks,ensure_ascii=False)};const T={json.dumps(T,ensure_ascii=False)},Q={json.dumps(Q,ensure_ascii=False)},I={json.dumps(I)};'
out = root/'app/src/main/assets/index.html'
out.write_text((root/'src/template.html').read_text(encoding='utf-8').replace('/*DATA*/', data), encoding='utf-8')
print('вопросов:', len(Q), 'с картинкой:', sum('i' in q or 's' in q for q in Q))
