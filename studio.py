from model import *
from tkinter import simpledialog
import math
bg='#10151b';panel='#171f28';ink='#eef2f5';mute='#a6b3c2';accent='#f4b574';slate='#273342';view='#1d262f'
presets={'自然':[100]*7,'清透':[105,94,114,91,108,100,103],'柔光':[102,88,110,88,106,100,100],'低反差':[95,85,100,82,104,100,100]}
def focus(v):
 v.yaw=-.9;v.pitch=.15;v.zoom=8.
 point=np.zeros((1,16),dtype='f');point[0,:3]=[-.565,.948,.016];point[0,8]=39;point[0,12]=1.
 center=motion.stance()[39]@np.r_[motion.proportion(point,v.current)[0,:3],1.]
 x,y,z=center[:3]-[0,.96,0]
 v.x=1.30*v.zoom*(np.cos(v.yaw)*x+np.sin(v.yaw)*z)
 v.y=-.975*v.zoom*(np.cos(v.pitch)*y-np.sin(v.pitch)*(np.cos(v.yaw)*z-np.sin(v.yaw)*x))

class Studio:
 def __init__(self,r):
  self.r=r;r.title('Kinu  /  只狼角色工坊');r.configure(bg=bg)
  r.tk.call('tk','scaling',1.25)
  r.option_add('*Font',('Microsoft YaHei UI',10))
  self.w=min(1420,r.winfo_screenwidth()-55);self.h=min(860,r.winfo_screenheight()-78)
  r.geometry(f'{self.w}x{self.h}');r.minsize(930,610)
  self.busy=False;self.v=None;self.dirty=False;self.pending=None;self.data=None;self.paths={};self.q=queue.Queue()
  self.work=tempfile.TemporaryDirectory(prefix='Kinu_');os.chdir(self.work.name)
  r.protocol('WM_DELETE_WINDOW',self.quit)
  def section(parent,color):
   f=tk.Frame(parent,bg=color);return f
  top=section(r,bg);top.pack(fill='x',padx=20,pady=13)
  self.label(top,'◈  K I N U',accent,17,True).pack(side='left')
  self.label(top,'    /    只狼角色工坊    1.3.5',mute).pack(side='left')
  self.action=self.btn(top,'导出 MOD  ↗',self.save,True);self.action.pack(side='right')
  self.btn(top,'导入 FBX / KINU',self.open).pack(side='right',padx=9)
  self.status=self.label(r,'准备就绪   ·   支持带骨骼、权重和 UV 的人形 FBX 和 Unity 导出的 .kinu',mute);self.status.pack(side='bottom',anchor='w',padx=21,pady=10)
  body=section(r,bg);body.pack(fill='both',expand=True,padx=16)
  left=section(body,panel);left.pack(side='left',fill='y')
  right=section(body,panel);right.pack(side='right',fill='y')
  center=section(body,view);center.pack(fill='both',expand=True,padx=10)
  self.label(left,'01    角色与材质',ink,12,True).pack(anchor='w',padx=14,pady=14)
  self.file=self.label(left,'未导入角色',accent);self.file.configure(width=24,anchor='w');self.file.pack(padx=14)
  self.info=self.label(left,'等待导入',mute);self.info.pack(anchor='w',padx=14,pady=(3,15))
  self.btn(left,'选择贴图目录',self.search).pack(fill='x',padx=12)
  self.label(left,'双击材质可指定贴图',mute,9).pack(anchor='w',padx=14,pady=9)
  self.lst=tk.Listbox(left,bg=bg,fg=ink,highlightthickness=0,bd=0,activestyle='none',selectbackground='#724c32',selectforeground='white',width=25,height=5,exportselection=False,font=('Microsoft YaHei UI',11))
  self.lst.pack(fill='both',expand=True,padx=12);self.lst.bind('<Double-1>',self.replace)
  self.tex=self.label(left,'未选择材质',mute,9);self.tex.config(wraplength=195,justify='left');self.tex.pack(anchor='w',padx=14,pady=8)
  self.lst.bind('<<ListboxSelect>>',self.describe)
  self.btn(left,'更换选中贴图',self.replace).pack(fill='x',padx=12,pady=(0,14))
  tabs=section(right,panel);tabs.pack(fill='x',padx=10,pady=9)
  self.tabs=[];self.sides=[section(right,panel) for _ in range(3)]
  for i,label in enumerate(['调色','光影','比例']):
   b=self.btn(tabs,label,lambda i=i:self.tab(i),small=True);b.pack(side='left',expand=True,fill='x',padx=1)
   self.tabs.append(b)
  right,env,shape=self.sides
  self.shape=[]
  self.label(shape,'比例会写入 MOD · 建议小幅调整',accent,9).pack(pady=5)
  for i,(label,lo,hi) in enumerate([('整体高度 %',90,110),('头部大小 %',75,125),('肩宽 %',80,120),('躯干宽度 %',75,125),('手臂长度 %',90,110),('腿长 %',90,110),('右手前移 mm',-40,40),('脚底高度 mm',-40,40),('手指长度 %',40,130)]):
   var=tk.IntVar(value=motion.DEFAULT[i]);self.shape.append(var)
   row=section(shape,panel);row.pack(fill='x',padx=13,pady=(3,0))
   self.label(row,label).pack(side='left')
   tk.Label(row,textvariable=var,bg=panel,fg=accent,font=('Consolas',11)).pack(side='right')
   tk.Scale(shape,from_=lo,to=hi,orient='horizontal',showvalue=False,variable=var,highlightthickness=0,bd=0,sliderlength=14,width=11,bg=accent,activebackground='#ffd09c',troughcolor=slate).pack(fill='x',padx=14,pady=1)
   var.trace_add('write',self.schedule)
  self.btn(shape,'重置比例',self.reset_shape).pack(fill='x',padx=12,pady=5)
  self.label(shape,'双手轻弯 · 不锁定刀柄',mute,9).pack()
  self.scene=tk.StringVar(value='苇名城 · 白天');self.dual=tk.BooleanVar(value=False)
  self.env=[];self.fire_timer=None
  self.label(env,'仅影响预览，不写入 MOD',accent).pack(anchor='w',padx=12,pady=(0,6))
  for i,(name,lo,hi) in enumerate([('曝光 × 0.01 EV',-200,200),('环境光',0,150),('光源方位 °',-180,180),('光源高度 °',0,89),('阴影深度',0,100),('冷暖',-100,100),('高光',0,100),('辉光',0,150),('环境遮蔽',0,100)]):
   v=tk.IntVar(value=SCENES[self.scene.get()][i]);self.env.append(v)
   line=section(env,panel);line.pack(fill='x',padx=13,pady=(2,0))
   self.label(line,name).pack(side='left')
   tk.Label(line,textvariable=v,bg=panel,fg=accent,font=('Consolas',11)).pack(side='right')
   tk.Scale(env,from_=lo,to=hi,orient='horizontal',showvalue=False,variable=v,highlightthickness=0,bd=0,sliderlength=14,width=11,bg=accent,activebackground='#ffd09c',troughcolor=slate).pack(fill='x',padx=14,pady=1)
   v.trace_add('write',self.schedule)
  self.btn(env,'恢复当前环境预设',self.environment).pack(fill='x',padx=12,pady=8)
  self.tab(1)
  row=section(right,panel);row.pack(padx=10)
  for name,a in presets.items(): self.btn(row,name,lambda a=a:self.setp(a),small=True).pack(side='left',padx=2)
  self.params=[]
  for i,title in enumerate(['整体亮度','对比度','饱和度','头发与尾巴','脸部与眼睛','皮肤','服装与其他']):
   if i==3:self.label(right,'分区亮度',accent,10,True).pack(anchor='w',padx=14,pady=(3,1))
   line=section(right,panel);line.pack(fill='x',padx=13,pady=(1,0))
   self.label(line,title).pack(side='left')
   var=tk.IntVar(value=100);self.params.append(var)
   tk.Label(line,textvariable=var,bg=panel,fg=accent,font=('Consolas',11)).pack(side='right')
   tk.Scale(right,from_=0 if i==2 else 40,to=160,orient='horizontal',showvalue=False,variable=var,highlightthickness=0,bd=0,sliderlength=15,width=12,bg=accent,activebackground='#ffd09c',troughcolor=slate).pack(fill='x',padx=14,pady=1)
   var.trace_add('write',self.schedule)
  self.btn(right,'重置调色',lambda:self.setp(presets['自然'])).pack(fill='x',padx=12,pady=4)
  
  nav=section(center,view);nav.pack(fill='x',padx=10,pady=10)
  selector=ttk.Combobox(nav,state='readonly',values=list(SCENES),textvariable=self.scene,width=15)
  selector.pack(side='left');selector.bind('<<ComboboxSelected>>',self.environment)
  tk.Checkbutton(nav,text='双视图',variable=self.dual,command=self.schedule,bg=view,fg=ink,activebackground=view,activeforeground=accent,selectcolor=bg,bd=0,highlightthickness=0).pack(side='left',padx=4)
  self.caption=self.label(center,'3D 模拟预览  /  苇名城 · 白天',accent,9);self.caption.pack(fill='x')
  for s,a in [('背面',math.pi),('侧面',math.pi/2),('正面',0)]:self.btn(nav,s,lambda a=a:self.home(a),small=True).pack(side='right',padx=2)
  self.label(center,'左键旋转   ·   右键平移   ·   滚轮缩放   ·   双击复位',mute,9).pack(side='bottom',pady=10)
  tools=section(center,view);tools.pack(side='bottom',fill='x',padx=10)
  self.btn(tools,'手部特写',self.hand_view,small=True).pack(side='right')
  self.btn(tools,'全身',lambda:self.home(0),small=True).pack(side='right',padx=5)
  self.label(tools,'静态握持预览',mute,9).pack(side='left')
  self.pic=tk.Label(center,bg=view,fg=ink,bd=0,font=('Microsoft YaHei UI',13),text='选择 FBX 或 .kinu 开始制作\n\n模型导入后可旋转预览、匹配贴图')
  self.pic.pack(fill='both',expand=True);self.pic.bind('<Configure>',self.schedule)
  self.pic.bind('<Double-Button-1>',lambda e:self.home(0))
  for j in (1,3):
   self.pic.bind(f'<Button-{j}>',self.press);self.pic.bind(f'<B{j}-Motion>',lambda e,j=j:self.drag(e,j))
  self.pic.bind('<MouseWheel>',self.wheel)
  r.bind('<Control-o>',lambda e:self.open());r.bind('<Control-s>',lambda e:self.save())
  self.action.config(state='disabled')
 def reset_shape(self):
  for v,num in zip(self.shape,motion.DEFAULT):v.set(num)
 def shape_values(self):return tuple(v.get() for v in self.shape)
 def hand_view(self):
  if not self.v:return
  self.v.resize_avatar(self.shape_values());focus(self.v);self.schedule()
 def tab(self,i):
  for j,side in enumerate(self.sides):
   side.pack_forget();self.tabs[j].config(bg=accent if i==j else slate,fg=bg if i==j else ink)
  self.sides[i].pack(fill='both',expand=True)
 def environment(self,*a):
  for v,n in zip(self.env,SCENES[self.scene.get()]):v.set(n)
  self.schedule()
 def animate(self):
  self.fire_timer=None
  if self.v and self.scene.get()=='火光':self.schedule()
 def label(self,p,s,c=ink,n=10,b=False):return tk.Label(p,text=s,bg=p['bg'],fg=c,font=('Microsoft YaHei UI',n,'bold' if b else 'normal'))
 def btn(self,p,s,fn,primary=False,small=False):
  return tk.Button(p,text=s,command=fn,relief='flat',cursor='hand2',bd=0,padx=8 if small else 15,pady=5 if small else 8,bg=accent if primary else slate,fg=bg if primary else ink,activebackground='#f0cfa7',activeforeground=bg)
 def say(self,t):self.status.config(text=t)
 def setp(self,p):
  for v,a in zip(self.params,p):v.set(a)
 def vals(self):return [v.get() for v in self.params]
 def press(self,e):self.x,self.y=e.x,e.y
 def drag(self,e,j):
  if not self.v:return
  dx,dy=e.x-self.x,e.y-self.y;self.press(e)
  if j==1:self.v.yaw+=dx*.011;self.v.pitch=max(-1.53,min(1.53,self.v.pitch+dy*.011))
  else:self.v.x+=dx*2/self.width;self.v.y-=dy*2/self.height
  self.schedule()
 def wheel(self,e):
  if not self.v:return
  z=self.v.zoom;self.v.zoom=max(.45,min(14,z*1.14**(e.delta/120)));a=self.v.zoom/z
  offset=2*e.x-self.pic.winfo_width()
  if self.dual.get():offset+=self.width if offset<0 else -self.width
  self.v.x=self.v.x*a+offset/self.width*(1-a)
  self.v.y=self.v.y*a+(self.pic.winfo_height()-2*e.y)/self.height*(1-a)
  self.schedule()
 def home(self,a):
  if self.v:self.v.reset();self.v.yaw=a;self.schedule()
 def schedule(self,*a):
  if self.v and not self.pending:self.pending=self.r.after(15,self.draw)
 def draw(self):
  self.pending=None
  if not self.v:return
  w,h=self.pic.winfo_width(),self.pic.winfo_height()
  if min(w,h)<5:return
  count=2 if self.dual.get() else 1
  name=self.scene.get()
  self.height=min(h,int(w*4/(3*count)));self.width=int(self.height*.75)
  self.caption.config(text=('左  工作室    /    右  ' if count==2 else '3D 模拟预览  /  ')+name)
  self.v.resize_avatar(self.shape_values())
  im=self.v.frame(self.vals(),name,[v.get() for v in self.env],count==2).resize((self.width*count,self.height),Image.Resampling.BILINEAR)
  if name=='火光' and self.fire_timer is None:self.fire_timer=self.r.after(66,self.animate)
  self.pic.img=ImageTk.PhotoImage(im);self.pic.configure(image=self.pic.img,text='')
 def worker(self,title,fn,done):
  self.busy=True;self.say(title);self.action.config(state='disabled')
  def task():
   try:self.q.put((True,fn()))
   except Exception as e:self.q.put((False,str(e)))
  def poll():
   if self.q.empty():self.r.after(80,poll);return
   ok,a=self.q.get();self.busy=False
   try:
    if not ok:
     if not self.data:self.pic.config(text='导入失败，请检查模型并重试');self.info.config(text='导入失败')
     raise ValueError(a)
    done(a)
   except Exception as e:self.say('操作未完成');messagebox.showerror('操作未完成',str(e))
   self.action.config(state='normal' if self.data else 'disabled')
  threading.Thread(target=task,daemon=True).start();poll()
 def open(self,path=None):
  if self.busy:return
  path=path or filedialog.askopenfilename(filetypes=[('角色模型','*.fbx *.kinu'),('Unity 角色','*.kinu'),('FBX 模型','*.fbx')])
  if not path:return
  self.reset_shape()
  self.src=Path(path).resolve()
  if self.v:self.v.close();self.v=None
  self.pic.config(image='',text='正在读取骨架和网格…');self.data=None;self.lst.delete(0,'end')
  self.file.config(text=self.src.name[:24]);self.info.config(text='解析中…')
  def load():
   if self.src.suffix.lower()=='.kinu':
    m,f,r,n=read_fbx(self.src)
    return m,f,r,n,{m[name]:path for name,path in f.items()}
   shutil.copyfile(self.src,'source.fbx');run([BIN/'readfbx.exe'])
   m,f,r,n=read_fbx();return m,f,r,n,match(m,f,r,discover(self.src))
  def ready(a):
   self.data=a[:4];self.paths=a[4];self.setp(presets['自然']);self.refresh()
  self.worker('导入中   ·   正在适配骨骼和匹配贴图',load,ready)
 def refresh(self):
  m,f,r,n=self.data;self.info.config(text=f'{n:,} 面  ·  19 个关节')
  self.lst.delete(0,'end')
  for name,k in m.items():self.lst.insert('end',('  ✓   ' if k in self.paths else '  !    ')+name)
  missing=len(m)-len(self.paths)
  self.say(f'{len(m)-missing} / {len(m)} 个材质已匹配   ·   '+('请为缺失材质选择贴图' if missing else '可调整颜色或导出角色包'))
  if self.v:self.v.close();self.v=None
  self.v=Viewer(600,800,m,self.paths);self.info.config(text=f'{n:,} 面 · 手指'+('骨骼' if self.v.real_fingers else '信息不全'));self.draw()
 def describe(self,*a):
  if self.data and self.lst.curselection():
   k=list(self.data[0].values())[self.lst.curselection()[0]]
   self.tex.config(text=self.paths[k].name if k in self.paths else '缺少贴图')
 def search(self):
  if self.busy or not self.data:return
  d=filedialog.askdirectory()
  if d:
   self.paths.update(match(*self.data[:3],discover(self.src,Path(d))));self.refresh()
 def replace(self,*a):
  if self.busy or not self.data or not self.lst.curselection():return
  k=list(self.data[0].values())[self.lst.curselection()[0]]
  path=filedialog.askopenfilename(filetypes=[('贴图','*.png *.jpg *.jpeg *.bmp *.tga *.dds *.webp *.psd')])
  if path:
   try:get_image(path);self.paths[k]=Path(path);self.refresh()
   except Exception as e:messagebox.showerror('贴图错误',str(e))
 def save(self):
  if self.busy or not self.data:return
  if len(self.paths)<len(self.data[0]) and not messagebox.askyesno('缺少贴图','未匹配的部分将使用灰色，继续导出？'):return
  dest=filedialog.askdirectory(title='选择输出位置，将自动创建新文件夹')
  if not dest:return
  target=Path(dest)/(self.src.stem+'_'+time.strftime('%Y%m%d_%H%M%S'));p=self.vals()
  settings=self.shape_values()
  def finish(info):
   self.say('已导出 22 个部件包   ·   '+target.name)
   if messagebox.askyesno('导出成功','已生成 '+str(target)+'\n\n打开文件夹？'):os.startfile(target)
  self.worker('正在生成并校验 MOD，请稍候…',lambda:export(self.data[0],self.paths,p,target,settings),finish)
 def quit(self):
  if self.busy:return
  if self.v:self.v.close()
  os.chdir(tempfile.gettempdir());self.work.cleanup();self.r.destroy()
