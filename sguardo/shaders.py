"""Shader GLSL del motore a nuvole di glifi."""

# ---------------------------------------------------------------- glifi 3D
GLYPH_VS = r"""
#version 330
in vec3 i_pos; in vec3 i_nrm; in vec4 i_info; in vec3 i_alb; in vec3 i_bake;
uniform mat4 u_vp;
uniform vec3 u_cam; uniform vec3 u_fwd;
uniform float u_time, u_d0, u_maxL, u_open, u_focal, u_maxd, u_amb, u_fogk, u_entvis, u_flick;
uniform vec4 u_fl;
uniform sampler2D u_occ; uniform vec2 u_osize;
uniform vec4 u_enm[8];
uniform float u_ramp[16]; uniform int u_nramp;
uniform float u_grass[5];
uniform float u_star;
uniform float u_gscale; uniform float u_exp;
flat out vec2 v_cell;
out vec3 v_col;

float hs(float n){ return fract(sin(n*127.1+1.7)*43758.5453); }

float los(vec3 a, vec3 b){
    vec2 pa = a.xz; vec2 dv = b.xz - pa; float len = length(dv);
    if(len < 0.4) return 1.0;
    vec2 dir = dv/len; float t = 0.35; float end = len - 0.3;
    for(int i=0;i<90;i++){
        if(t >= end) break;
        vec2 q = pa + dir*t;
        if(textureLod(u_occ, q/u_osize, 0.0).r > 0.9) return 0.0;
        t += 0.3;
    }
    return 1.0;
}

vec2 cellOf(int idx){ return vec2(float(idx % 16), float(idx / 16)); }

void main(){
    gl_Position = vec4(2.0,2.0,2.0,1.0); gl_PointSize = 0.0; v_col = vec3(0.0); v_cell = vec2(0.0);
    float seed = i_info.x; float L = i_info.y; int kind = int(i_info.z + 0.5); float sp = i_info.w;
    vec3 p = i_pos; vec3 toC = p - u_cam; float d = length(toC);
    if(d > u_maxd && kind != 6) return;
    float t = u_time;
    bool dyn = (kind >= 7);
    if(!dyn && kind != 6){
        float lf = log2(max(d, 0.05)/u_d0);
        float w = smoothstep(L-0.3, L+0.3, lf) * (1.0 - smoothstep(L+0.7, L+1.3, lf));
        if(L < 0.5) w = 1.0 - smoothstep(0.7, 1.3, lf);
        if(L > u_maxL - 0.5) w = smoothstep(L-0.3, L+0.3, lf);
        if(L < 0.5 && u_maxL < 0.5) w = 1.0;
        if(seed > w) return;
    }
    // anomalia: il testo vicino ai mostri trema / va contro vento
    float anom = 0.0;
    for(int k=0;k<8;k++){
        if(u_enm[k].w > 0.5){
            float dd = distance(p.xz, u_enm[k].xy);
            anom = max(anom, clamp(1.0 - dd/3.4, 0.0, 1.0) * (1.0 - u_enm[k].z));
        }
    }
    vec3 q = p;
    float jit = sp * 0.13;
    q += vec3(sin(t*1.7+seed*61.0), sin(t*2.3+seed*97.0)*0.6, cos(t*1.3+seed*43.0)) * jit * (1.0 + 5.0*anom);
    float lean = 0.0;
    if(kind == 3){
        float wind = sin(t*1.5 + p.x*0.55 + p.z*0.32) + 0.5*sin(t*2.7 + p.x*1.3 - p.z*0.7);
        float rev = -sin(t*2.6 + p.x*0.55)*1.2 + sin(t*19.0 + seed*30.0)*0.7;
        lean = mix(wind, rev, anom);
        q.x += lean * p.y * 0.22 * u_gscale;
    }
    if(kind == 5){ q.x += sin(t*0.9 + p.y*0.7 + seed*5.0)*0.05; }
    vec4 clip = u_vp * vec4(q, 1.0);
    if(clip.w < 0.06) return;
    vec2 nd = clip.xy / clip.w;
    if(abs(nd.x) > 1.12 || abs(nd.y) > 1.12) return;
    if(kind != 6){
        if(los(u_cam, q) < 0.5) return;
    }
    vec3 dirp = toC / max(d, 0.001);
    float facing = clamp(dot(i_nrm, -dirp), 0.0, 1.0);
    if(kind <= 2 && dot(i_nrm, -dirp) < -0.04) return;
    float cosang = dot(dirp, u_fwd);
    float cone = smoothstep(u_fl.y, u_fl.z, cosang);
    float fl = u_fl.x * u_fl.w * cone / (1.0 + 0.10*d + 0.045*d*d) * (0.30 + 0.70*facing);
    float near = 0.12 * smoothstep(3.6, 0.0, d) * (0.4 + 0.6*facing);
    float see = u_open * 0.07 / (1.0 + 0.14*d);
    vec3 col;
    if(kind == 7){
        float e = u_entvis * i_bake.x;
        float seeing = smoothstep(0.45, 0.9, u_open);
        col = i_alb * (e + (fl*1.5 + near*0.7)*seeing*step(0.001, i_bake.x));
    } else if(kind == 8){
        col = i_alb * (0.6 + 0.4*sin(t*3.0 + seed*6.0)) * i_bake.x;
    } else if(kind == 9){
        col = i_alb * (i_bake + vec3(0.85,0.9,1.0)*fl + vec3(0.6,0.55,0.8)*(near+see) + vec3(0.35,0.4,0.6)*u_amb);
    } else if(kind == 6){
        col = i_alb * (0.25 + 0.75*hs(seed*7.0 + floor(t*0.8 + seed*9.0)));
    } else {
        vec3 bk = i_bake * (1.0 + u_flick*0.10*sin(t*8.0 + seed*23.0));
        col = i_alb * (bk + vec3(0.85,0.9,1.0)*fl + vec3(0.62,0.55,0.85)*(near+see) + vec3(0.35,0.4,0.6)*u_amb);
    }
    if(kind != 6) col *= exp(-d*u_fogk);
    col *= u_exp;
    float lum = dot(col, vec3(0.30,0.55,0.15));
    float b = pow(clamp(lum*1.2, 0.0, 1.0), 0.62);
    if(b < 0.035) return;
    int gi;
    if(kind == 3){
        float s = lean*0.5 + (seed-0.5)*0.4;
        int c = (s > 0.26) ? 0 : ((s < -0.26) ? 2 : 1);
        float g = u_grass[c];
        if(seed > 0.90) g = u_grass[3];
        if(seed > 0.96) g = u_grass[4];
        gi = int(g + 0.5);
    } else if(kind == 6){
        gi = int(u_grass[3] + 0.5);
        if(seed > 0.8) gi = int(u_star + 0.5);
    } else {
        float r = b * float(u_nramp - 1) + (hs(seed*13.0 + floor(t*0.6 + seed*5.0)) - 0.5) * 1.3;
        r += (hs(seed*3.0 + floor(t*14.0)) - 0.5) * 3.0 * anom;
        gi = int(u_ramp[clamp(int(r + 0.5), 0, u_nramp-1)] + 0.5);
    }
    float size = sp * 1.20 * u_focal / clip.w;
    size = clamp(size, 2.0, 70.0);
    gl_Position = clip;
    gl_PointSize = size;
    v_cell = cellOf(gi);
    v_col = min(col * 1.35, vec3(1.0)) * (0.55 + 0.45*b) + vec3(0.02);
}
"""

