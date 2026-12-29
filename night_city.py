"""Viju B's night skyline. Standalone SVGs with a static frame for reduced motion.

Run python3 render_datastory.py --from-cache --check for an offline rebuild.
Only decorative details use the seeded generator. The city is a calendar.
"""
import base64
import json
import math
import random
import re
from datetime import date
from html import escape
from pathlib import Path
from urllib.request import urlopen
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent
ART = ROOT / "assets" / "night"
CYAN, MINT, PURPLE, VIOLET, GOLD, PINK = (
    "#23defb", "#42f5d5", "#bc76ff", "#8942ff", "#ffdf84", "#ff79cb")
INK, LAVENDER = "#fbfaff", "#c5c5fb"
ROOFS = [CYAN, MINT, PURPLE, VIOLET]
LEVELS = ("#392d70", VIOLET, PURPLE, MINT, CYAN)
FONT = "Arial,Helvetica,sans-serif"
MONO = "ui-monospace,Consolas,'Liberation Mono',monospace"
W = 920


def label(x, y, string, size=18, color=INK, weight=500, *, track=0, anchor="start", mono=False):
    return (f'<text x="{x:g}" y="{y:g}" font-family="{MONO if mono else FONT}" '
            f'font-size="{size:g}" font-weight="{weight}" letter-spacing="{track}" '
            f'text-anchor="{anchor}" fill="{color}">{escape(str(string))}</text>')


def title(x, y, text):
    return label(x, y, text.upper(), 15, "#d1cbff", 700, track=2.8, mono=True)


def gradient(name, cols, radial=False, vertical=True):
    tag = 'radialGradient' if radial else 'linearGradient'
    attr = ' x2="0" y2="1"' if vertical and not radial else ''
    result = f'<{tag} id="{name}"{attr}>'
    for i, val in enumerate(cols):
        c, _, opacity = val.partition('/')
        result += (f'<stop offset="{i/(len(cols)-1):.3g}" stop-color="{c}" '
                   f'stop-opacity="{opacity or 1}"/>')
    return result + f'</{tag}>'


STYLE = """
@keyframes sparkle{0%,100%{opacity:.32}50%{opacity:1}}
@keyframes shimmer{0%,100%{opacity:.65}50%{opacity:1}}
@keyframes sweep{0%,66%{opacity:0;transform:translate(95px,-44px)}70%{opacity:.95}
  81%,100%{opacity:0;transform:translate(-220px,101px)}}
@keyframes drive{from{transform:translateX(-30px)}to{transform:translateX(980px)}}
@keyframes rise{0%,36%,53%,100%{transform:scaleY(1)}42%{transform:scaleY(.08)}}
@keyframes breathe{0%,100%{transform:scale(.96)}50%{transform:scale(1.05)}}
@keyframes drift{0%,100%{transform:translateY(0)}50%{transform:translateY(-4px)}}
.tw{animation:sparkle 3.6s ease-in-out infinite}
.sh{animation:shimmer 5s ease-in-out infinite}
.car{animation:drive 19s linear infinite}
.bloom{animation:breathe 8s ease-in-out infinite}
.orbit{animation:drift 9s ease-in-out infinite}
.meteor{animation:sweep 12s linear infinite;opacity:0}
.rise{animation:rise 20s cubic-bezier(.22,.8,.4,1) infinite backwards}
@media (prefers-reduced-motion:reduce){*{animation:none!important}.car,.meteor{display:none}}
"""


