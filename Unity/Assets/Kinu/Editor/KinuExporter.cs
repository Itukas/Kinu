// Kinu 1.3 | Itukas | Unity 2022.3
using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using Obj=UnityEngine.Object;
namespace Itukas.Kinu {
public static class KinuExporter {
 [MenuItem("Tools/Kinu/导出当前角色 (.kinu)")]
 [MenuItem("GameObject/Kinu/导出当前角色 (.kinu)",false,49)]
 public static void Menu(){
  var a=Selection.activeGameObject;
  var anim=a?a.GetComponentsInParent<Animator>(true).FirstOrDefault(x=>x.isHuman):null;
  if(!anim||EditorUtility.IsPersistent(anim)){EditorUtility.DisplayDialog("Kinu","请选择 Hierarchy 中的人形角色根节点。","确定");return;}
  KinuWindow.Open(anim.gameObject);
 }
 public static string Export(GameObject source,string path,bool[] selected=null){
  string temp=path+"."+Guid.NewGuid().ToString("N")+".tmp";
  GameObject root=null;
  try{
   EditorUtility.DisplayProgressBar("Kinu","准备角色副本",.05f);
   root=Obj.Instantiate(source);root.name=source.name+" (Kinu)";root.SetActive(true);
   root.transform.SetPositionAndRotation(Vector3.zero,Quaternion.identity);
   var list=KinuWindow.Visible(root);
   if(selected!=null){
    if(selected.Length!=list.Length)throw new Exception("角色副本发生变化，请确认角色已启用。");
    for(int i=0;i<selected.Length;i++)if(!selected[i])Obj.DestroyImmediate(list[i]);
   }
   foreach(var t in root.GetComponentsInChildren<Transform>(true).Reverse())if(t&&t!=root.transform&&t.CompareTag("EditorOnly"))Obj.DestroyImmediate(t.gameObject);
   var proc=AppDomain.CurrentDomain.GetAssemblies().Select(x=>x.GetType("nadena.dev.ndmf.AvatarProcessor")).FirstOrDefault(x=>x!=null);
   var ma=Components(root);
   var process=proc?.GetMethod("ProcessAvatar",new Type[]{typeof(GameObject)});
   if(ma>0&&process==null)throw new Exception("请安装支持 ProcessAvatar 的 NDMF，或先手动烘焙 MA。");
   if(process!=null){EditorUtility.DisplayProgressBar("Kinu","NDMF · 合并角色副本",.18f);process.Invoke(null,new object[]{root});}
   Debug.Log("KINU MERGE "+ma+" -> "+Components(root));
   if(Components(root)>0)throw new Exception("仍存在未合并的 MA 骨架，请检查 NDMF 构建日志。");
   string result;
   using(var w=new BinaryWriter(File.Create(temp)))result=new Writer(root,w).Save();
   if(File.Exists(path))File.Replace(temp,path,null);else File.Move(temp,path);
   return result+(process==null?"":" · NDMF");
  }finally{if(root)Obj.DestroyImmediate(root);if(File.Exists(temp))File.Delete(temp);EditorUtility.ClearProgressBar();}
 }
 static int Components(GameObject o)=>o.GetComponentsInChildren<Component>(true).Count(c=>c&&c.GetType().Name=="ModularAvatarMergeArmature");
 class Writer {
  readonly Transform root;readonly BinaryWriter w;
  readonly Dictionary<Transform,int> ids=new Dictionary<Transform,int>();
  readonly Dictionary<Material,string> mats=new Dictionary<Material,string>();
  readonly string[] names={"Hips","Spine","Chest","Neck","Head","LeftShoulder","LeftUpperArm","LeftLowerArm","LeftHand","RightShoulder","RightUpperArm","RightLowerArm","RightHand","LeftUpperLeg","LeftLowerLeg","LeftFoot","RightUpperLeg","RightLowerLeg","RightFoot"};
  int triangles,shapes;
  public Writer(GameObject o,BinaryWriter writer){root=o.transform;w=writer;}
  void Str(string s){var bytes=Encoding.UTF8.GetBytes(s);w.Write(bytes.Length);w.Write(bytes);}
  void Vec(Vector3 p){w.Write(-p.x);w.Write(p.y);w.Write(-p.z);}
  int Id(Transform t){while(t){if(ids.TryGetValue(t,out int i))return i;t=t.parent;}return 0;}
  public string Save(){
   var a=root.GetComponent<Animator>();if(!a||!a.isHuman)throw new Exception("需要 Humanoid Animator。");
   var human=names.ToList();
   foreach(string side in new[]{"Left","Right"})
    foreach(string finger in new[]{"Thumb","Index","Middle","Ring","Little"})
     foreach(string part in new[]{"Proximal","Intermediate","Distal"}){
      var key=side+finger+part;
      if(a.GetBoneTransform((HumanBodyBones)Enum.Parse(typeof(HumanBodyBones),key)))human.Add(key);
     }
   Debug.Log("KINU joints "+human.Count);
   w.Write(Encoding.ASCII.GetBytes("KINU1300"));w.Write(human.Count);
   for(int i=0;i<human.Count;i++){
    var b=a.GetBoneTransform((HumanBodyBones)Enum.Parse(typeof(HumanBodyBones),human[i]));
    if(!b)throw new Exception("缺少人形骨骼 "+human[i]);
    ids.Add(b,i);Str(human[i]);w.Write(-1);Vec(root.InverseTransformPoint(b.position));
   }
   var rs=root.GetComponentsInChildren<Renderer>(false).Where(x=>x.enabled&&!x.forceRenderingOff&&(x is SkinnedMeshRenderer||x is MeshRenderer)).ToArray();
   for(int i=0;i<rs.Length;i++){
    var r=rs[i];EditorUtility.DisplayProgressBar("Kinu",r.name,.25f+.73f*i/rs.Length);
    var sk=r as SkinnedMeshRenderer;var source=sk?sk.sharedMesh:r.GetComponent<MeshFilter>()?.sharedMesh;
    if(!source||source.vertexCount==0)continue;
    var m=sk?new Mesh():source;
    try{
     if(sk){sk.BakeMesh(m,false);for(int s=0;s<source.blendShapeCount;s++)if(Math.Abs(sk.GetBlendShapeWeight(s))>.001f)shapes++;}
     MeshData(r,m,source,sk);
    }finally{if(sk)Obj.DestroyImmediate(m);}
   }
   if(triangles==0)throw new Exception("没有可见三角面。");w.Write(-1);
   return $"{rs.Length} 个渲染器 · {mats.Count} 个材质 · {triangles} 个三角面 · {shapes} 个非零形态键";
  }
  void MeshData(Renderer r,Mesh m,Mesh source,SkinnedMeshRenderer sk){
   var materials=r.sharedMaterials;
   if(materials.Length==0||m.subMeshCount==0)return;
   var matrix=root.worldToLocalMatrix*r.transform.localToWorldMatrix;var nm=matrix.inverse.transpose;
   var p=m.vertices;var n=m.normals;var uv=m.uv;
   if(n.Length!=p.Length){throw new Exception(r.name+" 没有法线");}
   var bones=sk?sk.bones.Select(Id).ToArray():new int[0];int fallback=Id(sk&&sk.rootBone?sk.rootBone:r.transform);
   var bw=sk?source.boneWeights:null;
   Str(r.name);w.Write(m.subMeshCount);
   for(int j=0;j<m.subMeshCount;j++){
    var mat=materials[Math.Min(j,materials.Length-1)];
    if(!mat){Str("Unassigned");Str("");w.Write(0);continue;}
    bool first=!mats.ContainsKey(mat);
    if(first)mats[mat]=mat.name+" #"+(mats.Count+1);
    Str(mats[mat]);Str("");
    if(first){var data=TextureData(mat);w.Write(data.Length);w.Write(data);}else w.Write(0);
   }
   w.Write(p.Length);
   for(int i=0;i<p.Length;i++){
    Vec(matrix.MultiplyPoint3x4(p[i]));Vec(nm.MultiplyVector(n[i]).normalized);
    var v=uv.Length==p.Length?uv[i]:Vector2.zero;w.Write(v.x);w.Write(1-v.y);
    var b=bw!=null&&i<bw.Length?bw[i]:default;
    if(bones.Length==0||b.weight0+b.weight1+b.weight2+b.weight3<.0001f){
     w.Write((float)fallback);w.Write(0f);w.Write(0f);w.Write(0f);w.Write(1f);w.Write(0f);w.Write(0f);w.Write(0f);
    }else{
     float Map(int index)=>index>=0&&index<bones.Length?bones[index]:fallback;
     w.Write(Map(b.boneIndex0));w.Write(Map(b.boneIndex1));w.Write(Map(b.boneIndex2));w.Write(Map(b.boneIndex3));
     w.Write(b.weight0);w.Write(b.weight1);w.Write(b.weight2);w.Write(b.weight3);
    }
   }
   for(int j=0;j<m.subMeshCount;j++){
    if(m.GetTopology(j)!=MeshTopology.Triangles||!materials[Math.Min(j,materials.Length-1)])continue;
    var tri=m.GetTriangles(j);triangles+=tri.Length/3;
    for(int i=0;i<tri.Length;i+=3){w.Write(j);w.Write(tri[i]);w.Write(tri[i+1]);w.Write(tri[i+2]);}
   }
   w.Write(-1);Debug.Log("KINU mesh "+r.name+" "+p.Length);
  }
  byte[] TextureData(Material mat){
   var tex=mat.mainTexture;var color=mat.HasProperty("_Color")?mat.GetColor("_Color"):mat.HasProperty("_BaseColor")?mat.GetColor("_BaseColor"):Color.white;
   int width=tex?Math.Min(tex.width,2048):8,height=tex?Math.Min(tex.height,2048):8;
   var old=RenderTexture.active;var rt=RenderTexture.GetTemporary(width,height,0,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB);
   var im=new Texture2D(width,height,TextureFormat.RGBA32,false);
   try{
    Graphics.Blit(tex?tex:Texture2D.whiteTexture,rt,tex?mat.mainTextureScale:Vector2.one,tex?mat.mainTextureOffset:Vector2.zero);
    RenderTexture.active=rt;im.ReadPixels(new Rect(0,0,width,height),0,0);
    if(color!=Color.white){var pix=im.GetPixels32();for(int i=0;i<pix.Length;i++)pix[i]=(Color)pix[i]*color;im.SetPixels32(pix);}
    im.Apply();return im.EncodeToPNG();
   }finally{RenderTexture.active=old;RenderTexture.ReleaseTemporary(rt);Obj.DestroyImmediate(im);}
  }
 }
}
}