GLYPH_FS = r"""
#version 330
uniform sampler2D u_atlas;
uniform float u_a2c;
flat in vec2 v_cell;
in vec3 v_col;
out vec4 f_color;
void main(){
    vec2 uv = (v_cell + vec2(gl_PointCoord.x, gl_PointCoord.y)) / vec2(16.0, 6.0);
    float a = texture(u_atlas, uv).r;
    if(u_a2c < 0.5){ if(a < 0.45) discard; f_color = vec4(v_col, 1.0); }
    else { if(a < 0.05) discard; f_color = vec4(v_col, a); }
}
"""

# ---------------------------------------------------------------- composito
QUAD_VS = r"""
#version 330
in vec2 in_pos;
void main(){ gl_Position = vec4(in_pos, 0.0, 1.0); }
"""

COMP_FS = r"""
#version 330
uniform sampler2D u_scene; uniform sampler2D u_ui; uniform sampler2D u_atlas;
uniform vec2 u_res;
uniform float u_time, u_att, u_lid, u_eyeA, u_glitch, u_wflash, u_fade, u_dead, u_deadT, u_open, u_heart, u_eyeKind, u_fadeCol, u_blink;
uniform float u_ramp[16];
out vec4 f_color;

float h21(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
float vn(vec2 p){
    vec2 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f);
    return mix(mix(h21(i), h21(i+vec2(1,0)), f.x), mix(h21(i+vec2(0,1)), h21(i+vec2(1,1)), f.x), f.y);
}

// Occhio gigante: restituisce (glyph idx, tint r,g,b, alpha) ; idx<0 = nessuno, idx==999 = blocco nero
struct EyeCell { float g; vec3 tint; float a; };

EyeCell eyeCell(vec2 sc, vec2 ci){
    EyeCell c; c.g = -1.0; c.tint = vec3(1.0); c.a = 0.0;
    float sy = u_res.y - sc.y;
    float scn = smoothstep(0.0, 0.6, u_deadT) * u_dead;
    float EW = min(u_res.x*0.47, u_res.y*0.75) * (1.0 + 1.5*scn);
    float ECx = u_res.x*0.5, ECy = mix(u_res.y*0.30, u_res.y*0.5, scn);
    float ex = (sc.x - ECx)/EW, ey = (sy - ECy)/EW;
    if(abs(ex) > 1.15) return c;
    float lid = u_dead > 0.5 ? 1.0 : u_lid;
    float att = u_dead > 0.5 ? 1.0 : u_att;
    float q = pow(max(0.0, 1.0-ex*ex), 0.85);
    float up = 0.40*lid*q, lo = 0.30*lid*q;
    float gaz = clamp(att*1.4, 0.0, 1.0);
    float gx = mix(sin(u_time*0.4)*0.2, 0.0, gaz), gy = mix(sin(u_time*0.31)*0.05, 0.0, gaz);
    float ri = 0.27, rp = u_dead > 0.5 ? 0.06 : 0.09 + 0.12*att;
    if(u_eyeKind > 0.5){ rp = 0.05 + 0.04*att; }          // occhio "umano" del finale: pupilla piccola
    float vein = 0.78 - 0.28*att;
    if(ey > -up && ey < lo && abs(ex) < 1.0){
        if(ey < -up+0.03 || ey > lo-0.025){ c.g = 999.0; c.a = 1.0; return c; }
        float ddx = ex-gx, ddy = ey-gy; float r = length(vec2(ddx,ddy));
        if(r < rp){
            c.g = 999.0; c.a = 1.0;
            if(length(vec2(ddx+0.045, ddy+0.045)) < 0.022){ c.g = 32.0; c.tint = vec3(1.0); }
            return c;
        } else if(r < ri){
            if(r > ri-0.03){ c.g = 999.0; c.a = 1.0; return c; }
            float an = atan(ddy, ddx);
            float s = 0.5 + 0.5*sin(an*20.0 + vn(vec2(r*8.0, an*3.0))*3.0);
            float lum = 0.30 + 0.60*s*(1.0 - r/ri*0.3);
            c.g = u_ramp[int(clamp(floor(lum*10.0), 0.0, 15.0))];
            vec3 irisC = u_eyeKind > 0.5 ? vec3(0.45,0.62,0.85) : vec3(1.0,0.16,0.24);
            c.tint = lum > 0.8 ? vec3(1.0) : irisC; c.a = 1.0; return c;
        } else {
            float lum = 0.5 + 0.4*vn(vec2(ex*9.0, ey*9.0)) - 0.25*pow(abs(ex), 3.0);
            c.g = u_ramp[int(clamp(floor(lum*10.0), 1.0, 15.0))];
            bool vv = vn(vec2(ex*14.0+5.0, ey*14.0)) > vein && abs(ex) > 0.28;
            c.tint = vv ? vec3(1.0,0.16,0.24) : vec3(0.93,0.90,0.98); c.a = 0.92; return c;
        }
    } else if(lid > 0.3 && ey <= -up && ey > -up-0.1 && abs(ex) < 1.0){
        if(ey > -up-0.014){ c.g = 999.0; c.a = 1.0; return c; }
        if(sin(ex*38.0) > 0.5){ c.g = 92.0; c.tint = vec3(1.0); c.a = 0.85; return c; }
    }
    return c;
}

void main(){
    vec2 frag = gl_FragCoord.xy;
    vec2 uv = frag / u_res;
    float T = u_time;
    // glitch a righe
    float rowH = max(2.0, u_res.y/90.0);
    float rowId = floor(frag.y/rowH);
    float tq = floor(T*14.0);
    float gl = u_glitch;
    float rg = step(h21(vec2(rowId, tq)), gl*0.2);
    float shift = (h21(vec2(rowId, tq+99.0)) - 0.5) * gl * 0.12 * rg;
    vec2 suv = vec2(uv.x + shift, uv.y);
    float ca = (0.0015 + 0.010*gl + 0.004*u_att*u_att) * (0.4 + rg*2.0);
    vec3 sc;
    sc.r = texture(u_scene, suv + vec2(ca,0.0)).r;
    sc.g = texture(u_scene, suv).g;
    sc.b = texture(u_scene, suv - vec2(ca,0.0)).b;
    // grado colore: occhio chiuso = viola freddo, occhio aperto = rosso scuro
    float lum = dot(sc, vec3(0.3,0.55,0.15));
    vec3 cold = vec3(0.60,0.55,0.95), warm = vec3(1.0,0.50,0.52);
    vec3 grade = mix(cold, warm, u_open*0.55 + u_att*0.35);
    vec3 col = mix(vec3(lum)*grade, sc*mix(vec3(1.0), grade*1.1, 0.35), 0.55 + 0.25*u_open);
    // occhio gigante (griglia ascii a schermo)
    float cellH = max(9.0, u_res.y/70.0); float cellW = cellH*0.58;
    vec2 cs = vec2(cellW, cellH);
    vec2 ci = floor(frag/cs); vec2 sc2 = (ci+0.5)*cs;
    float ea = u_dead > 0.5 ? 1.0 : u_eyeA;
    if(ea > 0.01 && h21(ci + floor(T*10.0)) < ea){
        EyeCell ec = eyeCell(sc2, ci);
        if(ec.g > 998.0){ col = mix(col, vec3(0.0), ec.a); }
        else if(ec.g >= 0.0){
            vec2 lp = frag/cs; float lu = fract(lp.x); float lv = 1.0 - fract(lp.y);
            float gi = ec.g; vec2 cell = vec2(mod(gi,16.0), floor(gi/16.0));
            float a = texture(u_atlas, (cell + vec2(lu,lv))/vec2(16.0,6.0)).r;
            col = mix(col, ec.tint*1.05, a*ec.a);
        }
    }
    // vignette e battito
    vec2 vv = uv*2.0-1.0;
    float vg = smoothstep(0.35, 1.45, dot(vv,vv)*0.8);
    col *= 1.0 - vg*(0.55 + 0.25*u_heart);
    col += vec3(1.0,0.05,0.1) * vg * 0.10 * u_heart;
    // grana
    col += (h21(frag + T*61.0) - 0.5) * 0.035;
    // palpebre
    float edgeY = abs(uv.y-0.5)*2.0;
    float bl = u_blink;
    if(edgeY > 1.0-bl) col *= 0.0;
    else if(bl > 0.001 && edgeY > 1.0-bl-0.03) col = mix(col, vec3(0.6,0.05,0.1), 0.6);
    col = mix(col, vec3(u_fadeCol), u_fade);
    // UI
    vec4 ui = texture(u_ui, vec2(uv.x, 1.0-uv.y));
    col = mix(col, ui.rgb, ui.a);
    // flash e fade
    col = mix(col, vec3(1.0), u_wflash);
    f_color = vec4(clamp(col, 0.0, 1.0), 1.0);
}
"""
