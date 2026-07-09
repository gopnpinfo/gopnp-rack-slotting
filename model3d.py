# -*- coding: utf-8 -*-
"""배치 결과 -> three.js 3D 입체 모형 HTML 생성."""
import json
from slotting_core import PALETTE

def model3d_html(out, famorder, cfg):
    fmap = {f: i for i, f in enumerate(famorder)}
    fams = [[f, PALETTE[i % len(PALETTE)]] for i, f in enumerate(famorder)]
    cen = int(cfg["중앙"]); half = cen // 2
    def gi(z, col):
        n = int(col[1:])
        if z == "중앙": return ("F", n-1) if n <= half else ("B", n-half-1)
        if z == "상부": return ("T", n-1)
        return ("R", n-1)
    sl = []
    for _, r in out.iterrows():
        g, i = gi(r["구역"], r["열"])
        sl.append([g, i, int(r["단"]), fmap[r["지종계열"]], f'{r["지종"]}{int(r["평량"])}'])
    data = json.dumps({"FAMS": fams, "SL": sl, "cen": cen, "top": int(cfg["상부"]),
                       "rgt": int(cfg["우측"]), "lv": int(cfg["단수"])}, ensure_ascii=False)
    return _M3D.replace("__DATA__", data)

_M3D = """<div id="wrap" style="position:relative;width:100%;height:540px;background:#0e1117;border-radius:10px;overflow:hidden;cursor:grab">
<div id="tip" style="position:absolute;display:none;pointer-events:none;background:#fff;color:#111;border-radius:6px;padding:5px 9px;font-size:12px;font-family:sans-serif;z-index:5;white-space:nowrap"></div></div>
<div id="lg" style="display:flex;flex-wrap:wrap;gap:6px 12px;padding-top:8px;font-size:12px;color:#bbb;font-family:sans-serif"></div>
<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
<script>
var D=__DATA__;
function boot(){
if(!window.THREE){setTimeout(boot,60);return;}
var FAMS=D.FAMS,SL=D.SL,cen=D.cen,top=D.top,rgt=D.rgt,LV=D.lv,half=Math.floor(cen/2);
var el=document.getElementById('wrap'),tip=document.getElementById('tip');
var W=el.clientWidth||900,H=540;
var scene=new THREE.Scene();var cam=new THREE.PerspectiveCamera(42,W/H,0.1,3000);
var rn=new THREE.WebGLRenderer({antialias:true,alpha:true});rn.setSize(W,H);rn.setPixelRatio(Math.min(window.devicePixelRatio||1,2));el.appendChild(rn.domElement);
scene.add(new THREE.AmbientLight(0xffffff,0.86));
var d1=new THREE.DirectionalLight(0xffffff,0.5);d1.position.set(12,22,8);scene.add(d1);
var d2=new THREE.DirectionalLight(0xffffff,0.22);d2.position.set(-10,10,-12);scene.add(d2);
var root=new THREE.Group();scene.add(root);
var levelH=[1.0];for(var q=1;q<LV;q++)levelH.push(0.45);
var shelfY=[0];for(var s=0;s<levelH.length;s++)shelfY.push(shelfY[s]+levelH[s]);var ht=shelfY[shelfY.length-1];
var Wd=15.6,Dp=7.65;
var mDeck=new THREE.MeshLambertMaterial({color:0x9a9ea3}),mFrame=new THREE.MeshLambertMaterial({color:0x6f7378}),mFloor=new THREE.MeshLambertMaterial({color:0x30343d}),mAisle=new THREE.MeshLambertMaterial({color:0x378ADD,transparent:true,opacity:0.35}),mRoom=new THREE.MeshLambertMaterial({color:0x555a63});
function box(w,h,d,m){return new THREE.Mesh(new THREE.BoxGeometry(w,h,d),m);}
var mc={};function fmat(hex){if(!mc[hex])mc[hex]=new THREE.MeshLambertMaterial({color:hex});return mc[hex];}
function rr(c,x,y,w,h,r){c.beginPath();c.moveTo(x+r,y);c.arcTo(x+w,y,x+w,y+h,r);c.arcTo(x+w,y+h,x,y+h,r);c.arcTo(x,y+h,x,y,r);c.arcTo(x,y,x+w,y,r);c.closePath();}
function label(t,x,y,z){var cv=document.createElement('canvas');cv.width=140;cv.height=48;var c=cv.getContext('2d');c.fillStyle='rgba(255,255,255,0.94)';rr(c,3,3,134,42,9);c.fill();c.strokeStyle='rgba(20,20,20,0.4)';c.lineWidth=2.5;rr(c,3,3,134,42,9);c.stroke();c.fillStyle='#161616';c.font='bold 28px sans-serif';c.textAlign='center';c.textBaseline='middle';c.fillText(t,70,25);var tx=new THREE.CanvasTexture(cv);tx.minFilter=THREE.LinearFilter;var sp=new THREE.Sprite(new THREE.SpriteMaterial({map:tx,transparent:true}));sp.position.set(x,y,z);sp.scale.set(1.55,0.53,1);root.add(sp);}
var fl=box(Wd,0.06,Dp,mFloor);fl.position.set(0,-0.03,0);root.add(fl);
function structure(cx,cz,sx,sz){var ax=sx>=sz,L=ax?sx:sz,np=Math.max(2,Math.round(L/2.4)+1);for(var i=0;i<np;i++){var t=-L/2+L*(i/(np-1));for(var j=-1;j<=1;j+=2){var p=box(0.1,ht,0.1,mFrame);p.position.set(cx+(ax?t:sx/2*j),ht/2,cz+(ax?sz/2*j:t));root.add(p);}}for(var l=0;l<shelfY.length;l++){var sh=box(sx,0.04,sz,mDeck);sh.position.set(cx,shelfY[l],cz);root.add(sh);}}
structure(-1.65,-3.425,12.3,0.8);structure(-1.65,0.375,12.3,1.6);structure(7.4,0,0.8,7.45);
function aisle(cx,cz,w,d){var a=box(w,0.04,d,mAisle);a.position.set(cx,0.04,cz);root.add(a);}
aisle(-1.65,-1.725,12.3,2.6);aisle(-1.65,2.475,12.3,2.6);aisle(5.75,0,2.4,7.0);
var ff=box(Wd,0.05,3.0,mFloor);ff.position.set(0,-0.02,Dp/2+1.55);root.add(ff);
[[-6.2,1.0],[-3.0,1.0],[0.4,1.7]].forEach(function(v){var b=box(v[0]==0.4?3.0:2.8,v[1],2.4,mRoom);b.position.set(v[0],v[1]/2,Dp/2+1.5);root.add(b);});
function sp1(i,n,L){var m=0.6;if(n<=1)return 0;return -L/2+m+i*(L-2*m)/(n-1);}
function xF(i){return -1.65+sp1(i,half,12.3);}function xT(i){return -1.65+sp1(i,top,12.3);}function zR(i){return sp1(i,rgt,7.45);}
var goods=[];
SL.forEach(function(s){var g=s[0],i=s[1],lv=s[2],fi=s[3],lab=s[4];var gh=levelH[lv-1]*0.8,y=shelfY[lv-1]+0.05+gh/2,mx,mz,bx,bz;
if(g==='R'){mx=7.4;mz=zR(i);bx=0.6;bz=1.05;}else{bx=1.05;bz=0.56;mx=(g==='T')?xT(i):xF(i);mz=(g==='T')?-3.425:(g==='F'?-0.1:0.85);}
var m=box(bx,gh,bz,fmat(FAMS[fi][1]));m.position.set(mx,y,mz);m.userData={lab:lab,fam:FAMS[fi][0],hex:FAMS[fi][1]};root.add(m);goods.push(m);});
function pad(n){return (n<10?'0':'')+n;}var seen={};
SL.forEach(function(s){var g=s[0],i=s[1],k=g+i;if(seen[k])return;seen[k]=1;var code=(g==='F')?'C'+pad(i+1):(g==='B')?'C'+pad(i+half+1):(g==='T')?'T'+pad(i+1):'R'+pad(i+1);var x,z;if(g==='R'){x=7.4;z=zR(i);}else{x=(g==='T')?xT(i):xF(i);z=(g==='T')?-3.425:(g==='F'?-0.1:0.85);}label(code,x,ht+0.5,z);});
var rotY=0.74,rotX=0.42,auto=true,down=false,lx=0,ly=0,dist=22;var ray=new THREE.Raycaster(),mo=new THREE.Vector2();
function camf(){cam.position.x=dist*Math.sin(rotY)*Math.cos(rotX);cam.position.z=dist*Math.cos(rotY)*Math.cos(rotX);cam.position.y=dist*Math.sin(rotX)+1.3;cam.lookAt(0,1.8,0);}
el.addEventListener('pointerdown',function(e){down=true;auto=false;lx=e.clientX;ly=e.clientY;el.style.cursor='grabbing';tip.style.display='none';});
window.addEventListener('pointerup',function(){down=false;el.style.cursor='grab';});
el.addEventListener('pointermove',function(e){if(down){rotY-=(e.clientX-lx)*0.006;rotX+=(e.clientY-ly)*0.005;rotX=Math.max(0.1,Math.min(1.25,rotX));lx=e.clientX;ly=e.clientY;return;}
var rect=rn.domElement.getBoundingClientRect();mo.x=((e.clientX-rect.left)/rect.width)*2-1;mo.y=-((e.clientY-rect.top)/rect.height)*2+1;ray.setFromCamera(mo,cam);var h=ray.intersectObjects(goods,false);
if(h.length){var u=h[0].object.userData;tip.style.display='block';tip.style.left=(e.clientX-rect.left+12)+'px';tip.style.top=(e.clientY-rect.top+12)+'px';tip.innerHTML='<span style="display:inline-block;width:10px;height:10px;border-radius:2px;vertical-align:-1px;margin-right:6px;background:'+u.hex+'"></span><b>'+u.fam+'</b> - '+u.lab+'g';}else tip.style.display='none';});
el.addEventListener('pointerleave',function(){tip.style.display='none';});
window.addEventListener('resize',function(){W=el.clientWidth||900;rn.setSize(W,H);cam.aspect=W/H;cam.updateProjectionMatrix();});
function loop(){requestAnimationFrame(loop);if(auto)rotY+=0.0022;camf();rn.render(scene,cam);}loop();
document.getElementById('lg').innerHTML=FAMS.map(function(f){return '<span style="display:inline-flex;align-items:center;gap:5px"><span style="width:11px;height:11px;border-radius:3px;background:'+f[1]+'"></span>'+f[0]+'</span>';}).join('');
}
boot();
</script>"""
