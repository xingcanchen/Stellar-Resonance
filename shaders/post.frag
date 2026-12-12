uniform sampler2D hdr, lettering;
out vec4 frag;
void main(){
    vec2 uv=gl_FragCoord.xy/res;
    vec2 p=uv-.5;
    vec3 c=textureLod(hdr,uv,0.).rgb;
    float level=log2(res.y/1080.);
    vec3 blur=vec3(0);
    for(int i=2;i<8;i++)blur+=textureLod(hdr,uv,float(i)+level).rgb*.079;
    c+=blur*bloom;
    c*=exposure*fade*(1.21-.98*dot(p,p));
    c=(c*(2.51*c+.03))/(c*(2.43*c+.59)+.14);
    c=pow(clamp(c,0.,1.),vec3(.4545*contrast));
    vec2 st=p*vec2(res.x/res.y,-1.)*max(1.,1.65*res.y/res.x)+vec2(.5,.5);
    st.x=(st.x-.5)*.74+.5;
    st.y=(st.y-.5)*3.7+.5;
    float alpha=texture(lettering,st).r;
    c*=1.-.87*title; c=mix(c,vec3(.91,.96,1.),alpha*title);
    frag=vec4(c+(D(gl_FragCoord.xy,0.)-.5)/255.,1.);
}