def check(src,target):
 target.mkdir()
 root=tk.Tk();root.withdraw()
 try:
  app=Studio(root)
  def fail(*a,**kw):raise ValueError(str(a))
  messagebox.showerror=fail
  def exception(t,e,b): (target/'error.txt').write_text(''.join(traceback.format_exception(t,e,b)),encoding='utf8');root.destroy()
  root.report_callback_exception=exception
  def poll():
   if app.busy:root.after(100,poll);return
   if not app.v:raise RuntimeError('no preview')
   app.home(1.2);app.setp(presets['清透'])
   app.v.frame(app.vals()).save(target/'side.png')
   if not hasattr(app,'again'):
    app.again=True;app.open(src);root.after(100,poll);return
   app.setp(presets['柔光'])
   colors=app.vals()
   for ix,env in enumerate(SCENES):
    app.scene.set(env);app.environment();app.dual.set(True);app.draw()
    assert app.vals()==colors
    img=app.v.frame(colors,env,[x.get() for x in app.env],True)
    assert img.width==1200
    img.save(target/('scene%d.png'%ix))
   app.scene.set('苇名城 · 白天');app.environment()
   app.v.frame(app.vals()).save(target/'front.png')
   focus(app.v);app.v.frame(colors,'工作室').save(target/'grip.png')
   app.v.resize_avatar((102,110,95,90,103,102,3,0,65))
   app.v.frame(colors,'工作室').save(target/'resized.png')
   app.v.resize_avatar(motion.DEFAULT)
   out=export(app.data[0],app.paths,app.vals(),target/'mod',motion.DEFAULT[:-1]+(65,))
   (target/'result.txt').write_text(str(len(app.paths))+' matched\n'+out,encoding='utf8')
   app.quit()
  app.open(src);root.after(100,poll);root.mainloop()
 except Exception:
  (target/'error.txt').write_text(traceback.format_exc(),encoding='utf8')

if __name__=='__main__':
 if len(sys.argv)==4 and sys.argv[1]=='--check':
  check(Path(sys.argv[2]).resolve(),Path(sys.argv[3]).resolve());sys.exit()
 arg=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else None
 root=tk.Tk()
 if (BIN/'kinu.ico').exists():root.iconbitmap(str(BIN/'kinu.ico'))
 app=Studio(root)
 if arg:root.after(150,lambda:app.open(arg))
 root.mainloop()