def card(w, h, name, seed, *, sky=True, desc=""):
    rng = random.Random(seed)
    defs = ''.join([
        gradient('sky', ['#050316','#11082c','#221049','#3d1059']),
        gradient('horizon', ['#5945f9/.28','#5838ef/.12','#6b3bef/0'], True),
        gradient('violet', ['#e531ff/.24','#ca31fd/.08','#dd46ff/0'], True),
        gradient('moonlight', ['#fff6b9/.70','#ffdf92/.31','#ffd9a1/.09','#ffdda0/0'], True),
        gradient('luna', ['#ffffe6','#fff4bf','#ffdd92']),
        gradient('west', ['#211954','#100d32','#080820']),
        gradient('east', ['#151036','#0b0925','#06081e']),
        gradient('comet', ['#ebf9ff','#afeaff/0'], vertical=False),
        '<filter id="glow" x="-80%" y="-150%" width="260%" height="400%">'
        '<feGaussianBlur stdDeviation="2.8"/></filter>',
        f'<clipPath id="bounds"><rect width="{w}" height="{h}" rx="20"/></clipPath>',
    ])
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">',
             f'<title>{escape(name)}</title><desc>{escape(desc)}</desc>',
             f'<defs>{defs}</defs><style>{STYLE}</style>',
             '<g clip-path="url(#bounds)">',f'<rect width="{w}" height="{h}" fill="url(#sky)"/>',
             f'<ellipse cx="{w*.76:g}" cy="{h*.91:g}" rx="{w*.54:g}" ry="{h*.7:g}" fill="url(#horizon)"/>',
             f'<ellipse cx="{w*.22:g}" cy="{h}" rx="{w*.37:g}" ry="{h*.49:g}" fill="url(#violet)"/>']
    if sky:
        for n in range(max(8, int(w*h/2050))):
            x,y = rng.randrange(w), rng.randrange(h-12)
            radius = rng.choice([.45,.6,.65,.8,1.1])
            opacity = rng.choice([.3,.42,.56,.76])
            if n%12 == 0 and not (x<490 and y<115):
                parts.append(f'<path d="M{x} {y-3}l.6 2.4 2.4 .6 -2.4 .6 -.6 2.4 -.6 -2.4 -2.4 -.6 2.4 -.6Z" fill="#d9fbff" class="tw" style="animation-delay:-{n%7*.4:g}s"/>')
            else:
                parts.append(f'<circle cx="{x}" cy="{y}" r="{radius}" fill="#e2deff" opacity="{opacity}"/>')
        if h >= 280:
            parts.append(f'<path d="M{int(w*.52)} 92l95 -45 -86 43Z" class="meteor" fill="url(#comet)"/>')
    return parts


def finish(parts):
    return '\n'.join(parts + ['</g></svg>\n'])


def activity_card(w, h, heading, desc, seed, dates=None):
    """Use the same sky and ordered activity colors for both GitHub grids."""
    parts = card(w, h, heading, seed, desc=desc)
    parts.append(title(36, 41, heading))
    if dates:
        parts.append(label(w-36, 41, dates, 16, LAVENDER, 500, anchor="end"))
        parts.append(label(36, 73, "Daily level", 15, LAVENDER, 600))
        for i, color in enumerate(LEVELS):
            x = 131 + i*43
            parts.append(f'<path fill="{color}" d="M{x-10} 68l10 -5 10 5 -10 5Z"/>')
            parts.append(label(x+14, 73, i, 15, LAVENDER, 600))
    else:
        parts.append(label(w-231, 41, "Less", 15, LAVENDER, 600))
        for i, color in enumerate(LEVELS):
            x = w-183 + i*20
            parts.append(f'<rect x="{x}" y="29" width="14" height="14" rx="3" fill="{color}"/>')
        parts.append(label(w-36, 41, "More", 15, LAVENDER, 600, anchor="end"))
    return parts


def moon(x,y,r,photo=""):
    p = [f'<g transform="translate({x} {y})"><g class="orbit">',
         f'<circle class="bloom" r="{r*1.92:g}" fill="url(#moonlight)"/>',
         f'<circle r="{r+4}" fill="url(#luna)"/>']
    if photo:
        p.append(f'<clipPath id="disc"><circle r="{r}"/></clipPath><image clip-path="url(#disc)" x="{-r}" y="{-r}" width="{2*r}" height="{2*r}" preserveAspectRatio="xMidYMid slice" xlink:href="{photo}"/>')
    else:
        p.append(f'<g transform="scale({r/50:g})" fill="#dfb36a" opacity=".23">'
                 '<circle cx="-29" cy="-12" r="10"/><circle cx="-13" cy="-21" r="6"/>'
                 '<circle cx="29" cy="16" r="9"/><circle cx="13" cy="29" r="5"/>'
                 '<circle cx="-26" cy="4" r="3"/><circle cx="21" cy="7" r="3"/></g>')
    p.append('</g></g>')
    return ''.join(p)


