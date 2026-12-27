using System;
using System.IO;
using System.Numerics;
using System.Linq;
using System.Text;
using System.Collections.Generic;
using SoulsFormats;
public class KG {
public static void Build(string dir,string src){
var b=BND4.Read(src);
var f=FLVER2.Read(b.Files[1].Bytes);
var t=TPF.Read(b.Files[0].Bytes);
var mat=f.Materials[0];var template=f.Meshes[0];
f.Materials.Clear();f.Meshes.Clear();t.Textures.Clear();
f.Header.BoundingBoxMin=new Vector3(-1,-.2f,-1.5f);f.Header.BoundingBoxMax=new Vector3(1,2.3f,1.5f);
var ids=new HashSet<string>();
using var r=new BinaryReader(File.OpenRead(dir+"/geo"));
while(r.BaseStream.Position<r.BaseStream.Length){
var id=Encoding.ASCII.GetString(r.ReadBytes(16)).TrimEnd('\0');int n=r.ReadInt32(),ni=r.ReadInt32();
var m=new FLVER2.Mesh{Dynamic=1,DefaultBoneIndex=2,MaterialIndex=f.Materials.Count,BoundingBox=new FLVER2.Mesh.BoundingBoxes{Min=f.Header.BoundingBoxMin,Max=f.Header.BoundingBoxMax}};
m.VertexBuffers.Add(new FLVER2.VertexBuffer(0));
var ma=new FLVER2.Material("Avatar_"+m.MaterialIndex,mat.MTD,mat.Unk18){GXIndex=mat.GXIndex};
string[] maps={id,"zero","normal","zero","",""};
for(int k=0;k<maps.Length;k++){
var o=mat.Textures[k];var key=maps[k];string pn=key==""?"":"Auto_"+key;
if(key!=""&&ids.Add(key))t.Textures.Add(new TPF.Texture(pn,5,0,File.ReadAllBytes(dir+"/"+key+".dds")));
ma.Textures.Add(new FLVER2.Texture(o.Type,key==""?"":pn+".tif",o.Scale,o.Unk10,o.Unk11,o.Unk14,o.Unk18,o.Unk1C));}
f.Materials.Add(ma);
float F()=>r.ReadSingle();
for(int i=0;i<n;i++){
var v=new FLVER.Vertex();v.Position=new Vector3(F(),F(),F());var h=new Vector3(F(),F(),F());v.Normal=h.LengthSquared()>.001?Vector3.Normalize(h):Vector3.UnitY;
var uv=new Vector3(F(),F(),0);v.UVs.Add(uv);v.UVs.Add(uv);
for(int j=0;j<4;j++)v.BoneIndices[j]=(int)F();
float sum=0;for(int j=0;j<4;j++){float w=F();sum+=w;v.BoneWeights[j]=w;}
if(sum<.01){v.BoneWeights[0]=1;v.BoneIndices[0]=58;}
for(int j=1;j<4;j++)if(v.BoneIndices[j]==v.BoneIndices[0]){v.BoneWeights[0]+=v.BoneWeights[j];v.BoneWeights[j]=0;}
v.Colors.Add(new FLVER.VertexColor(1f,1f,1f,1f));m.Vertices.Add(v);}
var ix=new List<int>();var tan=new Vector3[n];
for(int i=0;i<ni;i+=3){
int a=r.ReadInt32(),c=r.ReadInt32(),d=r.ReadInt32();
var u=m.Vertices[a];var v=m.Vertices[c];var w=m.Vertices[d];
var e=v.Position-u.Position;var g=w.Position-u.Position;var s=v.UVs[0]-u.UVs[0];var q=w.UVs[0]-u.UVs[0];
var det=s.X*q.Y-s.Y*q.X;if(Math.Abs(det)>1e-9){var tt=(e*q.Y-g*s.Y)/det;tan[a]+=tt;tan[c]+=tt;tan[d]+=tt;}
ix.Add(a);ix.Add(c);ix.Add(d);}
for(int i=0;i<n;i++){var v=m.Vertices[i];var h=v.Normal;var a=tan[i]-h*Vector3.Dot(h,tan[i]);if(a.LengthSquared()<.00001)a=Vector3.Cross(h,Math.Abs(h.Y)<.9?Vector3.UnitY:Vector3.UnitX);var tt=new Vector4(Vector3.Normalize(a),1);v.Tangents.Add(tt);v.Tangents.Add(tt);}
foreach(var fs in template.FaceSets)m.FaceSets.Add(new FLVER2.FaceSet(fs.Flags,false,false,fs.Unk06,new List<int>(ix)));
f.Meshes.Add(m);}
b.Files[0].Bytes=t.Write();b.Files[1].Bytes=f.Write();b.Write(dir+"/lg.dcx");
var test=BND4.Read(dir+"/lg.dcx");var f2=FLVER2.Read(test.Files[1].Bytes);var t2=TPF.Read(test.Files[0].Bytes);
foreach(var m in f2.Meshes){
foreach(var v in m.Vertices){float s=0;for(int j=0;j<4;j++){s+=v.BoneWeights[j];if(v.BoneIndices[j]>=f2.Bones.Count)throw new Exception("bone");}if(Math.Abs(s-1)>.012||!float.IsFinite(v.Position.Length()))throw new Exception("weights "+s);}
if(m.FaceSets.Any(fs=>fs.Indices.Any(i=>i<0||i>=m.Vertices.Count)))throw new Exception("indices");}
Console.WriteLine($"{f2.Meshes.Count} meshes {f2.Meshes.Sum(m=>m.Vertices.Count)} verts {f2.Meshes.Sum(m=>m.FaceSets[0].Indices.Count)/3} triangles {t2.Textures.Count} textures");
}
public static void Main(string[] args){
 System.Text.Encoding.RegisterProvider(System.Text.CodePagesEncodingProvider.Instance);
 string root=AppContext.BaseDirectory,rig=Path.Combine(root,"rig.bin");
 if(args[0]=="seed"){
 var b=BND4.Read(args[1]);var f=FLVER2.Read(b.Files[1].Bytes);var t=TPF.Read(b.Files[0].Bytes);
 var mat=f.Materials[2];var m=f.Meshes[2];var gx=f.GXLists[mat.GXIndex];var layout=f.BufferLayouts[2];
 f.Dummies.Clear();f.Meshes.Clear();f.Materials.Clear();t.Textures.Clear();
 mat.Name="Base";foreach(var tex in mat.Textures)tex.Path="";
 f.GXLists.Clear();f.GXLists.Add(gx);mat.GXIndex=0;f.Materials.Add(mat);
 f.BufferLayouts.Clear();f.BufferLayouts.Add(layout);m.VertexBuffers[0].LayoutIndex=0;m.MaterialIndex=0;
 m.Vertices.Clear();for(int j=0;j<3;j++){
 var v=new FLVER.Vertex();v.Position=Vector3.Zero;v.Normal=Vector3.UnitY;v.BoneWeights[0]=1;v.BoneIndices[0]=97;v.UVs.Add(Vector3.Zero);v.UVs.Add(Vector3.Zero);v.Tangents.Add(Vector4.UnitX);v.Tangents.Add(Vector4.UnitX);v.Colors.Add(new FLVER.VertexColor(1f,1f,1f,1f));m.Vertices.Add(v);}
 foreach(var fs in m.FaceSets){fs.Indices.Clear();fs.Indices.AddRange(new int[]{0,1,2});}
 f.Meshes.Add(m);b.Files[1].Bytes=f.Write();b.Files[0].Bytes=t.Write();b.Write(rig);return;
 }
 string dir=Directory.GetCurrentDirectory();
 Build(dir,rig);
 var package=BND4.Read(rig);
 var fl=FLVER2.Read(package.Files[1].Bytes);
 var tpf=TPF.Read(package.Files[0].Bytes);
 string[] maps={"zero","zero","normal","zero","",""};
 for(int i=0;i<6;i++)fl.Materials[0].Textures[i].Path=maps[i]==""?"":"Blank_"+maps[i]+".tif";
 foreach(var key in new[]{"zero","normal"})tpf.Textures.Add(new TPF.Texture("Blank_"+key,5,0,File.ReadAllBytes(key+".dds")));
 package.Files[0].Bytes=tpf.Write();package.Files[1].Bytes=fl.Write();
 Directory.CreateDirectory("parts");
 foreach(string slot in new[]{"am","bd","fc","lg"}){
 int[] slots=slot=="am"?new[]{9000,9010,9020,9110,9120,9130}:slot=="bd"?new[]{9000,9030,9040,9110,9120,9130}:slot=="fc"?new[]{200,210,220,230,240}:new[]{9000,9050,9110,9120,9130};
 foreach(int id in slots){
 string name=slot+"_m_"+id.ToString("D4");string output=Path.Combine("parts",name+".partsbnd.dcx");
 if(slot=="lg")File.Copy("lg.dcx",output,true);
 else{
 foreach(var file in package.Files)file.Name=@"N:\FDP\data\INTERROOT_win64\parts\"+(slot=="fc"?"Face":"FullBody")+@"\"+name.ToUpperInvariant()+@"\"+name.ToUpperInvariant()+Path.GetExtension(file.Name);
 package.Write(output);
 }
 }
 }
}
}

