"""Kinu pose lab. Coordinates are in the target rest frame, in metres."""
from math import sin,cos,pi,radians
import numpy as np
import struct
DEFAULT=(100,100,100,100,100,100,0,0,100)
J=np.array([[0.0, 0.0, 0.0], [0.0, 0.97, 0.0], [0.0, 0.97, 0.0], [0.0, 0.97, 0.0], [0.0, 1.06298, -1e-05], [0.0, 1.15122, -1e-05], [0.0, 1.23947, 0.0001], [0.02178, 1.39122, 0.03387], [0.17348, 1.39583, 0.03357], [0.17157, 1.39122, 0.03387], [0.1751, 1.38768, 0.03395], [0.26465, 1.29811, 0.03601], [0.37106, 1.19156, 0.04345], [0.37097, 1.19176, 0.03845], [0.53433, 1.02896, 0.01595], [0.54541, 1.0144, -0.00392], [0.56637, 0.97485, -0.03267], [0.58059, 0.94803, -0.05216], [0.60838, 0.96109, -0.01918], [0.63967, 0.92982, -0.01947], [0.66107, 0.90845, -0.01967], [0.60887, 0.96104, 0.00507], [0.64191, 0.92803, 0.00476], [0.6639, 0.90606, 0.00455], [0.6051, 0.96157, 0.02858], [0.63686, 0.92984, 0.02829], [0.65912, 0.9076, 0.02808], [0.60132, 0.96125, 0.05104], [0.62912, 0.93348, 0.05078], [0.64258, 0.92003, 0.05065], [0.44223, 1.12075, 0.02864], [0.3745, 1.18824, 0.03797], [-0.02177, 1.39122, 0.03387], [-0.17348, 1.39583, 0.03357], [-0.17157, 1.39122, 0.03387], [-0.1751, 1.38768, 0.03395], [-0.26488, 1.29788, 0.03602], [-0.37106, 1.19156, 0.04345], [-0.37097, 1.19176, 0.03846], [-0.53433, 1.02896, 0.01595], [-0.54541, 1.0144, -0.00392], [-0.56637, 0.97485, -0.03267], [-0.58059, 0.94803, -0.05216], [-0.60838, 0.96109, -0.01918], [-0.63967, 0.92982, -0.01947], [-0.66107, 0.90845, -0.01967], [-0.60887, 0.96104, 0.00507], [-0.64191, 0.92804, 0.00476], [-0.6639, 0.90606, 0.00456], [-0.6051, 0.96157, 0.02859], [-0.63686, 0.92984, 0.02829], [-0.65912, 0.9076, 0.02808], [-0.60132, 0.96126, 0.05105], [-0.62912, 0.93348, 0.05078], [-0.64258, 0.92003, 0.05065], [-0.44228, 1.1207, 0.02863], [-0.3745, 1.18824, 0.03797], [0.0, 1.46446, 0.03086], [2e-05, 1.53245, 0.0299], [1e-05, 1.5613, 0.0339], [1e-05, 1.61364, 0.01055], [1e-05, 1.57202, -0.03111], [0.0, 1.57864, -0.04819], [0.0, 1.57832, -0.06725], [0.02266, 1.57954, -0.07699], [-0.01517, 1.57688, -0.08224], [0.015, 1.57736, -0.08203], [0.0, 1.57696, -0.08694], [-0.02237, 1.57947, -0.07589], [-0.00039, 1.55114, -0.08393], [0.03381, 1.58736, -0.06702], [0.01477, 1.61056, -0.08318], [-2e-05, 1.58935, -0.09078], [0.01541, 1.58674, -0.08539], [0.02622, 1.63948, -0.06136], [-0.04335, 1.65346, -0.06798], [-0.03131, 1.65734, -0.07853], [-0.02804, 1.64526, -0.07436], [-0.02798, 1.63485, -0.07428], [-0.04349, 1.62202, -0.06566], [-0.03396, 1.58954, -0.06838], [-0.01341, 1.61056, -0.08317], [-0.01447, 1.58664, -0.08564], [-0.02616, 1.63947, -0.06138], [-0.01486, 1.65083, -0.08367], [0.0121, 1.65137, -0.084], [0.04405, 1.62074, -0.0677], [0.02769, 1.63518, -0.07335], [0.02769, 1.64514, -0.07563], [0.02984, 1.65751, -0.08006], [0.04184, 1.6551, -0.06977], [0.02, 1.37466, -0.07761], [-0.02, 1.37466, -0.07761], [0.0, 1.46446, 0.03086], [-0.07807, 1.36594, 0.15136], [0.0, 1.39047, 0.00013], [0.0, 1.39047, 0.00013], [0.0, 0.97, 0.0], [0.10335, 0.97, 0.0], [0.10335, 0.965, -0.0001], [0.10335, 0.74104, -0.00456], [0.10335, 0.52635, -0.01382], [0.10335, 0.52672, -0.00884], [0.10335, 0.3348, 0.02408], [0.10335, 0.5218, -0.00799], [0.10335, 0.10952, 0.06272], [0.10335, -0.00085, -0.07199], [0.10335, -0.00085, 0.06272], [-0.10335, 0.97, -0.0], [-0.10335, 0.965, -0.0001], [-0.10335, 0.74106, -0.00456], [-0.10335, 0.52635, -0.01382], [-0.10335, 0.52672, -0.00884], [-0.10335, 0.33479, 0.02408], [-0.10335, 0.5218, -0.00799], [-0.10335, 0.10952, 0.06272]],dtype=np.float32)
def smooth(t):
 t=np.clip(t,0,1);return t*t*(3-2*t)