def tower(seed, x, y, r, height, color, *, mast=False, grow=None, windows=True):
    """Isometric tower with two shaded faces. The anchor is the base center."""
    rng = random.Random(seed)
    dy = round(r*.43,1)
    h = round(height,1)
    p = [f'<g transform="translate({x:g} {y:g})">']
    if grow is not None:
        p.append(f'<g class="rise" style="animation-delay:{grow:.2f}s">')
    p += [f'<path d="M{-r} 0l{r} {dy}v{-h}l{-r} {-dy}Z" fill="url(#east)"/>',
          f'<path d="M0 {dy}l{r} {-dy}v{-h}l{-r} {dy}Z" fill="url(#west)"/>',
          f'<path d="M0 {dy}v{-h}" stroke="{color}" opacity=".18" stroke-width=".7"/>']
    # Window rows follow the projection of each face.
    if windows:
        scale = max(1.9, r*.14)
        cols = 2 if r<=23 else 3
        lamps = {}
        for sign in (-1,1):
            for a in range(cols):
                dx = (a+.5)*r/cols
                for row in range(int((h-2)/(scale*2.65))):
                    if rng.random() > .54:
                        continue
                    light = rng.choice([GOLD, GOLD, "#90ebfa", "#d89bff", color, "#48356c"])
                    xp,yp = sign*dx - scale/2, -h + dy*(1-dx/r) + scale*(1.45+2.65*row)
                    lamps.setdefault(light,[]).append(f'M{xp:.1f} {yp:.1f}h{scale:.1f}v{scale*1.35:.1f}h{-scale:.1f}Z')
        for i,(shade,bits) in enumerate(lamps.items()):
            anim = ' class="tw"' if i==2 and rng.random()<.32 else ''
            p.append(f'<path fill="{shade}" opacity=".90"{anim} d="{"".join(bits)}"/>')
    roof = f'M{-r} {-h}l{r} {-dy} {r} {dy} {-r} {dy}Z'
    p.extend([f'<path d="{roof}" fill="{color}" opacity=".72" filter="url(#glow)"/>',
              f'<path d="{roof}" fill="{color}" stroke="#fff" stroke-opacity=".34" stroke-width=".55"/>'])
    if mast:
        m = max(6,r*.78)
        p.append(f'<path d="M0 {-h}v{-m:g}" stroke="#3d326f" stroke-width="1.8"/>'
                 f'<g class="tw" style="animation-delay:-{rng.randrange(10)*.3:g}s"><circle cy="{-h-m:g}" r="4" fill="#ff3863" filter="url(#glow)"/>'
                 f'<circle cy="{-h-m:g}" r="1.9" fill="#ff537b"/></g>')
    if grow is not None:
        p.append('</g>')
    return ''.join(p)+'</g>'


def traffic(y):
    p = [f'<path d="M0 {y}H920" stroke="#100c2f" stroke-width="13"/>',
         f'<path d="M0 {y-6}H920" stroke="#9b53ff" stroke-width="1" opacity=".6"/>']
    for i in range(6):
        c = GOLD if i%2 else "#ff446e"
        p.append(f'<g class="car" style="animation-delay:-{i*3.13+1.7:.2f}s;animation-direction:{"reverse" if i%2 else "normal"}">'
                 f'<circle cy="{y-3+i%2*6}" r="4" fill="{c}" filter="url(#glow)"/>'
                 f'<circle cy="{y-3+i%2*6}" r="2" fill="{c}"/></g>')
    return ''.join(p)


