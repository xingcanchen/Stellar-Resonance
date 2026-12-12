in vec3 tint;
in vec3 shape;
in float opacity;
out vec4 frag;
void main(){
    vec2 p=rot(shape.x)*(gl_PointCoord*2.-1.);
    p.y*=shape.y;
    float r=dot(p,p);
    float a=exp(-r*5.)*2.+.15*exp(-r*1.7);
    if(shape.z>.5)a=1.-smoothstep(.38,.6,length(p)+.37*abs(p.y)-.14*sin(6.*p.x));
    frag=vec4(tint*a*opacity,0.);
}