def match_fingers(names,matched):
 for side,hand in [('left',14),('right',39)]:
  for finger,aliases in enumerate([('thumb',),('index','pointer'),('middle',),('ring',),('little','pinky','pinkie')]):
   for seg,part in enumerate(['proximal','intermediate','distal']):
    options=[x for a in aliases for b in (part,str(seg+1),'0'+str(seg+1)) for s in (side,side[0]) for x in (s+a+b,a+b+s,s+'hand'+a+b,a+s+b)]
    if seg==0:
     options.extend(a+b+side[0] for a in aliases for b in ('proxima','interproxima'))
    for k in options:
     if k in names:
      matched[hand+finger*3+seg+1]=names[k];break

def arm_mask(ids,base):
 return ((ids>=base)&(ids<=base+15)) if base in (14,39) else ids==base

def proportion(v,settings,digits=None):
 if digits is not None and settings[-1]!=100:
  v=v.copy()
  v[:,:3]+=digits*((settings[-1]-100)*.01)
  if tuple(settings[:-1])==DEFAULT[:-1]:return v
 if tuple(settings)==DEFAULT:return v
 height,head,shoulder,width,arm,leg,grip,sole,_=settings
 out=v.copy();p=out[:,:3];x,y,z=v[:,:3].T
 ids=v[:,8:12];ws=v[:,12:]
 def weight(cond):return (cond*ws).sum(1)
 hw=weight(ids==58)
 aw=weight(((ids>=7)&(ids<=29))|((ids>=32)&(ids<=54)))
 top=smooth((y-.99)/.4)
 torso=1-aw-hw
 p[:,0]+=x*torso*(width*.01-1)*(1-top*.65)+np.clip(x/.171,-1,1)*.171*top*(shoulder*.01-1)*(1-hw)
 p[:,2]+=z*torso*(width*.01-1)
 p+=(v[:,:3]-J[58])*((head*.01-1)*hw[:,None])
 for off in (0,25):
  mask=weight((ids>=9+off)&(ids<=29+off))
  hand=weight(arm_mask(ids,14+off))
  delta=(v[:,:3]-J[9+off])*mask[:,None]-(v[:,:3]-J[14+off])*hand[:,None]
  p+=delta*(arm*.01-1)
 p[:,1]+=np.minimum(y,.97)*(leg*.01-1)
 p[:,1]+=(height*.01-1)*y+sole*.001
 p+=np.array([-.707,-.707,0])*grip*.001*weight(arm_mask(ids,39))[:,None]
 return out

