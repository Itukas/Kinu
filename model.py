import sys,re,os,json,struct,shutil,subprocess,tempfile,queue,threading,time,traceback
from pathlib import Path
HOME=Path(__file__).resolve().parent
BIN=HOME/'bin'
import numpy as np
import motion
from PIL import Image,ImageEnhance,ImageTk,ImageDraw,ImageFont
import tkinter as tk
from tkinter import ttk, filedialog,messagebox
def run(cmd):
 r=subprocess.run(cmd,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=300,env=dict(os.environ,DOTNET_ROOT=str(BIN),DOTNET_MULTILEVEL_LOOKUP='0'))
 if r.returncode:raise ValueError((r.stderr or r.stdout).decode('utf8','replace')[:480] or '子程序退出 '+str(r.returncode))
 return r.stdout.decode('utf8','replace').strip()
def norm(s):return re.sub('[^a-z0-9]','',s.lower().split(':')[-1])
def sleeve_weights(v,P,mesh):
 # Helper chains driven by constraints can collapse to the chest on export.
 for side in (0,25):
  a,b,c=[P[k+side] for k in (9,13,14)]
  length=np.linalg.norm(c-a)
  if length<1e-5:continue
  axis=(c-a)/length
  rel=v[:,:3]-a
  u=rel@axis/length
  radius=np.linalg.norm(rel-u[:,None]*length*axis,axis=1)/length
  if not np.any((u>.62)&(radius<.26)&(v[:,8]==6)) and not re.search("jacket|sleeve|outer|上着|袖|外套",mesh,re.I):continue
  def smooth(x):
   x=np.clip(x,0,1);return x*x*(3-2*x)
  factor=smooth((u-.025)/.21)*smooth((.48-radius)/.19)
  mask=(factor>0)&np.isin(v[:,8],[6,7+side,9+side,13+side,14+side])
  m=factor[mask];x=u[mask];elbow=np.linalg.norm(b-a)/length
  lower=smooth((x-elbow+.13)/.26);hand=smooth((x-.93)/.13)
  v[mask,8:12]=[6,9+side,13+side,14+side]
  v[mask,12:]=np.stack((1-m,m*(1-lower),m*lower*(1-hand),m*lower*hand),1)

def read_fbx(kinu=None):
 with open(kinu or 'raw','rb') as f:
  if kinu and f.read(8) not in (b'KINU1200',b'KINU1300'):raise ValueError('文件格式不兼容，请使用随附的 Unity 导出插件。')
  return parse_geometry(f,bool(kinu))
def align_snapshot(P,meshes):
 # Fit root-relative scale perpendicular to each digit. Along the digit
 # the weighted centre lies beyond the joint and would bias the estimate.
 samples={14:[],39:[]}
 for h,values in samples.items():
  for i in range(h+4,h+16,3):
   if i not in P or i+1 not in P:continue
   u=P[i+1]-P[i]
   u=u/max(np.linalg.norm(u),1e-9)
   a=P[i]-u*(u@P[i])
   if np.linalg.norm(a)<1e-5:continue
   total=0.;centre=np.zeros(3)
   for _,v,_ in meshes:
    w=((v[:,8:12]==i)*v[:,12:]).sum(1)
    if w.any():
     total+=w.sum()
     centre+=w@v[:,:3]
   if total<3:continue
   centre/=total
   scale=(centre@a)/(a@a)
   residual=centre-scale*P[i]
   if np.linalg.norm(residual)<2.5*np.linalg.norm(P[i+1]-P[i]):
    values.append(scale)
 if min(map(len,samples.values()))<3:return
 ratios=np.array(samples[14]+samples[39])
 factor=np.median(ratios)
 if .6<factor<1.6 and abs(factor-1)>.025 and np.max(abs(ratios-factor))<.018:
  for point in P.values():point*=factor

