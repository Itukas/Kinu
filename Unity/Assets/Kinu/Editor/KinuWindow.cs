using System;
using System.Linq;
using UnityEngine;
using UnityEditor;
namespace Itukas.Kinu {
public class KinuWindow:EditorWindow {
 GameObject avatar; Renderer[] items;bool[] selected;Vector2 scroll;
 public static void Open(GameObject source){
  var win=GetWindow<KinuWindow>(true,"Kinu 1.3 · Itukas");
  win.minSize=new Vector2(410,420);
  win.avatar=source;win.items=Visible(source);win.selected=win.items.Select(Default).ToArray();win.Show();
 }
 public static Renderer[] Visible(GameObject a)=>a.GetComponentsInChildren<Renderer>(false).Where(r=>r.enabled&&!r.forceRenderingOff&&(r is SkinnedMeshRenderer||r is MeshRenderer)).ToArray();
 public static bool Default(Renderer r)=>r.name!="AntiCulling"&&r.name!="UI"&&r.name!="Dummy_1"&&r.name!="Dummy_2";
 void OnGUI(){
  if(!avatar||items==null){EditorGUILayout.HelpBox("请重新选择角色。",MessageType.Info);return;}
  GUILayout.Space(10);GUILayout.Label(avatar.name+"   ·   "+selected.Count(x=>x)+" / "+items.Length,EditorStyles.boldLabel);
  EditorGUILayout.HelpBox("仅列出当前启用的网格。请取消勾选不需要的道具和辅助网格。导出会在副本上运行 NDMF。",MessageType.Info);
  GUILayout.BeginHorizontal();
  if(GUILayout.Button("全选"))for(int i=0;i<items.Length;i++)selected[i]=true;
  if(GUILayout.Button("仅蒙皮网格"))for(int i=0;i<items.Length;i++)selected[i]=items[i] is SkinnedMeshRenderer&&Default(items[i]);
  if(GUILayout.Button("默认"))for(int i=0;i<items.Length;i++)selected[i]=items[i]&&Default(items[i]);
  GUILayout.EndHorizontal();
  scroll=GUILayout.BeginScrollView(scroll);
  for(int i=0;i<items.Length;i++)if(items[i])selected[i]=EditorGUILayout.ToggleLeft(new GUIContent(items[i].name,AnimationUtility.CalculateTransformPath(items[i].transform,avatar.transform)),selected[i]);
  GUILayout.EndScrollView();
  if(GUILayout.Button("导出当前穿搭  ·  .kinu",GUILayout.Height(34))){
   if(!items.SequenceEqual(Visible(avatar))){ShowNotification(new GUIContent("网格已更改，请重新打开窗口"));return;}
   if(!selected.Any(x=>x))return;
   string path=EditorUtility.SaveFilePanel("Kinu · 导出角色","",avatar.name,"kinu");
   if(string.IsNullOrEmpty(path))return;
   try{var msg=KinuExporter.Export(avatar,path,selected);EditorUtility.DisplayDialog("Kinu · Itukas",msg+"\n"+path,"完成");}
   catch(Exception e){Debug.LogException(e);EditorUtility.DisplayDialog("Kinu",e.GetBaseException().Message,"确定");}
  }
 }
}
}

