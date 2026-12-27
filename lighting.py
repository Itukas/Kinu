"""Local preview lighting. No changes to the exported assets."""
import math
import motion
import time
from PIL import Image

# EV, ambient, azimuth, elevation, shadow, warmth, gloss, bloom, occlusion
SCENES={
 '工作室':(0,65,25,35,0,0,0,0,0),
 '苇名城 · 白天':(0,42,34,47,68,6,18,14,35),
 '苇名城 · 黄昏':(-12,28,-66,18,78,60,22,24,48),
 '破旧寺院 · 室内':(-45,20,58,51,85,23,12,8,63),
 '雪地':(22,67,-30,50,44,-23,19,24,23),
 '月夜':(-85,19,115,29,70,-54,27,12,52),
 '火光':(-32,21,-49,7,78,84,26,35,54),
}
# Key light, sky, background
COLORS=[
 ((1,1,1),(1,1,1),(.115,.148,.184)),
 ((1.08,1,.92),(.72,.86,1.04),(.21,.31,.37)),
 ((1.55,1,.62),(.71,.68,.88),(.39,.24,.21)),
 ((1.19,1,.81),(.58,.70,.82),(.13,.14,.13)),
 ((1,1.02,1.05),(.86,.96,1.15),(.54,.65,.73)),
 ((.72,.87,1.4),(.55,.78,1.25),(.075,.115,.19)),
 ((1.9,.85,.31),(.68,.55,.55),(.22,.11,.08))]
VERT="""#version 330
in vec3 p,n;in vec4 bones,weights;uniform mat4 joints[116];in vec2 uv;out vec2 u;out vec3 N,S;
uniform vec2 angles,pan;uniform float zoom;uniform mat3 lightView;uniform bool shadow;
vec3 rot(vec3 v){
 vec2 a=cos(angles),b=sin(angles);
 float x=a.x*v.x+b.x*v.z,z=a.x*v.z-b.x*v.x;
 return vec3(x,a.y*v.y-b.y*z,b.y*v.y+a.y*z);
}
void main(){
 ivec4 ids=ivec4(bones);
 mat4 skin=joints[ids.x]*weights.x+joints[ids.y]*weights.y+joints[ids.z]*weights.z+joints[ids.w]*weights.w;
 vec3 q=rot((skin*vec4(p,1)).xyz-vec3(0,.96,0));S=lightView*q*.79;N=rot(mat3(skin)*n);u=uv;
 gl_Position=shadow?vec4(S,1):vec4(vec2(-q.x*1.30,q.y*.975)*zoom+pan,q.z*.45,1);
}"""
FRAG="""#version 330
uniform sampler2D t;uniform sampler2DShadow sm;
uniform vec4 edit;uniform bool shadow;uniform vec3 L,key,sky;uniform vec4 settings;
in vec2 u;in vec3 N,S;layout(location=0)out vec4 hdr;layout(location=1)out vec4 ref;
void main(){
 vec4 a=texture(t,u);if(a.a<.45)discard;if(shadow)return;
 vec3 rgb=clamp(mix(vec3(dot(a.rgb,vec3(.299,.587,.114))),a.rgb,edit.z),0.,1.);
 rgb=clamp(((rgb-.502)*edit.y+.502)*edit.x*edit.w,0.,1.);
 vec3 n=normalize(N);
 ref=vec4(rgb*(.65+.35*max(dot(n,normalize(vec3(.4,.7,-1))),0.)),1.);
 vec3 s=S*.5+.5;float nl=dot(n,L);
 float vis=0.;
 for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++)
  vis+=texture(sm,vec3(s.xy+vec2(i,j)/1024.,s.z-.0012-.0015*(1.-max(nl,0.))))/9.;
 vis=mix(1.,vis,settings.z);
 float spec=pow(max(0.,dot(n,normalize(L+vec3(0,0,-1)))),32.);
 float rim=pow(1.-clamp(abs(n.z),0.,1.),3.);
 vec3 light=sky*settings.y*(.92+.21*n.y)+key*vis*max(0.,nl);
 vec3 c=pow(rgb,vec3(2.2))*light+settings.w*(key*spec*vis+.18*rim*sky);
 hdr=vec4(c*settings.x,1.);
}"""
FULL="""#version 330
out vec2 uv;
void main(){uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(uv*2.-1.,0,1);}"""
POST="""#version 330
uniform sampler2D scene,dep;uniform vec3 bg;uniform vec2 fx;in vec2 uv;out vec4 color;
void main(){
 vec4 a=texture(scene,uv);vec2 stepUV=1./vec2(textureSize(scene,0));
 vec3 glow=vec3(0);float occ=0.;float z=texture(dep,uv).r;
 for(int i=0;i<16;i++){
  float angle=float(i)*2.4;vec2 d=vec2(cos(angle),sin(angle))*stepUV;
  float r=2.+float(i);
  float delta=z-texture(dep,uv+d*r*.65).r;
  occ+=smoothstep(.0008,.004,delta)*(1.-smoothstep(.01,.065,delta));
  vec3 b=textureLod(scene,uv+d*r,2.).rgb;
  glow+=max(b-vec3(.75),vec3(0));
 }
 vec3 c=a.rgb*(1.-fx.y*occ/16.);
 c=c/(1.+.24*c);
 c=mix(pow(bg*(.52+.69*uv.y),vec3(2.2)),c,a.a);
 color=vec4(pow(max(c+fx.x*glow/16.,vec3(0)),vec3(1./2.2)),1.);
}"""