def parse_geometry(f,unity):
 def read(n):
  if n<0 or n>256*1024*1024:raise ValueError('数据段大小异常')
  b=f.read(n)
  if len(b)!=n:raise ValueError('数据不完整，请重新导出')
  return b
 def I():return struct.unpack('<i',read(4))[0]
 def S():return read(I()).decode('utf8','replace')
 count=I()
 if not 0<count<=100000 or (unity and not 19<=count<=49):raise ValueError('无效的骨架')
 nodes=[(S(),I(),np.frombuffer(read(12),'f').astype(float)) for _ in range(count)]
 if unity and any(parent!=-1 for _,parent,_ in nodes):raise ValueError('无效的骨骼层级')
 names={norm(n):j for j,(n,_,_) in enumerate(nodes)}
 matched={}
 def find(i,alias,side=''):
  for k in alias.split():
   for prefix in ([side,side[0]] if side else ['']):
    for key in [prefix+k,k+prefix]:
     if key in names:matched[i]=names[key];return
  raise ValueError('未识别骨骼 '+side+' '+alias+'。请使用标准人形 T / A Pose。')
 for i,key in [(97,'hips pelvis'),(4,'spine spine01'),(6,'chest spine2 spine02 spine1'),(57,'neck neck01'),(58,'head')]:find(i,key)
 for side,j,k in [('left',0,0),('right',25,10)]:
  for i,key in [(7,'shoulder clavicle'),(9,'upperarm arm'),(13,'lowerarm forearm elbow'),(14,'hand wrist')]:find(i+j,key,side)
  for i,key in [(98,'upperleg thigh upleg'),(102,'lowerleg shin calf leg knee'),(105,'foot ankle')]:find(i+k,key,side)
 motion.match_fingers(names,matched)
 lookup={j:i for i,j in matched.items()}
 ids=[]
 for j in range(len(nodes)):
  while j>=0 and j not in lookup:j=nodes[j][1]
  ids.append(lookup.get(j,97))
 Path('fingers.txt').write_text(str(sum(i in matched for i in range(40,55))))
 P={i:nodes[j][2] for i,j in matched.items()}
 A=[];mats={};files={};refs={}
 while (size:=I())!=-1:
  mesh=read(size).decode('utf8','replace')
  materials=[]
  for _ in range(I()):
   name=S() or mesh;ref=S();data=read(I());key=mats.setdefault(name,'tex%03d'%len(mats));materials.append(key)
   if ref:refs[name]=ref.replace(chr(92),'/').split('/')[-1]
   if data:
    p=Path(key+'.img');p.write_bytes(data);files[name]=p
  v=np.frombuffer(read(I()*64),'f').reshape(-1,16).copy()
  v[:,8:12]=np.array(ids)[v[:,8:12].astype(int)]
  total=v[:,12:].sum(1)
  if np.any(total<.0001):raise ValueError('存在未绑定顶点：'+mesh)
  v[:,12:]/=total[:,None]
  v[:,3:6]/=np.maximum(np.linalg.norm(v[:,3:6],axis=1,keepdims=True),1e-8)
  if unity:sleeve_weights(v,P,mesh)
  faces={}
  while (j:=I())!=-1:faces.setdefault(j,[]).append(read(12))
  for j,data in faces.items():
   if j<0 or j>=len(materials):raise ValueError('模型缺少材质：'+mesh)
   tri=np.frombuffer(b''.join(data),'i')
   if tri.min()<0 or tri.max()>=len(v):raise ValueError('网格索引错误')
   q=v[tri]
   if P[14][0]<P[39][0]:q[:,[0,2,3,5]]*=-1
   a=q.reshape(-1,3,16)
   flip=(np.cross(a[:,1,:3]-a[:,0,:3],a[:,2,:3]-a[:,0,:3])*a[:,0,3:6]).sum(1)>0
   a[flip]=a[flip][:,[0,2,1]]
   for start in range(0,len(q),60000):
    verts,ix=np.unique(q[start:start+60000],axis=0,return_inverse=True)
    A.append((materials[j],verts,ix.ravel().astype('i')))
 f.close()
 if not A:raise ValueError('未找到可见的蒙皮网格')
 if P[14][0]<P[39][0]:
  for p in P.values():p[[0,2]]*=-1
 if unity:align_snapshot(P,A)
 low=min(v[:,1].min() for _,v,_ in A)
 def H(i):return P[i][1]
 xs=[low,H(105),H(102),H(98),H(4),H(6),H(9),H(57),H(58)]
 if min(np.diff(xs))<=0:raise ValueError('Unsupported pose or joint heights')
 ys=[.002,.11,.527,.97,1.065,1.24,1.391,1.464,1.532]
 scale=1.53/(H(58)-low)
 with open('bind.geo','wb') as stream:
  for key,v,idx in A:
   short=v.copy()
   motion.grip(short,P,.5)
   motion.grip(v,P)
   change=(v[:,:3]-short[:,:3])*2
   digits=np.zeros_like(change)
   pos=v[:,:3].copy();n=v[:,3:6].copy();x,y,z=pos.T
   X=(x-P[97][0])*scale;Y=np.interp(y,xs,ys)+np.maximum(y-H(58),0)*scale
   Z=(z-P[97][2])*scale+np.interp(y,xs,np.array([.06,.062,-.009,0,0,0,.034,.031,.03])-scale*(np.array([P[i][2] for i in [105,105,102,98,4,6,9,57,58]])-P[97][2]))
   base=np.column_stack((X,Y,Z));dst=base.copy();N=n.copy()
   for sign,j,k in [(1,0,0),(-1,25,10)]:
    dst[:,0]+=(sign*.103-(P[98+k][0]-P[97][0])*scale)*np.clip((H(98)-y)/(H(98)-H(102)),0,1)*(sign*X>0)
    Q={9:[sign*.1716,1.391,.034],13:[sign*.371,1.192,.038],14:[sign*.534,1.029,.016]}
    for b in [9,13,14]:
     i,h=(9,13) if b==9 else (13,14)
     s=P[h+j]-P[i+j];t=np.subtract(Q[h],Q[i])
     angle=lambda a:np.arctan2(a[1],a[0])
     c=np.cos(angle(t)-angle(s));d=np.sin(angle(t)-angle(s))
     R=np.array([[c,d,0],[-d,c,0],[0,0,1]])
     weight=(motion.arm_mask(v[:,8:12],b+j)*v[:,12:]).sum(axis=1)[:,None]
     if b==14:
      digits+=weight*(change@R)*(np.linalg.norm(t)/np.linalg.norm(s))
      if not any(i in P for i in range(15+j,30+j)):
       # Legacy snapshots have wrist weights only. Estimate beyond the palm.
       axis=s/np.linalg.norm(s)
       reach=np.maximum((pos-P[b+j])@axis-.32*np.linalg.norm(s),0)
       digits+=weight*reach[:,None]*(axis@R)*(np.linalg.norm(t)/np.linalg.norm(s))
     dst+=weight*((pos-P[b+j])@R*(np.linalg.norm(t)/np.linalg.norm(s))+Q[b]-base)
     N+=weight*(n@R-n)
   v[:,:3]=dst;v[:,3:6]=N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),.0001)
   if __import__('os').getenv('SEKIRO_STYLE','toon')=='toon':
    label=next(k.lower() for k,t in mats.items() if t==key)
    if any(s in label for s in ('face','eye','iris','瞳','顔')):
     unit=v[:,3:6]
     mix=np.clip((.25-unit[:,2])*.55,0,.56)[:,None]
     smooth=unit*(1-mix)+mix*np.array([0,.54,-.84])
     v[:,3:6]=smooth/np.maximum(np.linalg.norm(smooth,axis=1,keepdims=True),.001)
   if not np.isfinite(v).all():raise ValueError('Nonfinite vertex')
   stream.write(struct.pack('<16sii',key.encode(),len(v),len(idx)));stream.write(v.tobytes());stream.write(digits.tobytes());stream.write(idx.tobytes())
 
 return mats,files,refs,sum(len(i)//3 for _,_,i in A)
def clean(s):return re.sub(r'[\W_]','',s.lower())
def discover(src,folder=None):
 roots=[folder] if folder else [src.parent]
 if not folder:
  for d in (src.parent,src.parent.parent):
   roots.extend(x for x in d.iterdir() if x.is_dir() and x.name.lower() in ('texture','textures','tex','贴图','テクスチャ'))
 matches=[]
 for d in roots:
  matches.extend(p for p in (d.glob('*') if not folder and d==src.parent else d.rglob('*')) if p.suffix.lower() in ('.png','.tga','.bmp','.jpg','.jpeg','.dds','.webp','.psd'))
 return list(set(matches))
def match(mats,files,refs,images):
 paths={}
 for name,key in mats.items():
  k=clean(re.sub(r'\.\d{3}$','',name))
  def score(p):
   t=clean(p.stem)
   return 7 if p.name.lower()==refs.get(name,'').lower() else 6 if t==k else 5 if t.endswith(k) else 4 if any(t.endswith(k+a) for a in ('albedo','diffuse','basecolor','main','color')) else 3 if t.endswith(k.replace('transparent','')) and k.replace('transparent','') else 0
  candidates=sorted(images,key=score,reverse=True)
  if candidates and score(candidates[0]) and (len(candidates)==1 or score(candidates[0])>score(candidates[1])):paths[key]=candidates[0]
  elif name in files:paths[key]=files[name]
 return paths
def group(name):
 s=name.lower()
 for i,terms in enumerate([('hair','tail','髪','发'),('eye','face','iris','瞳','顔','脸'),('body','skin','肌','皮肤')]):
  if any(k in s for k in terms):return 3+i
 return 6
def get_image(p):
 if not p:return Image.new('RGBA',(16,16),(211,198,181,255))
 with Image.open(p) as src:
  im=src.convert('RGBA');im.thumbnail((2048,2048),Image.Resampling.LANCZOS)
  return im.resize(tuple(max(4,2**round(np.log2(a))) for a in im.size))
def export(mats,paths,p,target,settings=motion.DEFAULT):
 motion.write_geo(settings)
 if target.exists():raise ValueError('输出目录已存在，请重新选择。')
 for name,k in mats.items():
  im=adjust(get_image(paths.get(k)),p,group(name))
  im.save(k+'.dds',pixel_format='DXT5')
 for k in ('normal.dds','zero.dds'):shutil.copyfile(BIN/k,k)
 info=run([BIN/'dotnet.exe',BIN/'Pack.dll','build'])
 if len(list(Path('parts').glob('*.dcx')))!=22:raise ValueError('导出包不完整')
 target.mkdir()
 shutil.copytree('parts',target/'parts')
 (target/'使用说明.txt').write_text('退出游戏，先备份 Mod Engine 指定的目录。将 parts 文件夹复制到该目录，默认位置 Sekiro\\mods\\parts。请勿删除备份。\n'+info,encoding='utf-8-sig')
 return info
def adjust(im,p,g):
 rgb=ImageEnhance.Color(im.convert('RGB')).enhance(p[2]/100)
 lut=[min(255,max(0,round(((v-128)*p[1]/100+128)*p[0]*p[g]/10000))) for v in range(256)]
 rgb=rgb.point(lut*3);rgb.putalpha(im.getchannel('A'));return rgb

from lighting import Lighting,SCENES
class Viewer(Lighting):
 def __init__(self,w,h,mats,paths):
  import moderngl as gl
  self.ctx=c=gl.create_standalone_context()
  super().__init__(c,w,h);self.reset()
  self.meshes=[];textures={}
  self.real_fingers=int(Path('fingers.txt').read_text())>=12
  self.buffers=[];self.current=motion.DEFAULT
  with open('bind.geo','rb') as f:
   while head:=f.read(24):
    k,n,m=struct.unpack('<16sii',head);k=k.rstrip(b'\0').decode()
    v=np.frombuffer(f.read(n*64),'f').reshape(n,16);digits=np.frombuffer(f.read(12*n),"f").reshape(n,3);idx=f.read(m*4)
    if k not in textures:
     im=get_image(paths.get(k))
     tex=c.texture(im.size,4,im.tobytes());tex.build_mipmaps();textures[k]=tex
    buf=c.buffer(v.tobytes());self.buffers.append((buf,v,digits))
    va=c.vertex_array(self.pr,[(buf,'3f 3f 2f 4f 4f','p','n','uv','bones','weights')],c.buffer(idx))
    self.meshes.append((va,textures[k],group(next(a for a,b in mats.items() if b==k))))
 def resize_avatar(self,settings):
  if self.current!=settings:
   for buf,v,digits in self.buffers:buf.write(motion.proportion(v,settings,digits).tobytes())
   self.current=settings
 def close(self):
  self.ctx.release()
 def reset(self):self.yaw=self.pitch=self.x=self.y=0.;self.zoom=1.
 def frame(self,p,name='苇名城 · 白天',values=None,dual=False):
  return self.light_frame(p,name,values or SCENES[name],dual)


