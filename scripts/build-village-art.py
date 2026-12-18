#!/usr/bin/env python3
"""Compile the imagegen artwork into GitHub-friendly WebP loops and static alternatives.
Sources are in assets/village3d/source; no network or game API is needed.
"""
import math, random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'assets'/'village3d'
SRC=OUT/'source'
OUT.mkdir(parents=True,exist_ok=True)
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
TEXT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
SERIF='/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
INK='#101816'; GOLD='#f3d794'; MUTED='#cecfbb'; EDGE='#88663f'
def font(size,path=FONT): return ImageFont.truetype(path,size)
def text(d,xy,t,s=26,fill=GOLD,path=FONT,**kw): d.text(xy,t,font=font(s,path),fill=fill,**kw)
def fit(t,s,width,path=FONT):
 while font(s,path).getlength(t)>width and s>12:s-=1
 return s
def bg(w,h):
 im=Image.new('RGB',(w,h))
 d=ImageDraw.Draw(im)
 for y in range(h):
  q=y/max(1,h-1)
  d.line((0,y,w,y),fill=(int(34-14*q),int(44-17*q),int(34-12*q)))
 d.rounded_rectangle((1,1,w-2,h-2),radius=16,outline=EDGE,width=2)
 return im.convert('RGBA')
def output(name, frames, durations=110):
 p=OUT/(name+'.webp'); frames[0].save(OUT/(name+'-still.webp'),quality=88,method=5)
 frames[0].save(p,save_all=True,append_images=frames[1:],duration=durations,loop=0,quality=81,method=4,minimize_size=True)
