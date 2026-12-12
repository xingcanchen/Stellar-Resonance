layout(location=0) out vec4 frag;
float fb(vec3 p,int n){
    float a=.54,v=0.;
    for(int i=0;i<n;i++){
        v+=a*N(p);p=p.yzx*2.047+13.71;a*=.51;
    }return v;
}
float gas(vec2 p,float lod){
    float v=0.,a=.52;
    for(int i=0;i<6+quality;i++){
        v+=a*D(p,lod);p=mat2(1.66,1.21,-1.21,1.66)*p;a*=.535;lod+=.74;
    }return v;
}
vec3 starfield(vec2 uv,float freq,float prob,float s){
    vec2 g=uv*freq;
    vec2 id=floor(g);
    vec3 k=texelFetch(grain,ivec2(id)&1023,0).rgb;
    vec2 d=fract(g)-.1-.8*k.gb;
    float r=length(d)*res.y/freq;
    float a=sat((k.r-prob)/(1.-prob));
    return mix(A*.8+vec3(.15),B,k.g)*a*a*(1.+hi*.6*sin(t*3.+k.g*182.))*
        (3.*exp(-r*r/(s*s))+.13*exp(-r*.24));
}
vec3 sky(vec3 rd){
    vec3 sun=lightDir();
    float d=length(rd-sun);
    vec3 c=vec3(.0007,.001,.003);
    // Cylindrical projection, periodic turbulence in world coordinates
    vec3 v=normalize(rd+eye*.022);
    vec2 q=vec2(atan(v.x,-v.z),asin(v.y));
    vec2 uv=q;
    uv.y+=.34*sin(q.x*2.+.5);
    vec2 p=vec2(sin(q.x)*38.+cos(q.x)*18.,uv.y*38.+cos(q.x)*8.)+seed+vec2(t*.21,0);
    float lod=log2(1080./res.y)-2.;
    p+=vec2(fb(v*4.+seed,4),fb(v.zxy*4.3+seed,4))*6.;
    float a=gas(p*.32,lod);
    float b=gas(p*.65+vec2(13.*a,-9.*a)+eye.xy*.61,lod);
    float f=gas(p*1.8+vec2(a,b)*19.+eye.xy*1.9-vec2(.41,.17)*t,lod);
    float ribbon=exp(-abs(uv.y+.14+(a-.52)*1.9)*3.6);
    float dust=sq(sat(2.*(b+.35*f-.51)))*(.035+ribbon*1.37);
    vec3 cold=theme==0?vec3(.16,.09,.54):A*.52;
    vec3 hue=mix(cold,A,smoothstep(.32,.73,a));
    if(theme==4)hue*=.14;
    if(theme==3)hue=mix(A,B,b);
    c+=cloud*(.58+.45*body+.32*peak)*(
        hue*(.004+.16*dust*dust)*(.24+1.7*f*f)+
        mix(B,A,.22)*pow(sat((a+f)*.82-.4),6.)*ribbon*.39);
    c+=.41*starfield(q,159.,.91,.69)+.74*starfield(q,44.,.95,1.15);
    c+=B*(.010/(.013+d*d)+.6*exp(-d*16.)+8.*exp(-d*124.));
    // Distant satellite
    vec3 m=normalize(vec3(.48,.22,-1.)-eye*.008);
    float r=length(rd-m)/.041;
    if(r<1.){
        vec3 n=(rd-m)/.041-m*sqrt(1.-r*r);
        c=.003+A*(.008+.39*pow(r,8.))*max(0.,dot(n,sun))*(.5+N(n*6.));
    }
    return c;
}
float land(vec3 p){
    float m=fb(p*3.2+seed,5+quality);
    return m+.115*abs(fb(p*17.+m*4.,4)-.48)*2.;
}
vec3 surface(vec3 n,vec3 ray){
    vec3 l=lightDir();
    float mu=sat(dot(n,-ray)),sun=dot(n,l);
    vec3 p=n;
    p.xz=rot(t*.044*spin)*p.xz;
    vec3 u=p*3.1+seed;
    float h=land(p);
    float ridge=fb(u*4.1+h*.81,5+quality);
    float veins=abs(h+.087*ridge-.61);
    float lava=theme==1?1.:0.;
    float ocean=smoothstep(.53,.553,h);
    float crack=exp(-veins*(410.-lava*268.))+.13*exp(-veins*63.);
    float flow=fb(u*2.3+vec3(t*.19,0.,0.),4);
    float mask=smoothstep(.46,.66,flow);
    vec3 normal=normalize(cross(dFdx(n*(1.+h*.017)),dFdy(n*(1.+h*.017))));
    normal=faceforward(normal,ray,normal);
    float shade=max(0.,mix(sun,dot(normal,l),.62*ocean));
    float spec=pow(sat(dot(reflect(ray,n),l)),27.);
    vec3 rock=mix(A*.085,vec3(.43,.45,.51),smoothstep(.48,.76,h));
    vec3 albedo=mix(A*.26,rock,ocean);
    if(theme==1)albedo=vec3(.075,.026,.017);
    if(theme==3)albedo=mix(A*.48,B*.64,ocean);
    vec3 c=albedo*(.046+1.64*shade)*(.55+ridge*ridge*1.8)+spec*B*.68*(1.-ocean);
    float city=smoothstep(.69,.86,N(p*487.))*exp(-abs(h-.566)*58.);
    c+=mix(A,B,.77)*city*(.2+1.34*body);
    c+=mix(A,B,lava*.48+mask*.12)*crack*(.025+mask*(.57+lo*2.5+bass*1.3+peak*.96)+lava*.63);
    vec3 w=p;w.xz=rot(t*.012)*w.xz;
    float fog=fb(w*6.+ridge*.56+seed,5+quality);
    float cover=smoothstep(.54,.73,fog);
    c=mix(c,vec3(.78,.88,1.)*(.023+1.48*max(0.,sun)),cover*(.83-.69*lava));
    float rim=pow(1.-mu,3.);
    c+=A*(rim*(.24+.41*bass)+pow(1.-mu,11.)*2.7)*(.47+max(0.,sun+.5));
    c+=B*pow(1.-mu,6.)*sq(sat(sun+.58))*3.;
    return c;
}
void main(){
    vec2 uv=(gl_FragCoord.xy+jitter-.5*res)/res.y;
    vec3 ray=normalize(cam*vec3(uv,zoom));
    float b=-dot(eye,ray);
    float impact=length(eye+b*ray);
    float edge=impact-radius;
    vec3 color=vec3(0.);
    float depth=500.;
    if(edge<0.&&b>0.){
        depth=b-sqrt(radius*radius-impact*impact);
        vec3 n=normalize(eye+depth*ray);
        color=hole()?vec3(.0003):surface(n,ray);
    }else{
        vec3 rad=normalize(eye+b*ray);
        float w=(impact-R())*9.;
        float bend=wave()*.044*w*exp(-w*w);
        if(hole())bend+=.72*sq(radius/impact);
        color=sky(normalize(ray-rad*bend));
        float glint=sat(dot(rad,lightDir())+.49);
        vec3 ld=normalize(lightDir()-ray*dot(ray,lightDir()));
        vec2 flare=vec2(dot(cam[0],rad*impact-ld*radius),dot(cam[1],rad*impact-ld*radius));
        color+=B*(.21+kick*.32)*(.0017/(.0005+dot(flare,flare))+exp(-abs(flare.y)*136.-abs(flare.x)*3.));
        float x=max(edge,0.);
        float corona=1.;
        if(theme==1)corona=.21+2.7*fb(rad*9.+t*.32,6);
        color+=A*corona*(.24+glint*1.6+top*.23+wave()*.46)*
           (exp(-x*76.)*1.6+.21*exp(-x*11.)+.036*exp(-x*3.));
        if(hole()){
            float arc=abs(length(vec2(dot(rad,vec3(0,1,0))*.5,impact-1.19))-.52);
            color+=mix(A,B,.51)*(exp(-abs(x-.026)*195.)*4.+exp(-arc*49.)*.44);
        }
        color+=A*wave()*(exp(-abs(w)*4.)*.29+.052*exp(-w*w));
    }
    // Transparent thin disk, split into radial lanes with Keplerian drift
    float z=-eye.y/ray.y;
    if(z>0.&&z<depth&&rings>0){
        vec3 hit=eye+ray*z;
        float r=length(hit.xz)/disk();
        float a=atan(hit.x,hit.z);
        float start=hole()?1.01:max(1.23,radius+.12);
        float span=theme==4?.51:1.28;
        float f=(r-start)/span;
        if(f>0.&&f<1.){
            float streak=D(vec2(r*302.,3.),0.);
            float m=sin(a*7.+orbit*2.+r*33.);
            float lanes=.28+.72*smoothstep(.23,.68,D(vec2(r*38.,1.),0.));
            float cut=1.-.96*exp(-abs(f-.63)*124.);
            float density=lanes*streak*cut*smoothstep(0.,.04,f)*(1.-smoothstep(.77,1.,f));
            float line=abs(fract(f*float(rings)+.14*mid*m)-.5);
            float lit=.13+.87*smoothstep(.83,1.15,length(cross(hit,lightDir()))+max(0.,dot(hit,lightDir())));
            vec3 tint=mix(A,B,.5+.46*sin(3.*a+r*2.-orbit*.5));
            float v=theme==4?.08:theme==3?.21:hole()?1.4:.49;
            color*=1.-density*.57;
            color+=tint*lit*(density*v*(.4+body+.6*peak)+exp(-line*89.)*(.44+mid))*smoothstep(0.,.65,z);
        }
        color+=A*wave()*exp(-abs(r-R())*42.);
    }
    gl_FragDepth=depth/512.; frag=vec4(color,1.);
}




