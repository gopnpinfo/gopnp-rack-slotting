# -*- coding: utf-8 -*-
"""렉 슬로팅 핵심 로직 (UI 비의존, 테스트 가능)."""
import io, re, json
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

PALETTE = ["#85B7EB","#AFA9EC","#5DCAA5","#F0997B","#EF9F27","#ED93B1","#97C459","#B4B2A9",
           "#378ADD","#7F77DD","#1D9E75","#D85A30","#BA7517","#D4537E","#639922","#888780",
           "#E24B4A","#F09595","#C0DD97","#9FE1CB"]
KEYS = {"지종":["지종","품명","제품"], "평량":["평량"], "가로":["가로"], "세로":["세로"],
        "수량":["수량"], "중량":["중량"]}

def load_sales(file):
    xl = pd.ExcelFile(file)
    best, bestn = None, -1
    for s in xl.sheet_names:
        d = pd.read_excel(xl, sheet_name=s, header=None, nrows=5)
        if len(d) > bestn: best, bestn = s, len(d)
    raw = pd.read_excel(xl, sheet_name=best, header=None)
    hdr = None
    for i in range(min(3, len(raw))):
        row = raw.iloc[i].astype(str).tolist()
        if any("지종" in c for c in row) and any("평량" in c for c in row):
            hdr = i; break
    if hdr is not None:
        df = pd.read_excel(xl, sheet_name=best, header=hdr)
        df.columns = [str(c).strip() for c in df.columns]
        def find(cands):
            for c in df.columns:
                if any(k in c for k in cands): return c
            return None
        cmap = {k: find(v) for k, v in KEYS.items()}
        df = df.rename(columns={cmap[k]: k for k in KEYS if cmap[k]})
    else:
        df = pd.read_excel(xl, sheet_name=best, header=None)
        pos = {"지종":4,"평량":5,"가로":6,"세로":7,"수량":8,"중량":9}
        df = df.rename(columns={pos[k]: k for k in pos})
    for c in ["평량","가로","세로","수량","중량"]:
        if c in df.columns: df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.dropna(subset=["가로","세로","평량"])
    df["지종"] = df["지종"].astype(str).str.strip()
    df["규격"] = df.apply(lambda r: f"{int(min(r['가로'],r['세로']))}x{int(max(r['가로'],r['세로']))}", axis=1)
    return df, best

def summarize(df):
    g = df.groupby(["규격","지종","평량"]).agg(건수=("수량","size"), 수량=("수량","sum"), 중량=("중량","sum")).reset_index()
    g["평량"] = g["평량"].astype(int)
    return g.sort_values("건수", ascending=False)

def parse_rules(text):
    rules = []
    for ln in text.splitlines():
        ln = ln.strip()
        if not ln: continue
        parts = [p.strip() for p in ln.split(",")]
        pys = set(int(x) for x in parts[1:] if x.isdigit())
        rules.append((parts[0], pys))
    return rules

def match(rules, jong, py):
    for kw, pys in rules:
        if kw in jong and (not pys or py in pys): return True
    return False

def fam_of(j): return j.split("(")[0].split("#")[0].strip()
def color_of(j):
    m = re.findall(r"\(([^)]*)\)", j); return m[-1] if m else ""

