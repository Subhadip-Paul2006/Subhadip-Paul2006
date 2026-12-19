#!/usr/bin/env python3
"""Render the profile's game screens from original art; no account/API required."""
import math, random, runpy
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
s=runpy.run_path(str(Path(__file__).with_name('build-village-art.py')))
root=Path(__file__).resolve().parents[1]
out=root/'assets/village-screens'
out.mkdir(exist_ok=True)
art=root/'assets/village3d/source/screens.webp'
atlas=Image.open(art).convert('RGB')
W=1050
faces={k:s['sprite_file']('troops.webp',i,4,3) for i,k in enumerate(s['TROOPS'])}
faces.update({k:s['sprite_file']('props.webp',i,3,2) for i,k in enumerate(s['PROPS'])})
def f(n,b=True):
 return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if b else '')+'.ttf',n)
def show(d,x,y,t,n=25,c='#fff5df',b=True,anchor=None):
 d.text((x,y),t,font=f(n,b),fill=c,anchor=anchor)
def coord(n):
 return 2*math.pi*n
def scene(i,h):
 x=i%3; y=i//3; w,a=atlas.size
 tile=atlas.crop((round(x*w/3)+3,round(y*a/2)+3,round((x+1)*w/3)-3,round((y+1)*a/2)-3))
 return ImageOps.fit(tile,(W,h),method=Image.Resampling.LANCZOS).convert('RGBA')
def finish(slug,frames,dt=110):
 frames=[x.convert('RGB') for x in frames]
 frames[0].save(out/(slug+'-still.webp'),quality=90,method=5)
 frames[0].save(out/(slug+'.webp'),save_all=True,append_images=frames[1:],loop=0,duration=dt,quality=81,method=4,minimize_size=True)
def lines(d,x,y,txt,w,n=24,height=31):
 words=txt.split(); row=''
 for word in words:
  trial=(row+' '+word).strip()
  if row and f(n,False).getlength(trial)>w:
   show(d,x,y,row,n,'#f4eadc',False); y+=height; row=word
  else:row=trial
 if row:show(d,x,y,row,n,'#f4eadc',False)
 return y+height
def rgb(color): return tuple(bytes.fromhex(color[1:]))
def particles(im,q,accent,seed,region=(0,0,1050,340)):
 r=random.Random(seed); fx=Image.new('RGBA',im.size); d=ImageDraw.Draw(fx)
 for j in range(22):
  x0,y0,x1,y1=region
  p=(q+r.random())%1; x=r.uniform(x0,x1)+18*math.sin(coord(p)); y=r.uniform(y0,y1)-44*p; z=r.choice([1,2,3])
  d.ellipse((x-z,y-z,x+z,y+z),fill=(*rgb(accent),int(205*math.sin(math.pi*p))))
 im.alpha_composite(fx)
def plate(im,box,color,kind=0):
 x,y,xx,yy=box; d=ImageDraw.Draw(im); v=18+kind*3
 p=[
  [(x+v,y),(xx-v,y),(xx,y+v),(xx,yy-v),(xx-v,yy),(x+v,yy),(x,yy-v),(x,y+v)],
  [(x,y+16),(x+21,y),(xx,y),(xx,yy-18),(xx-23,yy),(x,yy)],
  [(x,y),(xx-43,y),(xx,y+39),(xx,yy),(x+28,yy),(x,yy-28)],
  [(x+22,y),(xx-25,y),(xx,y+22),(xx,yy),(x,yy),(x,y+22)],
  [(x,y),(xx,y),(xx,yy-32),(xx-32,yy),(x+32,yy),(x,yy-32)],
  [(x,y),(xx,y),(xx,yy),(x,yy)],
 ][kind % 6]
 d.polygon(p,fill='#101721',outline=color,width=3)
 d.line((x+24,y+9,xx-24,y+9),fill='#343441',width=2)
 d.line((x+24,yy-9,xx-24,yy-9),fill='#070b11',width=2)
def sprite(im,key,cx,bottom,w,h,q):
 cut=faces[key].copy(); cut.thumbnail((w,h),Image.Resampling.LANCZOS)
 cut=cut.rotate(2.9*math.sin(coord(q)),Image.Resampling.BICUBIC,expand=True)
 im.alpha_composite(cut,(round(cx-cut.width/2),round(bottom-cut.height)))
