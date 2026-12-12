out vec3 tint;
out vec3 shape;
out float opacity;
uint rng;
float rand1(){rng=rng*747796405u+2891336453u;uint w=((rng>>((rng>>28u)+4u))^rng)*277803737u;return float((w>>22u)^w)/4294967296.;}
void main(){
    rng=uint(gl_VertexID)+uint(seed*4096.);
    float k=rand1(),a=rand1()*TAU,x=rand1(),y=rand1(),j=rand1(),h=rand1();
    float r=max(1.16,radius+.12)+x*(theme==4?.74:1.42);
    float s=.34+pow(j,11.)*1.8;
    float amp=.18;
    float clock=(t*.33+orbit*.61)*speed;
    vec3 pos;
    if(k<.78){
        float lane=floor(y*float(rings));
        if(rings==0){gl_Position=vec4(-3.,0,0,1);return;}
        r=mix(r,max(radius+.13,1.2)+1.29*(lane+.5)/float(rings),.36);
        a+=clock*1.35/pow(r,1.5);
        float ripple=sin(a*(3.+lane)+orbit*2.+lane)*(.018+.074*mid+.033*note);
        float spread=(theme==4?.025:theme==1?.24:.096);
        float z=(h-.5)*spread*(.42+body+peak)+ripple+wave()*.21*sin(a*9.+x);
        r=r*disk()+.041*mid*cos(4.*a+orbit)+wave()*.15;
        pos=vec3(r*sin(a),z,r*cos(a));
        if(theme==2||theme==4)pos.xy=rot((lane-1.)*(theme==4?.44:.115))*pos.xy;
        if(theme==3)pos.y+=.28*sin(a*2.+clock+x);
        amp*=.17+smoothstep(.82,1.05,length(cross(pos,lightDir()))+max(dot(pos,lightDir()),0.));
        amp*=(.41+mid+peak+hi*sq(h))*(.46+.54*smoothstep(0.,10.,t));
    }else{
        float b=acos(2.*y-1.);
        a+=clock*.052/(.5+x);
        vec3 unit=vec3(sin(a)*sin(b),cos(b),cos(a)*sin(b));
        r=1.3+x*x*18.;
        if(k>.966){
            float life=age*(.53+h);
            r=1.04+life*(4.8+peak*2.)/(1.+life*.65);
            amp=force*(.17+.83*peak)*exp(-life*4.2)*(.4+hi);
            if(age>3.)amp=0.;
        }else{
            r+=sin(a*5.+drift*.14)*.23+x*.41*sin(t*.4+y*31.);
            r-=.42*body;
            amp=(.018+.53*pow(j,5.))*(.52+air+snap*h+peak*.42);
        }
        pos=unit*r;
        pos.y+=.11*sin(a*7.+t*.51);
    }
    vec3 view=(pos-eye)*cam;
    float dist=length(view);
    vec2 uv=view.xy*zoom/max(.01,view.z)-jitter/res.y;
    gl_Position=vec4(2.*uv*vec2(res.y/res.x,1.),dist/256.-1.,1.);
    if(view.z<.04)gl_Position.x=-5.;
    float size=s*res.y*.0036/max(.24,dist);
    bool petal=theme==3&&j>.977;
    if(petal)size*=3.;
    float dof=min(10.,abs(1./max(.1,dist)-1./length(eye))*3.);
    float stretch=1.+trail*(k>.966?2.4:(k>.94?6.:.36))*h;
    float dia=clamp(size*stretch+dof,1.25,72.);
    gl_PointSize=dia;
    shape=vec3(a+t*.17,stretch,petal?1.:0.);
    opacity=amp*smoothstep(.17,.82,dist)*min(1.,size*size*stretch*stretch/(dia*dia)*1.8);
    tint=mix(A,B,smoothstep(.54,.99,y))+vec3(.28*j);
    if(petal)tint=B*2.;
}