def slotting(summ, sizes, excl_rules, forced_rules, specific_excl, cfg):
    cen, top, rgt, levels = cfg["중앙"], cfg["상부"], cfg["우측"], cfg["단수"]
    total = (cen + top + rgt) * levels
    pri = summ[summ["규격"].isin(sizes)].copy()
    def is_forced(j, p): return match(forced_rules, j, p)
    def is_excl(j, p):
        if is_forced(j, p): return False
        if match(specific_excl, j, p): return True
        return match(excl_rules, j, p)
    pri["forced"] = pri.apply(lambda r: is_forced(r["지종"], int(r["평량"])), axis=1)
    pri["excl"]   = pri.apply(lambda r: is_excl(r["지종"], int(r["평량"])), axis=1)
    pool = pri[~pri["excl"]].copy()
    pool["score"] = pool["건수"]/max(pool["건수"].max(),1) + pool["중량"]/max(pool["중량"].max(),1)
    forced = pool[pool["forced"]].sort_values("score", ascending=False)
    rest   = pool[~pool["forced"]].sort_values("score", ascending=False)
    sel = pd.concat([forced, rest]).head(total).copy()
    sel["fam"] = sel["지종"].map(fam_of)
    fs = sel.groupby("fam").agg(c=("건수","sum"), w=("중량","sum"))
    fs["s"] = fs["c"]/max(fs["c"].max(),1) + fs["w"]/max(fs["w"].max(),1)
    famorder = fs.sort_values("s", ascending=False).index.tolist()
    def colinfo(cg):
        if cg < cen: return ("중앙","C",cg+1)
        if cg < cen+top: return ("상부","T",cg-cen+1)
        return ("우측","R",cg-cen-top+1)
    slots = []
    for cg in range(cen+top+rgt):
        z,cc,ln = colinfo(cg)
        for lv in range(1, levels+1):
            slots.append({"z":z,"열":f"{cc}{ln:02d}","단":lv,"cg":cg})
    rows, ptr = [], 0
    for f in famorder:
        it = sel[sel["fam"]==f].copy()
        it["sc"] = it["건수"]/max(it["건수"].max(),1) + it["중량"]/max(it["중량"].max(),1)
        it = it.sort_values("sc", ascending=False).reset_index(drop=True)
        chunk = sorted(slots[ptr:ptr+len(it)], key=lambda x:(x["단"], x["cg"])); ptr += len(it)
        for k,(_,r) in enumerate(it.iterrows()):
            sl = chunk[k]
            rows.append({"슬롯":f"{sl['열']}-{sl['단']}단","구역":sl["z"],"열":sl["열"],"단":sl["단"],
                         "지종계열":f,"지종":r["지종"],"색상":color_of(r["지종"]),"평량":int(r["평량"]),
                         "규격":r["규격"],"건수":int(r["건수"]),"중량":round(float(r["중량"]),2),"비고":""})
    out = pd.DataFrame(rows)
    thr = cfg["중량기준"]
    for zone in out["구역"].unique():
        hv = out[(out["구역"]==zone)&(out["중량"]>=thr)&(out["단"]>=4)].sort_values("중량", ascending=False)
        for hi in hv.index:
            w = out.at[hi,"중량"]
            cand = out[(out["구역"]==zone)&(out["단"]<=2)&(out["중량"]<w-3)].sort_values("중량")
            if not len(cand): continue
            li = cand.index[0]
            for c in ["슬롯","열","단"]: out.at[hi,c], out.at[li,c] = out.at[li,c], out.at[hi,c]
            out.at[hi,"비고"]="중량 안전↓"; out.at[li,"비고"]="↑교환"
    storedset = set((r["지종"], int(r["평량"]), r["규격"]) for _,r in out.iterrows())
    def reason(j,p):
        if match(specific_excl,j,p): return "특정품목 제외"
        if match(forced_rules,j,p): return "미적재(정원초과)"
        if match(excl_rules,j,p): return "제외 규칙"
        return "미적재(저빈도)"
    pri["보관"] = pri.apply(lambda r:(r["지종"],int(r["평량"]),r["규격"]) in storedset, axis=1)
    unst = pri[~pri["보관"]].copy()
    unst["사유"] = unst.apply(lambda r: reason(r["지종"], int(r["평량"])), axis=1)
    unst = unst.sort_values("건수", ascending=False)
    kpi = {"정원":total, "보관":len(out), "미보관":len(unst),
        "1단중량%":round(out[out["단"]==1]["중량"].sum()/max(out["중량"].sum(),1e-9)*100,1),
        "골든존작업%":round(out[out["단"].isin([1,2,3])]["건수"].sum()/max(out["건수"].sum(),1)*100,1),
        "위험배치":int(len(out[(out["중량"]>=thr)&(out["단"]>=4)])), "지종계열수":len(famorder)}
    return out, unst, famorder, kpi