def write_geo(settings):
 with open('bind.geo','rb') as f,open('geo','wb') as out:
  while hdr:=f.read(24):
   _,n,m=struct.unpack('<16sii',hdr)
   v=np.frombuffer(f.read(64*n),'f').reshape(n,16)
   digits=np.frombuffer(f.read(12*n),"f").reshape(n,3)
   out.write(hdr);out.write(proportion(v,settings,digits).tobytes());out.write(f.read(m*4))

def translate(x,y,z):
 a=np.eye(4);a[:3,3]=[x,y,z];return a

def rot(x=0,y=0,z=0):
 a=np.eye(4)
 for deg,i,j in ((z,0,1),(y,2,0),(x,1,2)):
  if deg:
   d=radians(deg);r=np.eye(4);r[i,i]=r[j,j]=cos(d);r[i,j]=-sin(d);r[j,i]=sin(d);a=a@r
 return a

def pivot(i,x=0,y=0,z=0):
 a=rot(x,y,z);a[:3,3]=J[i]-a[:3,:3]@J[i];return a

def stance():
 B=np.repeat(np.eye(4)[None],116,axis=0)
 for j,sign in [(0,1),(25,-1)]:
  B[9+j]=pivot(9+j,10,0,-sign*30)
  B[13+j]=B[9+j]@pivot(13+j,16)
  B[14+j:30+j]=B[13+j]
 return B

def grip(v,P,length_factor=1.):
 # Bend in source space before retargeting. Never substitute game pivots.
 ids=v[:,8:12];ws=v[:,12:]
 for h,sign in [(14,-1),(39,1)]:
  fingers=(ids>h)&(ids<=h+15)
  sel=(fingers&(ws>0)).any(1)
  if not sel.any():continue
  local=np.repeat(np.eye(4)[None],116,axis=0)
  normals=local.copy()
  if h+4 in P and h+13 in P:
   axis=P[h+13]-P[h+4]
   length=np.linalg.norm(axis)
   fore=np.linalg.norm(P[h]-P[h-1])
   if .03*fore<length<.75*fore:
    x,y,z=axis*sign/length
    K=np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
    for f in range(5):
     chain=[h+1+3*f+j for j in range(3)]
     if any(i not in P or np.linalg.norm(P[i]-P[h])>fore for i in chain):continue
     # Limit unusually long fingers along their own axes, preserving thickness.
     root=P[chain[0]]
     direction=P[chain[-1]]-root
     span=np.linalg.norm(direction)
     compress=np.eye(4)
     if span>1e-7:
      amount=1-length_factor
      compress[:3,:3]-=amount*np.outer(direction,direction)/(span*span)
      compress[:3,3]=root-compress[:3,:3]@root
     normal_matrix=np.linalg.inv(compress[:3,:3]).T
     parent=np.eye(4)
     for i,deg in zip(chain,(5,8,6) if f==0 else (30,43,23)):
      a=np.eye(4);t=radians(deg)
      a[:3,:3]+=sin(t)*K+(1-cos(t))*(K@K)
      center=compress[:3,:3]@P[i]+compress[:3,3]
      a[:3,3]=center-a[:3,:3]@center
      parent=parent@a
      local[i]=parent@compress
      normals[i,:3,:3]=parent[:3,:3]@normal_matrix
  skin=(local[ids[sel].astype(int)]*ws[sel,:,None,None]).sum(1)
  v[sel,:3]=np.einsum('nij,nj->ni',skin[:,:3,:3],v[sel,:3])+skin[:,:3,3]
  skin=(normals[ids[sel].astype(int)]*ws[sel,:,None,None]).sum(1)
  v[sel,3:6]=np.einsum('nij,nj->ni',skin[:,:3,:3],v[sel,3:6])
  ids[fingers]=h