def skyline(w, y, seed, peak, x0=0):
    rng = random.Random(seed)
    p = []
    for row in (0,1):
        for x in range(x0+row*11,w+14,22):
            h = rng.randint(13,peak) if not row else rng.randint(8, max(11,int(peak*.44)))
            p.append(tower(rng.random(),x, y+row*13,10,h,rng.choice(ROOFS),
                           mast=h>peak*.74 and rng.random()<.43))
    return ''.join(p)


def header(user, photo):
    p = card(W,336,"Viju B · @"+user, 990,desc="Data science and machine learning in Chennai, India.")
    p += [moon(764,118,66,photo),
          label(39,49,'@'+user,18,"#c3b4ff",700,track=1.4,mono=True),
          label(35,117,"Viju B",70,INK,800,track=-3),
          label(39,155,"Data Science  ·  Machine Learning  ·  AI",24,"#dad8ff",600),
          label(39,189,"B.E. CSE, Sathyabama   /   Chennai, India",18,"#b9b9ef",500),
          skyline(W,301,407,90),traffic(329)]
    return finish(p)


def city(data):
    days = data["contrib_days"]
    order = sorted(days)[-365:]
    active = sum(days[d] > 0 for d in order)
    count = data.get("total_contributions")
    num = f"{count:,}" if count is not None else str(active)
    sub = f"contributions  ·  {active} active days" if count is not None else "active days"
    start, end = (date.fromisoformat(k) for k in (order[0], order[-1]))
    span = f"{start:%d %b %Y} – {end:%d %b %Y}"
    p = card(W,455,f"Night City · {num} {sub}", 713,
             desc=f"{span}. Each date has one plot, with taller towers for higher GitHub activity levels.")
    p += [moon(805,84,33), '<defs><g id="lot"><path d="M-12 0L0 -5 12 0 0 5Z" fill="#302365" stroke="#50368b" stroke-width=".8"/>'
          '<path d="M-12 0L0 5 12 0v4L0 9 -12 4Z" fill="#151034"/><path d="M0 5L12 0v4L0 9Z" fill="#22174f"/></g></defs>']
    p += [title(36,42,"Daily activity"),label(36,74,"Less",15,LAVENDER,600),
          label(218,74,"More",15,LAVENDER,600)]
    for i,col in enumerate(LEVELS):
        x = 91+i*26
        p.append(f'<path d="M{x-11} 69l11 -5 11 5 -11 5Z" fill="{col}"/>')
    # One row per weekday. Perspective reserves a larger footprint for recent weeks.
    offset = (start.weekday()+1)%7
    def project(week, row):
        u = week / 52
        depth = (.58*u + .42*u*u)
        return 128 + 670*depth - 12.3*row, 151 + 192*depth + 8.5*row

    def boundary(a,b):
        return " ".join(f"{x:.1f},{y:.1f}" for x,y in (project(i,a) for i in b))

    road = boundary(7.45, range(-1,54))
    p.append(f'<polygon points="{boundary(-1, range(-1,54))} {boundary(7.6,range(53,-2,-1))}" fill="#0e0b2b" stroke="#453577" stroke-width="1.5"/>')
    p.append(f'<polyline points="{road}" fill="none" stroke="#241b50" stroke-width="9"/>'
             f'<polyline points="{road}" fill="none" stroke="#765cb3" stroke-width=".6" stroke-dasharray="6 6"/>')
    cells = []
    for i,key in enumerate(order):
        wk, row = divmod(i+offset,7)
        x,y = project(wk,row)
        cells.append((y,x,key,wk,row,days[key]))
    for y,x,key,wk,row,level in sorted(cells):
        p.append(f'<g data-day="{key}" data-level="{level}"><title>{key} · level {level}</title>')
        scale = .77 + wk/155
        if level==0:
            p.append(f'<use xlink:href="#lot" transform="translate({x:.1f} {y:.1f}) scale({scale:.2f})"/>')
        else:
            # All buildings have a static full-height rendering without CSS.
            col = LEVELS[level]
            p.append(tower(key,round(x,1),round(y,1),round(scale*12,1),level*32+9,col,
                           mast=level>=3,grow=(wk*.024+row*.038)))
        p.append('</g>')
    x0,y0 = project(-1,7.45)
    x1,y1 = project(53,7.45)
    p.append(f'<g transform="translate({x0:g} {y0:g}) rotate({math.degrees(math.atan2(y1-y0,x1-x0)):.3f})"><clipPath id="street"><rect y="-6" width="{math.hypot(x1-x0,y1-y0):g}" height="12"/></clipPath><g clip-path="url(#street)">')
    for i in range(8):
        c = ("#ff537f", GOLD)[i%2]
        p.append(f'<g class="car" style="animation-delay:-{i*2.41:g}s;animation-direction:{"reverse" if i%2 else "normal"}">'
                 f'<circle cy="{i%2*4-2}" r="4" fill="{c}" filter="url(#glow)"/>'
                 f'<circle cy="{i%2*4-2}" r="2" fill="{c}"/></g>')
    p += ['</g></g>',title(36,327,"Night City"),label(34,379,num,48,INK,700,track=-1.6),
          label(36,408,sub,18,LAVENDER,600),label(36,432,span,14,"#c0afe9",500,mono=True)]
    p.append(label(882,430,'@'+data["username"],14,"#c0afe9",500,anchor="end",mono=True))
    return finish(p)