def build_excel(out, unst, summ, famorder, period):
    wb = Workbook(); thin = Side(style="thin", color="BBBBBB"); bd = Border(thin,thin,thin,thin)
    def hs(ws, n, f="374151"):
        for j in range(1,n+1):
            c=ws.cell(1,j); c.font=Font(bold=True,color="FFFFFF"); c.fill=PatternFill("solid",fgColor=f); c.alignment=Alignment(horizontal="center"); c.border=bd
    pal=["FDECE7","EAF3DE","E6F1FB","FAEEDA","F1EFE8","FBEAF0","E1F5EE","EEEDFE","FCEBEB","FAF0DA"]
    fc={f:pal[i%len(pal)] for i,f in enumerate(famorder)}
    ws=wb.active; ws.title="배치(지종별)"
    ws.append(["슬롯","구역","열","단","지종계열","지종","색상","평량","규격","건수","중량(톤)","비고"])
    for _,r in out.sort_values(["구역","열","단"]).iterrows():
        ws.append([r["슬롯"],r["구역"],r["열"],r["단"],r["지종계열"],r["지종"],r["색상"],r["평량"],r["규격"],r["건수"],r["중량"],r["비고"]])
    hs(ws,12)
    for i in range(2,ws.max_row+1):
        fm=ws.cell(i,5).value
        if fm in fc: ws.cell(i,5).fill=PatternFill("solid",fgColor=fc[fm])
        b=(ws.cell(i,4).value==1)
        for j in range(1,13): ws.cell(i,j).border=bd; ws.cell(i,j).font=Font(bold=b)
    for j,w in enumerate([11,7,7,5,14,22,10,7,11,7,9,12],1): ws.column_dimensions[get_column_letter(j)].width=w
    ws.freeze_panes="A2"
    wl=wb.create_sheet("라벨출력"); big=Side(style="medium",color="555555")
    labels=out.sort_values(["구역","열","단"]).reset_index(drop=True); pc,cw=3,4
    for c in range(1,pc*(cw+1)+1): wl.column_dimensions[get_column_letter(c)].width=[13,20,9,9,3][(c-1)%(cw+1)]
    for idx,r in labels.iterrows():
        col=idx%pc; row=idx//pc; bc=1+col*(cw+1); br=1+row*5
        def setm(rr,c1,c2,val,sz=11,b=False,cl="000000"):
            wl.merge_cells(start_row=rr,start_column=c1,end_row=rr,end_column=c2)
            cell=wl.cell(rr,c1,val); cell.alignment=Alignment(horizontal="center",vertical="center"); cell.font=Font(size=sz,bold=b,color=cl)
        setm(br,bc,bc+cw-1,r["슬롯"],16,True); setm(br+1,bc,bc+cw-1,r["지종"],11)
        setm(br+2,bc,bc+cw-1,(f"색상: {r['색상']}" if r["색상"] else ""),10,cl="666666")
        setm(br+3,bc,bc+1,f"평량 {int(r['평량'])}g",10); setm(br+3,bc+2,bc+cw-1,str(r["규격"]),10)
        for rr in range(br,br+4):
            for cc in range(bc,bc+cw):
                wl.cell(rr,cc).border=Border(left=big if cc==bc else thin,right=big if cc==bc+cw-1 else thin,top=big if rr==br else thin,bottom=big if rr==br+3 else thin)
        for k2,hh in enumerate([24,18,15,16]): wl.row_dimensions[br+k2].height=hh
    wl.page_setup.orientation="landscape"; wl.page_setup.fitToWidth=1
    ws=wb.create_sheet(f"{period}매출"); ws.append(["규격","지종","평량","건수","수량","중량(톤)"])
    for _,r in summ.iterrows(): ws.append([r["규격"],r["지종"],int(r["평량"]),int(r["건수"]),round(float(r["수량"]),1),round(float(r["중량"]),2)])
    hs(ws,6)
    for i in range(2,ws.max_row+1):
        for j in range(1,7): ws.cell(i,j).border=bd
    for j,w in enumerate([12,24,7,8,9,10],1): ws.column_dimensions[get_column_letter(j)].width=w
    ws.freeze_panes="A2"
    ws=wb.create_sheet("미보관제품"); ws.append(["규격","지종","평량","건수","수량","중량(톤)","사유"])
    for _,r in unst.iterrows(): ws.append([r["규격"],r["지종"],int(r["평량"]),int(r["건수"]),round(float(r["수량"]),1),round(float(r["중량"]),2),r["사유"]])
    hs(ws,7,"791F1F")
    for i in range(2,ws.max_row+1):
        for j in range(1,8): ws.cell(i,j).border=bd
    for j,w in enumerate([12,24,7,8,9,10,16],1): ws.column_dimensions[get_column_letter(j)].width=w
    ws.freeze_panes="A2"
    buf=io.BytesIO(); wb.save(buf); return buf.getvalue()