def project(slug,title,tag,body,button,unit,idx,color,left=True):
 h=345; base=scene(idx,h); frames=[]
 for i in range(14):
  q=i/14; im=base.copy(); shade=Image.new('RGBA',im.size,(6,10,17,70)); im.alpha_composite(shade)
  d=ImageDraw.Draw(im); d.line((24,306,1026,306),fill=color,width=2)
  cx=805 if left else 213; x=49 if left else 433
  if idx in (0,3):d.ellipse((cx-137,255,cx+137,311),outline=color,width=3)
  if idx==1:
   for radius in (112,137):
    d.arc((cx-radius,65,cx+radius,65+radius*2),int(q*360),int(q*360)+270,fill=color,width=3)
  if idx==2:
   for j in range(3):
    yy=91+j*64; d.line((43+19*math.sin(coord(q+j/3)),yy,354,yy),fill='#e2a263',width=2)
  if idx==4:
   for a in range(5):d.line((664+a*61,297,701+a*49,220),fill=color,width=2)
  if idx==5:
   d.regular_polygon((cx,172,129),6,rotation=30+q*60,outline=color,width=3)
  plate(im,(x,51,x+568,297),color,idx); d=ImageDraw.Draw(im)
  show(d,x+30,76,tag,17,color)
  show(d,x+28,108,title,43 if len(title)<18 else 37)
  end_text=lines(d,x+31,160,body,505,22,25)
  assert end_text<=265,(title,end_text)
  d.rounded_rectangle((x+29,254,x+min(509,65+int(f(16).getlength(button))),285),radius=8,fill=color)
  show(d,x+42,260,button,16,'#10131d')
  d.ellipse((cx-89,285,cx+89,310),fill='#131421')
  # Overlap the border while keeping the text unobscured.
  sprite(im,unit,cx,306+(12 if idx==2 else 6)*math.sin(coord(q)),346,320,q)
  particles(im,q,color,71+idx,(cx-140,59,cx+141,294))
  frames.append(im)
 finish(slug,frames)
projects=[
 ('drishtinet','DrishtiNet','01 / VILLAGE GUARDIAN','Local-first security research. Authorized telemetry, local anomaly scoring and evidence you can trace.','GITHUB  ↗','golem',0,'#dda3ff',True),
 ('sdat','SDAT Niriksha','02 / THE RUNE LIBRARY','A Python CLI that checks architecture claims against code and produces evidence-backed audit reports.','PYPI  ↗','wizard',1,'#8bd9fb',False),
 ('r3flex','R3FLEX','03 / THE SKY DOCK','Supply-chain dashboard for spotting disruptions, comparing routes and reviewing proposed actions.','GITHUB  ↗','balloon',2,'#ffd084',False),
 ('trace','Phygital Trace','04 / THE SCOUT SHRINE','Team prototype for tracing capture provenance with device signals and blockchain attestations.','TEAM REPOSITORY  ↗','healer',3,'#a2f5b2',True),
 ('python-games','Games Using Python','05 / THE DUNGEON ARCADE','Small desktop games that explore game loops, input and UI with Pygame and Tkinter.','GITHUB  ↗','witch',4,'#ffb18b',True),
 ('player','Subhadip Paul','PLAYER PROFILE / BUILDER CLASS','Third-year CS student at NSHM Knowledge Campus, Kolkata. I build agent workflows and telemetry pipelines, and fix bugs upstream.','GITHUB ACTIVITY  ↗','builder',5,'#ffd882',True)]
for p in projects:project(*p)
def training():
 for n in range(2):
  h=485; base=scene(4 if n==0 else 3,h); frames=[]
  for i in range(24):
   q=i/24; im=base.copy(); im.alpha_composite(Image.new('RGBA',im.size,(4,9,16,190)))
   d=ImageDraw.Draw(im)
   show(d,36,23,'TRAINING GROUNDS' if n==0 else 'SPECIALIST CAMPS',32)
   show(d,39,67,'Self-assessed targets are labeled. Unrated tracks show no percentage.',20,'#d4c8a7',False)
   for row,(label,k,value,color) in enumerate(s['ROLES'][n*4:n*4+4]):
    y=103+92*row
    d.rounded_rectangle((35,y,1015,y+79),radius=15,fill='#131c29',outline=color,width=2)
    show(d,55,y+10,label,23)
    show(d,980,y+10, f'{value}%' if value else 'UNRATED',21,color,anchor='ra')
    a,b=70,945; rail=y+59; maximum=(b-a)*(value or 100)/100
    phase=(q+row*.09)%1
    # Ping-pong easing: the rated fill and troop use exactly the same rounded edge.
    travel=(1-math.cos(coord(phase)))/2
    end=a+round(maximum*(.12+.88*travel))
    d.rounded_rectangle((a,rail-6,b,rail+7),radius=6,fill='#050a10',outline='#57606b')
    if value:
     d.rounded_rectangle((a,rail-5,end,rail+6),radius=5,fill=color)
     d.line((a+5,rail-3,end-2,rail-3),fill='#fff3c4',width=2)
    else:
     for dot in range(a+8,b-7,20):d.ellipse((dot,rail-1,dot+4,rail+3),fill=color)
    sprite(im,k,end,rail+22+3*math.sin(coord(q)*3+row),64,58,q*3+row/7)
   frames.append(im)
  finish('training-'+str(n+1),frames,100)
