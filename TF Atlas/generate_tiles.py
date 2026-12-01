from PIL import Image,ImageDraw,ImageFilter
import random,math
from pathlib import Path
P=Path(__file__).parent; (P/'tiles').mkdir(exist_ok=True); (P/'icons').mkdir(exist_ok=True)
colors=['#252a35','#245b79','#c2aa72','#51413b','#897354','#829b59','#777c83','#62844d','#365b3b','#90965d','#8e8978','#929ba2','#d2ac70','#526e58','#78834a','#32263e','#368cae','#a17a4c','#a5c4d5','#a94e35','#706580','#9690a4']
for k,c in enumerate(colors):
 r=random.Random(k+90); im=Image.new('RGB',(256,256),c); base=im.getpixel((0,0)); pix=im.load(); noise=Image.new('L',(32,32)); noise.putdata([r.randrange(256) for _ in range(1024)]); noise=noise.resize(im.size,Image.Resampling.BICUBIC); np=noise.load()
 def shade(v):return tuple(max(0,min(255,x+v)) for x in base)
 for y in range(256):
  for x in range(256):pix[x,y]=shade(int((np[x,y]-128)*.24+r.gauss(0,3)))
 d=ImageDraw.Draw(im)
 def shadow(x,y,w,h):d.ellipse((x-w+4,y-h+5,x+w+4,y+h+5),fill=shade(-24))
 def tree(x,y,s):
  shadow(x,y,s,s//2); d.line((x,y,x,y-s),fill='#574b35',width=3)
  for j in range(3):
   yy=y-j*s*.46; w=s*(1-j*.22); d.polygon([(x-w,yy),(x,yy-s*1.35),(x+w,yy)],fill=shade(-36+j*5)); d.polygon([(x-w,yy),(x,yy-s*1.35),(x-2,yy-3)],fill=shade(18+j*4)); d.line((x-w,yy,x-2,yy-3),fill=shade(-12),width=1)
 def rock(x,y,s,snow=False):
  shadow(x,y,s,s//3); peak=(x-s*.15,y-s*1.35); d.polygon([(x-s,y),peak,(x+s,y),(x+s*.35,y+s*.2)],fill=shade(-35)); d.polygon([(x-s,y),peak,(x+s*.1,y-s*.05)],fill=shade(29)); d.line((peak,(x+s*.1,y-s*.05),(x+s*.35,y+s*.2)),fill=shade(5),width=2)
  if snow:d.polygon([peak,(x-s*.48,y-s*.82),(x-s*.15,y-s*.92),(x+s*.1,y-s*.72),(x+s*.27,y-s*.82)],fill='#e4e8e4')
 for _ in range(1100):
  x,y=r.randrange(256),r.randrange(256); d.line((x,y,x+r.randrange(1,5),y-1),fill=shade(r.randint(-15,15)))
 if k in (1,16,18,2):
  if k==2:d.rectangle((0,0,256,83),fill='#397b94');d.line([(x,83+7*math.sin(x/21)) for x in range(256)],fill='#e4d5ad',width=7)
  for _ in range(75):
   x,y=r.randrange(-20,256),r.randrange(0,83 if k==2 else 256); w=r.randrange(12,50); d.arc((x,y,x+w,y+8),10,170,fill=shade(30) if k!=2 else '#82b5bd',width=2)
 elif k in (7,8,14):
  pts=sorted([(r.randrange(15,242),r.randrange(25,242),r.randrange(9,19)) for _ in range({7:12,8:32,14:24}[k])],key=lambda p:p[1]);
  for x,y,s in pts:
   if k!=14:tree(x,y,s)
   else:
    shadow(x,y,s,s//2)
    for j in range(5):
     a,b=x+r.randrange(-s,s),y+r.randrange(-s,2);d.ellipse((a-6,b-5,a+6,b+5),fill=shade(r.randrange(-25,35)))
 elif k in (9,10,11,17):
  for x,y,s in [(50,83,35),(151,92,52),(89,175,48),(204,210,35)]:
   if k==9:shadow(x,y,s,s//2);d.ellipse((x-s,y-s//2,x+s,y+s//3),fill=shade(-10));d.arc((x-s,y-s//2,x+s,y+s//3),180,320,fill=shade(30),width=5)
   else:rock(x,y,s,k==11)
 elif k in (6,20):
  for y in (35,105,175):
   for x in (35,105,175):
    x1=x+r.randrange(-12,12);y1=y+r.randrange(-12,12);shadow(x1+15,y1+20,23,15);d.rectangle((x1,y1,x1+32,y1+34),fill=shade(-15),outline=shade(35),width=2);d.polygon([(x1-4,y1),(x1+16,y1-15),(x1+36,y1),(x1+16,y1+9)],fill=shade(24) if k==6 else shade(-25));d.line((x1+16,y1-15,x1+16,y1+9),fill=shade(45),width=2);d.rectangle((x1+12,y1+19,x1+20,y1+34),fill=shade(-55))
 elif k in (3,4,19):
  for _ in range(35):
   x,y=r.randrange(256),r.randrange(256); pts=[(x,y),(x+8,y+9),(x+3,y+20),(x+15,y+28)];d.line(pts,fill=shade(-45),width=4);d.line(pts,fill='#f3a34b' if k==19 else shade(-20),width=1)
  if k==4:
   for _ in range(20):x,y=r.randrange(256),r.randrange(256);d.line((x,y,x+4,y-8),fill='#a5a16a',width=2)
 elif k==13:
  for _ in range(14):
   x,y=r.randrange(256),r.randrange(256);d.ellipse((x-18,y-7,x+18,y+7),fill='#36565a');d.arc((x-18,y-7,x+18,y+7),0,180,fill='#77918a',width=2)
   for j in range(5):d.line((x+j*3,y,x+j*3-4,y-15-r.randrange(8)),fill=shade(35),width=2)
 elif k==21:
  for _ in range(18):
   x,y=r.randrange(256),r.randrange(256);s=r.randrange(5,22);d.ellipse((x-s,y-s//2,x+s,y+s//2),fill=shade(-24),outline=shade(18),width=2);d.arc((x-s,y-s//2,x+s,y+s//2),0,180,fill=shade(40),width=3)
 elif k==15:
  for x in range(-256,256,24):d.line((x,0,x+256,256),fill=shade(13),width=4)
 elif k in (5,12):
  for _ in range(55):
   x,y=r.randrange(256),r.randrange(256)
   if k==5:d.line((x-4,y-7,x,y,x+5,y-9),fill=shade(24),width=2)
   else:d.arc((x-18,y-7,x+18,y+7),190,345,fill=shade(25),width=2)
 im.resize((128,128),Image.Resampling.LANCZOS).save(P/'tiles'/f'{k:02}.png')
# distinct hand-drawn pictograms, transparent outside medallion
for i in range(1,18):
 im=Image.new('RGBA',(96,96));d=ImageDraw.Draw(im); c=['#a8d875','#d0b79b','#77d5ff','#e1b78b','#d0a1ff','#ff9185','#f4cd72','#c0b7ce','#78e4da','#e1a56f','#c9c9d8','#e4c18c','#f5dfa0','#f4a092','#f7d58a','#8be5b4','#a9ccff'][i-1];d.ellipse((5,5,91,91),fill='#17232d',outline=c,width=5)
 def line(p,w=7):d.line(p,fill=c,width=w,joint='curve')
 def poly(p):d.polygon(p,fill=c)
 if i==1:line([(48,73),(48,32)]);d.ellipse((22,23,49,48),fill=c);d.ellipse((47,14,72,42),fill=c)
 elif i==2:poly([(17,72),(47,22),(77,72)]);line([(50,36),(59,48),(49,60)],4)
 elif i==3:poly([(48,19),(27,53),(28,65),(38,75),(58,75),(69,65),(69,53)]);d.arc((36,46,61,67),0,100,fill='#17232d',width=4)
 elif i==4:poly([(17,45),(48,20),(79,45)]);d.rectangle((27,44,69,74),fill=c);d.rectangle((43,55,54,74),fill='#17232d')
 elif i==5:poly([(48,14),(72,42),(48,79),(24,42)]);line([(48,14),(48,79)],3)
 elif i==6:d.ellipse((24,19,72,65),fill=c);d.rectangle((34,56,62,75),fill=c);[d.ellipse((x,37,x+13,50),fill='#17232d') for x in (31,52)]
 elif i==7:poly([(48,16),(63,42),(57,55),(37,55),(30,42)]);d.rectangle((24,60,72,72),fill=c)
 elif i==8:d.rounded_rectangle((24,18,72,77),radius=23,fill=c);d.rounded_rectangle((36,32,60,80),radius=12,fill='#17232d')
 elif i==9:poly([(34,20),(60,16),(72,73),(24,73)]);d.line([(42,34),(55,47),(41,60),(41,34)],fill='#17232d',width=5)
 elif i==10:poly([(18,32),(78,32),(61,48),(54,48),(54,65),(69,72),(27,72),(42,65),(42,48),(28,48)])
 elif i==11:d.rectangle((25,36,71,74),fill=c);[d.rectangle((x,23,x+12,42),fill=c) for x in (25,42,59)]
 elif i==12:line([(28,74),(65,30)],10);poly([(45,19),(76,43),(65,55),(34,31)])
 elif i==13:poly([(17,37),(48,18),(79,37)]);[d.rectangle((x,41,x+9,69),fill=c) for x in (25,43,61)];d.rectangle((19,70,77,77),fill=c)
 elif i==14:line([(23,23),(73,73)],8);line([(73,23),(23,73)],8);line([(23,56),(40,73)],6);line([(56,73),(73,56)],6)
 elif i==15:d.rounded_rectangle((26,19,70,77),radius=7,fill=c);[d.line((34,y,62,y),fill='#17232d',width=4) for y in (35,47,59)]
 elif i==16:line([(29,76),(29,19)]);poly([(34,21),(76,28),(34,50)])
 else:d.ellipse((34,18,62,47),fill=c);d.pieslice((19,42,77,95),180,360,fill=c)
 im.resize((64,64),Image.Resampling.LANCZOS).save(P/'icons'/f'{i:02}.png')