def stats(data):
    streaks = data["streaks"]
    fields = [('Stars',data['stars_received'],MINT), ('Followers',data['followers'],CYAN),
              ('Public repos',data['public_repos'],PURPLE),
              ('Current streak',streaks["current"],PINK), ('Longest streak',streaks["longest"],GOLD)]
    p = card(W,222,"After hours · GitHub statistics",931,
             desc=", ".join(f"{k} {v}" for k,v,_ in fields))
    p.append(title(36,40,"After hours"))
    for i,(k,n,c) in enumerate(fields):
        x = [36,180,350,524,716][i]
        value = f"{n:,}" if n is not None else "—"
        p.append(f'<rect x="{x}" y="63" width="30" height="4" rx="2" fill="{c}" filter="url(#glow)"/><rect x="{x}" y="63" width="30" height="4" rx="2" fill="{c}"/>')
        p.append(label(x,111,value,40,INK,700,track=-1))
        if i>=3:
            p.append(label(x+len(value)*23+6,110,"day" if n==1 else "days",18,c,600))
        p.append(label(x,138,k,17,LAVENDER,600))
    p += [skyline(W,187,453,36),traffic(215)]
    return finish(p)


def languages(data):
    percentages = sorted(data["languages_pct"].items(),key=lambda kv:(-kv[1],kv[0]))[:5]
    p = card(W,301,"Built with · Top languages by repository bytes",542,
             desc=", ".join(f"{k} {v}%" for k,v in percentages))
    p += [title(36,40,"Built with"),label(883,40,"Top languages by code size",16,LAVENDER,500,anchor="end")]
    for i,(language,percent) in enumerate(percentages):
        x = 70 + i*174
        color = [MINT,CYAN,PURPLE,VIOLET,MINT][i]
        height = round(32+110*(percent/percentages[0][1]),2)
        p += [tower(890+i,x,233,32,height,color,mast=i==0,grow=.1*i),
              label(x+43,241,f"{percent:g}%",23,INK,700,track=-.6),
              label(x-30,284,language,16,LAVENDER,600)]
    p.append(traffic(256))
    return finish(p)


def strip(name, seed):
    p = card(W,88,name,seed)
    p += [title(36,49,name),skyline(W,55,seed,32,610),traffic(82)]
    return finish(p)