training()
def screens(slug,title,detail,idx,color,unit):
 h=200; base=scene(idx,h); frames=[]
 for i in range(10):
  q=i/10; im=base.copy(); im.alpha_composite(Image.new('RGBA',im.size,(9,13,20,115)))
  d=ImageDraw.Draw(im); d.line((20,170,1030,170),fill=color,width=3)
  plate(im,(38,26,835,163),color,idx); d=ImageDraw.Draw(im)
  show(d,65,45,title,34); lines(d,68,97,detail,670,22,26)
  sprite(im,unit,906,181+7*math.sin(coord(q)),196,178,q)
  particles(im,q,color,93+idx,(760,38,1010,167))
  frames.append(im)
 finish(slug,frames)
for args in [
 ('resource','Resource Inventory','Public code by language, measured in bytes rather than skill points.',3,'#86dfbf','gold-chest'),
 ('clan','Clan War Log','Upstream work in RagLeap Core, OpenFlow and PQ Readiness.',0,'#c8afff','barbarian'),
 ('legend','Legend League','Hyderabad regional finalist · DrishtiNet · Startup Buildathon India 2026.',1,'#bdc7ff','golem'),
 ('titan','Titan League','MLH Hacktoberfest Hack Day winner · SDAT Niriksha.',5,'#ffbd76','wizard'),
 ('champion','Champion League','MLH Hacktoberfest Hack Day winner · Samanvaya Sūtra.',4,'#fbabaf','archer'),
 ('master','Master League','FusioniX ’26 x402 track joint winner · Credow on Algorand.',2,'#fce29e','balloon'),
 ('languages','Gold Treasury','C · C++ · Python · JavaScript · TypeScript · Rust · Go',2,'#ffdf8f','gold-chest'),
 ('front','The Wall Foundry','React · Next.js · Tailwind CSS · Three.js · Framer Motion · Blender · Figma',3,'#91dcad','walls'),
 ('back','Engine Room','Node.js · Express.js · Django · Flask',4,'#ffac7b','eagle'),
 ('database','Elixir Vault','PostgreSQL · MongoDB · MySQL · SQLite · Redis · Kafka',0,'#eaa5fe','elixir-orb'),
 ('agent','Air Defense','LangGraph · LangChain · RAG · LLMs · MCP · neural networks · n8n',1,'#8de8ff','air-defense'),
 ('workshop','Builder Workshop','Shell · Linux · Git · GitLab · GitHub · Docker · Kubernetes · Android Studio',5,'#fad191','workshop'),
 ('ledger','Village Ledger','Public contributions, repositories and pull requests.',5,'#9bcbf2','builder'),
 ('campfire','Campfire','Build small. Test well. Share the work.',4,'#ffc6a5','healer'),
]:screens(*args)
def hero():
 h=575
 raw=Image.open(root/'assets/village3d/source/hall-isolated.webp').convert('RGBA')
 raw=raw.crop(raw.getbbox()); raw.thumbnail((464,450),Image.Resampling.LANCZOS)
 frames=[]
 for i in range(16):
  q=i/16; im=Image.new('RGBA',(W,h),'#090e19'); d=ImageDraw.Draw(im)
  for y in range(h):
   fact=math.sin(math.pi*y/h)
   d.line((0,y,W,y),fill=(int(11+18*fact),int(18+22*fact),int(33+28*fact)))
  d.rounded_rectangle((3,3,1047,h-4),radius=30,outline='#b39255',width=3)
  d.rounded_rectangle((11,11,1039,h-12),radius=22,outline='#3b3b4a',width=1)
  d.arc((298,146,752,608),194,346,fill='#755c36',width=2)
  for x in (70,980):
   d.polygon(((x,405),(x+10,415),(x,425),(x-10,415)),fill='#be9a51')
  show(d,525,37,'BUILDER’S VILLAGE  /  TOWN HALL',22,'#f7d78a',anchor='ma')
  # Name is on the back layer. The hall rises in front of its center.
  d.text((525,114),'SUBHADIP PAUL',font=f(100),anchor='ma',fill='#f5d98f',stroke_width=2,stroke_fill='#5c4a2d')
  d.ellipse((331,468,719,507),fill='#101626',outline='#4b4136',width=2)
  dy=round(12*math.sin(coord(q)))
  im.alpha_composite(raw,((W-raw.width)//2,501-raw.height+dy))
  d=ImageDraw.Draw(im)
  d.rounded_rectangle((287,522,763,557),radius=11,fill='#111b29',outline='#9d814a')
  show(d,525,531,'SUBHADIP PAUL  /  THIRD-YEAR CS STUDENT',17,'#fbebc1',anchor='ma')
  particles(im,q,'#f9ce7a',450,(85,190,965,512))
  frames.append(im)
 finish('hero',frames,125)
if (root/'assets/village3d/source/hall-isolated.webp').exists():
 hero()