def elevation_html(out, famorder, cfg):
    fmap={f:i for i,f in enumerate(famorder)}
    fams=[[f, PALETTE[i%len(PALETTE)]] for i,f in enumerate(famorder)]
    cen=cfg["중앙"]; half=cen//2
    def gi(z, col):
        n=int(col[1:])
        if z=="중앙": return ("F",n-1) if n<=half else ("B", n-half-1)
        if z=="상부": return ("T",n-1)
        return ("R",n-1)
    sl=[]
    for _,r in out.iterrows():
        g,i=gi(r["구역"], r["열"]); sl.append([g,i,int(r["단"]),fmap[r["지종계열"]]])
    data=json.dumps({"FAMS":fams,"SL":sl,"cen":cen,"top":cfg["상부"],"rgt":cfg["우측"],"lv":cfg["단수"]}, ensure_ascii=False)
    return _EHTML.replace("__DATA__", data)

_EHTML = """<div id="e"></div><div id="lg" style="display:flex;flex-wrap:wrap;gap:6px 12px;padding-top:10px;font-size:12px;color:#bbb;font-family:sans-serif"></div>
<script>var D=__DATA__;(function(){var F=D.FAMS,SL=D.SL,cen=D.cen,top=D.top,rgt=D.rgt,LV=D.lv,half=Math.floor(cen/2);
var map={};SL.forEach(function(s){map[s[0]+'_'+s[1]+'_'+s[2]]=s[3];});
var racks=[{t:'중앙',cols:cen,f:function(c){return c<half?['F',c]:['B',c-half];}},{t:'상부',cols:top,f:function(c){return['T',c];}},{t:'우측',cols:rgt,f:function(c){return['R',c];}}];
var cw=24,ch=15,pad=44,gy=38,y=20,W=pad+cen*cw+12,p=[];
racks.forEach(function(rk){if(rk.cols<=0)return;p.push('<text x="'+pad+'" y="'+(y-6)+'" style="font-size:13px;font-weight:600;fill:#ddd">'+rk.t+' ('+rk.cols+'열)</text>');
for(var lv=LV;lv>=1;lv--){var yy=y+(LV-lv)*ch;p.push('<text x="'+(pad-7)+'" y="'+(yy+ch-3)+'" text-anchor="end" style="font-size:10px;fill:#999">'+lv+'</text>');
for(var c=0;c<rk.cols;c++){var gg=rk.f(c),fi=map[gg[0]+'_'+gg[1]+'_'+lv],x=pad+c*cw;
if(fi==null)p.push('<rect x="'+x+'" y="'+yy+'" width="'+(cw-1.5)+'" height="'+(ch-1.5)+'" fill="none" stroke="#555" stroke-width="0.5" stroke-dasharray="2 2"/>');
else p.push('<rect x="'+x+'" y="'+yy+'" width="'+(cw-1.5)+'" height="'+(ch-1.5)+'" fill="'+F[fi][1]+'" stroke="rgba(255,255,255,0.35)" stroke-width="0.5"/>');}}
var sp={};for(var c=0;c<rk.cols;c++){var gg=rk.f(c),fi=null;for(var l=1;l<=LV;l++){var v=map[gg[0]+'_'+gg[1]+'_'+l];if(v!=null){fi=v;break;}}if(fi==null)continue;if(sp[fi]==null)sp[fi]=[c,c];else sp[fi][1]=c;}
Object.keys(sp).forEach(function(k){var s=sp[k];if(s[1]-s[0]>=2){var cx=pad+((s[0]+s[1])/2+0.5)*cw;p.push('<text x="'+cx+'" y="'+(y+LV*ch+12)+'" text-anchor="middle" style="font-size:10px;fill:#bbb">'+F[k][0]+'</text>');}});
y+=LV*ch+gy;});
document.getElementById('e').innerHTML='<svg width="100%" viewBox="0 0 '+W+' '+y+'">'+p.join('')+'</svg>';
var cnt={};SL.forEach(function(s){cnt[s[3]]=(cnt[s[3]]||0)+1;});
document.getElementById('lg').innerHTML=F.map(function(f,i){return '<span style="display:inline-flex;align-items:center;gap:5px"><span style="width:11px;height:11px;border-radius:3px;background:'+f[1]+'"></span>'+f[0]+' ('+(cnt[i]||0)+')</span>';}).join('');
})();</script>"""