def art_source(name): return Image.open(SRC/name).convert('RGBA')
def sprite_file(seq, i, cols, rows):
 sheet=art_source(seq)
 w,h=sheet.size
 cell=sheet.crop((round((i%cols)*w/cols),round((i//cols)*h/rows),round(((i%cols)+1)*w/cols),round((i//cols+1)*h/rows)))
 # Matte is purpose-built neon mint; preserve green cloth and painted lichen.
 data=cell.load()
 for y in range(cell.height):
  for x in range(cell.width):
   r,g,b,a=data[x,y]
   if g>177 and g-r>88 and b-r>43 and 24<g-b<139:
    strength=min(1,(g-r-88)/23,(b-r-43)/23,(g-177)/23)
    data[x,y]=(r,g,b,int(255*(1-strength)))
 bounds=cell.getbbox()
 if not bounds: raise ValueError(f'empty asset {seq}/{i}')
 return cell.crop(bounds)
def place(canvas, png, cx, bottom, w,h):
 img=png.copy()
 img.thumbnail((w,h),Image.Resampling.LANCZOS)
 canvas.alpha_composite(img,(round(cx-img.width/2),round(bottom-img.height)))
def corners(im):
 d=ImageDraw.Draw(im)
 w,h=im.size
 d.rounded_rectangle((2,2,w-3,h-3),radius=20,outline='#b18a4a',width=3)
 d.rounded_rectangle((8,8,w-9,h-9),radius=16,outline='#594a31',width=1)
 return im
def trim_crop(raw,w,h,t=0):
 # Keep the upper Game Hall tower in view. The scene extends to the sides.
 scale=max(w/raw.width,h/raw.height)* (1+.023*t)
 nw,nh=round(raw.width*scale),round(raw.height*scale)
 tmp=raw.resize((nw,nh),Image.Resampling.LANCZOS)
 x=round((nw-w)*.52);y=round((nh-h)*.055)
 return tmp.crop((x,y,x+w,y+h)).convert('RGBA')
def shadow_scene(im):
 w,h=im.size;shade=Image.new('RGBA',(w,h)); d=ImageDraw.Draw(shade)
 for x in range(w):
  u=x/w
  a=int(212*(1-min(1,max(0,(u-.29)/.40)))+11)
  d.line((x,0,x,h),fill=(5,13,11,a))
 im.alpha_composite(shade)
def embossed(im,xy,t,size):
 d=ImageDraw.Draw(im)
 d.text((xy[0],xy[1]+4),t,font=font(size,SERIF),fill='#624222',stroke_width=2,stroke_fill='#100e08')
 mask=Image.new('L',im.size); md=ImageDraw.Draw(mask);md.text(xy,t,font=font(size,SERIF),fill=255)
 gleam=Image.new('RGBA',im.size); gd=ImageDraw.Draw(gleam)
 y0=xy[1]+size*.22
 for y in range(im.height):
  p=max(0,min(1,(y-y0)/size*.9))
  gd.line((0,y,im.width,y),fill=(255,int(240-p*64),int(184-p*94),255))
 im.paste(gleam,(0,0),mask)
def hero(raw):
 w,h=1180,664
 name='SUBHADIP PAUL'
 random.seed(949); motes=[(random.randint(684,1130),random.randint(260,535),random.randint(1,3),random.random()) for _ in range(23)]
 frames=[]
 for i in range(12):
  t=(1-math.cos(i*2*math.pi/15))/2
  im=trim_crop(raw,w,h,0)
  shifted=trim_crop(raw,w,h,t*.34)
  right=Image.new('L',(w,h))
  rd=ImageDraw.Draw(right)
  for x in range(530,w):
   rd.line((x,0,x,h),fill=min(255,round((x-530)*255/120)))
  im.paste(shifted,(0,0),right)
  shadow_scene(im);d=ImageDraw.Draw(im)
  d.rounded_rectangle((50,67,341,106),radius=17,fill='#24291d',outline='#bea263',width=1)
  text(d,(68,77),'TOWN HALL / BUILDER PROFILE',15)
  size=fit(name,68,539,SERIF)
  embossed(im,(47,174),name,size)
  d.line((52,284,504,284),fill='#a88c4f',width=1)
  text(d,(52,305),'THIRD-YEAR COMPUTER SCIENCE STUDENT',19,'#fff0ce')
  text(d,(52,347),'Agentic automation • System design • Open source',17,MUTED,TEXT)
  d.rounded_rectangle((53,419,304,462),radius=7,fill='#66502b',outline='#d0a76a',width=2)
  text(d,(68,429),'01  /  BUILDER’S VILLAGE',16,'#fff1cb')
  gl=Image.new('RGBA',im.size);g=ImageDraw.Draw(gl)
  for x,y,r,v in motes:
   q=(i/12+v)%1; yy=y-25*q; xx=x+5*math.sin(q*6.28)
   g.ellipse((xx-r,yy-r,xx+r,yy+r),fill=(255,193,103,int(165*math.sin(math.pi*q))))
  im.alpha_composite(gl)
  frames.append(corners(im).convert('RGB'))
 output('town-hall',frames,155)

TROOPS=['barbarian','archer','goblin','giant','wizard','balloon','golem','builder','healer','witch','elixir','gold']
PROPS=['air-defense','walls','eagle','gold-chest','elixir-orb','workshop']
ROLES=[('Agentic automation development','barbarian',90,'#d7a656'),('System design & pipelines','archer',85,'#c78db8'),('Database management','goblin',None,'#a4c76a'),('Backend development','giant',None,'#ee9a64'),('Frontend development & design','wizard',None,'#73aeec'),('Android application development','builder',None,'#eec87a'),('Defensive security & telemetry','golem',None,'#b7a0d6'),('Open-source testing & CI','healer',None,'#92d0bc')]
PROJECTS=[('drishtinet','DRISHTINET','THE VILLAGE GUARDIAN','golem','#bcadef'),('sdat','SDAT NIRIKSHA','THE ARCHITECTURE MAGE','wizard','#8eb8fc'),('r3flex','R3FLEX','THE CARGO SQUADRON','balloon','#f5ad78'),('trace','PHYGITAL TRACE','THE PROVENANCE SCOUT','healer','#b5e0c5'),('python-games','GAMES USING PYTHON','THE SKELETON ARCADE','witch','#df9de0')]
def quests(sprites):
 w,h=1110,586
 frames=[]
 for i in range(18):
  im=bg(w,h);d=ImageDraw.Draw(im)
  text(d,(28,18),'TRAINING GROUNDS',25)
  text(d,(28,53),'Eight paths. Solid bars show the two self-rated skills.',15,MUTED,TEXT)
  for j,(title,k,v,color) in enumerate(ROLES):
   yy=100+59*j
   d.rounded_rectangle((25,yy,1084,yy+45),radius=8,fill='#273226',outline='#4c5847')
   text(d,(45,yy+12),title,18,'#fcf0d6')
   x=440;twidth=500; track=yy+26
   d.rounded_rectangle((x,track,x+twidth,track+7),radius=4,fill='#111914')
   d.line((x,track,x+twidth,track),fill='#596450',width=1)
   if v is None:
    for dash in range(x+8,x+115,12):d.line((dash,track+3,dash+5,track+3),fill=color,width=1)
    travel=102; label='UNRATED'
   else:
    travel=round(twidth*v/100);label=f'{v}%'
    d.rounded_rectangle((x,track,x+travel,track+7),radius=4,fill=color)
    d.line((x+3,track+1,x+travel-3,track+1),fill='#f3d794',width=1)
   phase=(i/18+(j*.089 if j>=2 else 0))%1
   motion=min(1,phase/.63) if i else (1 if v else .6)
   pos=x+travel*motion
   place(im,sprites[k],pos,track+8+2*math.sin(i*math.pi*.76+j),47,53)
   text(d,(1058,yy+17),label,17,color,anchor='ra')
  frames.append(im.convert('RGB'))
 output('training-grounds',frames,105)
def projects(sprites,raw):
 for slug,name,tag,unit,g in PROJECTS:
  frames=[]
  for i in range(14):
   w,h=1000,248;im=bg(w,h);d=ImageDraw.Draw(im)
   landscape=trim_crop(raw,w,h,0).filter(ImageFilter.GaussianBlur(1.5))
   im.alpha_composite(landscape,(0,0))
   overlay=Image.new('RGBA',im.size); od=ImageDraw.Draw(overlay)
   for x in range(w):od.line((x,0,x,h),fill=(12,21,16,max(28,245-int(max(0,x-360)*.69))))
   im.alpha_composite(overlay)
   d=ImageDraw.Draw(im); d.ellipse((697,212,877,236),fill=(12,18,17,180))
   if unit=='balloon': dy=12*math.sin(i*2*math.pi/14)
   else:dy=4*math.sin(i*2*math.pi/14)
   place(im,sprites[unit],786,230+dy,230,223)
   text(d,(39,41),tag,15,g);embossed(im,(34,84),name,fit(name,53,590,SERIF))
   text(d,(39,173),'PROJECT PROFILE   •   BUILDER’S VILLAGE',15,MUTED)
   frames.append(corners(im).convert('RGB'))
  output(slug,frames,118)
def prop_cards(sprites):
 for k in PROPS:
  frames=[]
  for i in range(10):
   im=bg(168,156);d=ImageDraw.Draw(im)
   d.ellipse((25,108,143,143),fill='#171c14',outline='#645633',width=2)
   place(im,sprites[k],84,128+math.sin(i*2*math.pi/10)*4,137,121)
   frames.append(im.convert('RGB'))
  output(k,frames,140)
def trophy_crests(sprites):
 for slug,g in [('legend','#e5b0fa'),('titan','#f0b56a'),('champion','#f39584'),('master','#acd1ee')]:
  for i in range(9):
   im=bg(138,127);d=ImageDraw.Draw(im)
   q=math.sin(i*2*math.pi/9)
   d.polygon([(39,37),(69,20),(99,37),(91,81),(69,102),(47,81)],fill=g,outline='#f1d496',width=2)
   d.polygon([(39,37),(50,42),(69,87),(69,102),(47,81)],fill='#664942')
   d.polygon([(50,42),(69,29),(89,42),(85,75),(69,89),(55,75)],fill='#312936',outline='#fff2cf',width=2)
   p=[(69+math.sin(k*math.pi/5)*(19 if k%2==0 else 9),60-math.cos(k*math.pi/5)*(19 if k%2==0 else 9)) for k in range(10)]
   d.polygon(p,fill='#f6d990',outline='#fff0be')
   x=100+q*5;y=38-q*8
   d.line((x-5,y,x+5,y),fill='#fae1ab',width=1);d.line((x,y-5,x,y+5),fill='#fae1ab',width=1)
   if i==0:frames=[]
   frames.append(im.convert('RGB'))
  output('crest-'+slug,frames,135)
if __name__=='__main__':
 hall=art_source('townhall.webp')
 troops={k:sprite_file('troops.webp',i,4,3) for i,k in enumerate(TROOPS)}
 props={k:sprite_file('props.webp',i,3,2) for i,k in enumerate(PROPS)}
 sprites=troops|props
 hero(hall);quests(sprites);projects(sprites,hall);prop_cards(sprites);trophy_crests(sprites)
