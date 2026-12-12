#version 430
uniform vec2 res,jitter;
uniform mat3 cam;
uniform vec3 eye,A,B;
uniform float t,lo,bass,body,mid,hi,air,top,energy,kick,snap,note,peak,age,force,orbit,drift,
    radius,spin,speed,trail,cloud,bloom,exposure,contrast,seed,fade,title,zoom;
uniform int theme,quality,rings;
uniform sampler3D field;
uniform sampler2D grain;
const float TAU=6.283185;
mat2 rot(float a){float c=cos(a),s=sin(a);return mat2(c,s,-s,c);}
float sat(float a){return clamp(a,0.,1.);}
float sq(float a){return a*a;}
float hash(float p){return fract(sin(p)*43758.5453);}
float N(vec3 p){return textureLod(field,p/128.,0.).r;}
float D(vec2 p,float l){return textureLod(grain,p/1024.,l).r;}
vec3 lightDir(){return normalize(vec3(-1.2,.64,-.63));}
float wave(){return force*exp(-age*2.9)*(.26+.74*peak)*(1.-smoothstep(.25,.55,age));}
float R(){return 1.+age*2.4;}
float disk(){return 1.+.075*peak+.03*bass;}
bool hole(){return theme==2||theme==4;}