class Lighting:
 def __init__(self,c,w,h):
  import moderngl as gl
  self.gl=gl;self.c=c;self.pr=c.program(vertex_shader=VERT,fragment_shader=FRAG)
  self.pr['sm'].value=1
  self.sm=c.depth_texture((1024,1024));self.sm.repeat_x=self.sm.repeat_y=False
  self.shadow=c.framebuffer(depth_attachment=self.sm)
  self.hdr=c.texture((w,h),4,dtype='f2');self.hdr.repeat_x=self.hdr.repeat_y=False
  self.depth=c.depth_texture((w,h));self.depth.compare_func='';self.depth.repeat_x=self.depth.repeat_y=False
  self.scene=c.framebuffer([self.hdr,c.texture((w,h),4)],self.depth)
  self.fb=c.simple_framebuffer((w,h))
  self.post=c.program(vertex_shader=FULL,fragment_shader=POST)
  self.post['dep'].value=1;self.quad=c.vertex_array(self.post,[])
 def light_frame(self,p,name,values,dual):
  gl=self.gl;c=self.c;pr=self.pr
  ev,amb,az,el,shade,warm,gloss,glow,ao=values
  idx=list(SCENES).index(name)
  k,sky,bg=COLORS[idx]
  az,el=map(math.radians,(az,el))
  x,y,z=math.sin(az)*math.cos(el),math.sin(el),-math.cos(az)*math.cos(el)
  R=(math.cos(az),0,math.sin(az));U=(-math.sin(az)*y,math.cos(el),math.cos(az)*y)
  pr['lightView'].value=tuple(q for col in zip(R,U,(-x,-y,-z)) for q in col)
  pr['joints'].write(motion.stance().transpose(0,2,1).astype('f').tobytes())
  pr['L'].value=x,y,z
  t=time.monotonic();f=1+.095*math.sin(t*8)+.052*math.sin(t*17) if idx==6 else 1
  tint=(1+warm*.004,1,1-warm*.005)
  pr['key'].value=tuple(a*b*f for a,b in zip(k,tint))
  pr['sky'].value=tuple(a*(.6+.4*b) for a,b in zip(sky,tint))
  pr['settings'].value=2**(ev/100),amb/100,shade/100,gloss/100
  pr['angles'].value=self.yaw,self.pitch;pr['pan'].value=self.x,self.y;pr['zoom'].value=self.zoom
  c.enable(gl.DEPTH_TEST)
  self.depth.use(1)
  for shadow,fb in [(True,self.shadow),(False,self.scene)]:
   fb.use();fb.clear(.115,.148,.184,0);pr['shadow'].value=shadow
   if not shadow:self.sm.use(1)
   for va,tex,g in self.meshes:
    pr['edit'].value=tuple(p[j]/100 for j in (0,1,2,g));tex.use(0);va.render()
  def image(fb,i=0):
   return Image.frombytes('RGB',fb.size,fb.read(attachment=i)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
  if not idx and tuple(values)==SCENES[name]:
   single=image(self.scene,1)
   if not dual:return single
   pair=Image.new('RGB',(single.width*2,single.height));pair.paste(single);pair.paste(single,(single.width,0));return pair
  self.fb.use();c.disable(gl.DEPTH_TEST)
  self.hdr.build_mipmaps(max_level=3);self.hdr.use(0);self.depth.use(1)
  self.post['fx'].value=glow/100,ao/100;self.post['bg'].value=bg;self.quad.render(vertices=3)
  right=image(self.fb)
  if not dual:return right
  w,h=right.size;pair=Image.new('RGB',(w*2,h),'#26303b')
  pair.paste(image(self.scene,1));pair.paste(right,(w,0));return pair
