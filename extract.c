#include "ufbx.h"
#include <stdio.h>
#include <stdlib.h>
static FILE *o;
void put(int x){fwrite(&x,4,1,o);}
void num(float x){fwrite(&x,4,1,o);}
void vec(ufbx_vec3 a){num(a.x);num(a.y);num(-a.z);}
void str(ufbx_string s){put(s.length);fwrite(s.data,1,s.length,o);}
int main(){
 ufbx_load_opts opts={0};opts.target_axes=ufbx_axes_right_handed_y_up;opts.target_unit_meters=1;opts.generate_missing_normals=true;opts.ignore_animation=true;
 ufbx_error e;ufbx_scene*s=ufbx_load_file("source.fbx",&opts,&e);
 if(!s){char msg[512];ufbx_format_error(msg,512,&e);fprintf(stderr,"%s",msg);return 1;}
 o=fopen("raw","wb");if(!o)return 2;
 put(s->nodes.count);
 for(size_t j=0;j<s->nodes.count;j++){ufbx_node*n=s->nodes.data[j];str(n->name);put(n->parent?n->parent->typed_id:-1);vec(n->node_to_world.cols[3]);}
 for(size_t j=0;j<s->nodes.count;j++){
 ufbx_node*n=s->nodes.data[j];ufbx_mesh*m=n->mesh;if(!m||!n->visible)continue;
 if(!m->vertex_uv.exists||!m->skin_deformers.count){fprintf(stderr,"Missing skin or UV: %s",n->name.data);return 3;}
 ufbx_skin_deformer*skin=m->skin_deformers.data[0];ufbx_matrix nm=ufbx_matrix_for_normals(&n->geometry_to_world);
 str(n->name);put(n->materials.count);
 for(size_t k=0;k<n->materials.count;k++){
 ufbx_material*mat=n->materials.data[k];str(mat->name);
 ufbx_texture*t=mat->pbr.base_color.texture;if(!t)t=mat->fbx.diffuse_color.texture;
 if(t){str(t->filename);put(t->content.size);if(t->content.size)fwrite(t->content.data,1,t->content.size,o);}else{put(0);put(0);}
 }
 put(m->num_indices);
 for(size_t i=0;i<m->num_indices;i++){
 vec(ufbx_transform_position(&n->geometry_to_world,ufbx_get_vertex_vec3(&m->vertex_position,i)));
 vec(ufbx_transform_direction(&nm,ufbx_get_vertex_vec3(&m->vertex_normal,i)));
 ufbx_vec2 uv=ufbx_get_vertex_vec2(&m->vertex_uv,i);num(uv.x);num(1-uv.y);
 ufbx_skin_vertex sv=skin->vertices.data[m->vertex_indices.data[i]];
 float ids[4]={0},ws[4]={0};
 for(size_t k=0;k<4&&k<sv.num_weights;k++){
 ufbx_skin_weight w=skin->weights.data[sv.weight_begin+k];ufbx_node*bone=skin->clusters.data[w.cluster_index]->bone_node;if(bone){ids[k]=bone->typed_id;ws[k]=w.weight;}}
 fwrite(ids,4,4,o);fwrite(ws,4,4,o);
 }
 uint32_t*idx=malloc((m->max_face_triangles*3+3)*4);if(!idx)return 4;
 for(size_t i=0;i<m->num_faces;i++){
 uint32_t len=ufbx_triangulate_face(idx,m->max_face_triangles*3,m,m->faces.data[i]);
 for(size_t k=0;k<len;k++){put(m->face_material.count?m->face_material.data[i]:0);fwrite(idx+k*3,4,3,o);}
 }free(idx);put(-1);
 }
 put(-1);return fclose(o);
}
long ftello(FILE *fp){return ftell(fp);}