PROJECTS = [
    ("hiresense", "HireSense", ["Check a résumé against a job", "and find missing skills."], "Browser AI", MINT),
    ("meetscribe", "MeetScribe", ["Turn meeting audio into notes,", "decisions and action items."], "Python", CYAN),
    ("secure", "SecureNet-AI", ["Detect network intrusions with", "a CNN-LSTM model."], "CIC-IDS2017", PURPLE),
    ("fraud", "Fraud Detector", ["Find fraudulent payments in", "284,807 card transactions."], "Random forest", VIOLET),
]


def project(index, name, lines, tool, color):
    p = card(460,214,name,index+237,desc=" ".join(lines))
    p += [label(23,51,name,28,INK,700,track=-.7),label(24,85,lines[0],18,LAVENDER),
          label(24,110,lines[1],18,LAVENDER),label(24,181,tool,16,color if color!=VIOLET else "#d49cff",700,mono=True)]
    rng = random.Random(index)
    for x in range(298,470,23):
        p.append(tower(x,x,174,10,rng.randint(12,32),rng.choice(ROOFS)))
    p.append(tower(index+922,381,177,34,100+index%2*18,color,mast=True))
    for x in (310,334,424,448):
        p.append(tower(x,x,191,11,rng.randint(11,29),rng.choice(ROOFS)))
    p.append(traffic(208))
    return finish(p)


def button(name,color,icon):
    p=card(218,68,name,91,sky=False)
    b=f'<rect x="7" y="7" width="204" height="54" fill="none" rx="12" stroke="{color}" stroke-width="2"/>'
    p += [b.replace('<rect ','<rect filter="url(#glow)" '),b,
          f'<path fill="{color}" transform="translate(34 22)" d="{icon}"/>',
          label(127,42,name,23,color,700,anchor="middle")]
    return finish(p)


def avatar(offline):
    """Embed only a public GitHub raster avatar. SVG images cannot load remote images."""
    if not offline:
        try:
            with urlopen("https://avatars.githubusercontent.com/u/264431024?s=288&v=4", timeout=12) as res:
                content = res.read(256001)
            if len(content) <= 256000:
                for signature, kind in [(b"\xff\xd8\xff","jpeg"), (b"\x89PNG\r\n\x1a\n","png")]:
                    if content.startswith(signature):
                        return f'data:image/{kind};base64,'+base64.b64encode(content).decode("ascii")
        except OSError as exc:
            print("Keeping the last avatar or moon:",exc)
    old = ART / "header.svg"
    if old.exists():
        photo = re.search(r'data:image/(?:jpeg|png);base64,[a-zA-Z0-9+/=]+',old.read_text(encoding='utf-8'))
        if photo:
            return photo[0]
    return ""


def render(data, username, offline, graph_svg):
    """Build locally first. No network writes and no substitutions in the README."""
    ART.mkdir(parents=True,exist_ok=True)
    icons = json.loads((ROOT/'profile/icons.json').read_text(encoding='utf-8'))
    output = {
        'header': header(username,avatar(offline)),
        'city': city(dict(data,username=username)),
        'stats': stats(data),
        'languages': languages(data),
        'activity': strip("GitHub activity",95),
        'projects': strip("Skyline landmarks",73),
        'contact': strip("Find me downtown",60),
    }
    for i,(key,*args) in enumerate(PROJECTS):
        output[key] = project(i,*args)
    for key,name,col in [('github','GitHub',MINT),('linkedin','LinkedIn',CYAN),
                         ('gmail','Email',PINK),('discord','Discord',PURPLE)]:
        output[key] = button(name,col,icons[key]["path"])
    files = {ART/(key+'.svg'):svg for key,svg in output.items()}
    files[ROOT/'contribution-graph.svg'] = graph_svg(data["contrib_days"],username)
    for path,svg in files.items():
        root = ET.fromstring(svg)
        if len(svg.encode('utf-8')) > 900000 or not root.get('viewBox'):
            raise ValueError(f"Invalid or oversized artwork at {path}")
    for p,svg in files.items():
        p.write_text(svg,encoding='utf-8')
    return files

