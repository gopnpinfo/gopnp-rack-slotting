# -*- coding: utf-8 -*-
"""GoPNP 렉 자리배치 자동 업그레이드 (Streamlit UI)."""
import os
import streamlit as st
import streamlit.components.v1 as components
from slotting_core import load_sales, summarize, parse_rules, slotting, build_excel, elevation_html
from model3d import model3d_html

st.set_page_config(page_title="렉 자리배치 자동화", layout="wide")
LOGO = os.path.join(os.path.dirname(__file__), "logo_disp.png")

st.markdown("### 📦 GoPNP 렉 자리배치 자동 업그레이드")
st.caption("상/하반기 매출현황을 올리면 판매·중량 기준으로 렉 슬로팅을 새로 생성합니다. (지종 그룹 · 1단 우선 · 중량 안전)")

with st.sidebar:
    if os.path.exists(LOGO):
        st.image(LOGO, use_container_width=True)
    st.subheader("① 매출현황 업로드")
    up = st.file_uploader("매출현황 엑셀 (xlsx/xls)", type=["xlsx","xls"])
    period = st.text_input("기간 라벨", value="2503~2603")
    st.divider()
    st.subheader("② 렉 설정")
    sizes_txt = st.text_input("우선 규격 (쉼표)", value="788x1091,636x939")
    c1,c2,c3 = st.columns(3)
    cen = c1.number_input("중앙 열", 2, 60, 20)
    top = c2.number_input("상부 열", 0, 40, 10)
    rgt = c3.number_input("우측 열", 0, 40, 6)
    lv  = st.number_input("단수", 1, 12, 6)
    thr = st.number_input("중량 안전 기준(톤)", 1.0, 50.0, 8.0, step=1.0)
    st.divider()
    st.subheader("③ 규칙")
    st.caption("형식: 지종키워드,평량,평량 … (평량 생략 시 전체)")
    excl = st.text_area("제외 규칙", value="매직칼라,110\n스무드,350\n시카페이퍼,350\n매직패브릭(H-백색),350\n매직칼라(클래식블랙),250,300,350\n엠보코팅(피색),400", height=140)
    forced = st.text_area("강제 재고(전부 보관)", value="매직칼라,120\n시그니처\n화일지", height=90)
    spec = st.text_area("특정품목 완전제외", value="매직엠보(EW) #210,115\n페스티발(H-백색) #103,120\n매직쇼핑(오설록그린),140\n엠보코팅(H-백색)203G,120\n엠보코팅(피색)206G,220", height=120)

if up is None:
    st.info("왼쪽에서 **매출현황 엑셀**을 올려주세요.")
    st.stop()

try:
    df, sheet = load_sales(up)
except Exception as e:
    st.error(f"파일을 읽지 못했습니다: {e}")
    st.stop()

summ = summarize(df)
sizes = [s.strip() for s in sizes_txt.split(",") if s.strip()]
cfg = {"중앙":int(cen),"상부":int(top),"우측":int(rgt),"단수":int(lv),"중량기준":float(thr)}
out, unst, famorder, kpi = slotting(summ, sizes, parse_rules(excl), parse_rules(forced), parse_rules(spec), cfg)

st.success(f"'{sheet}' 시트 {len(df):,}건 분석 완료 · 규격 {'/'.join(sizes)}")
m = st.columns(6)
m[0].metric("정원", kpi["정원"]); m[1].metric("보관", kpi["보관"]); m[2].metric("미보관", kpi["미보관"])
m[3].metric("1단 중량%", f'{kpi["1단중량%"]}%'); m[4].metric("골든존 작업%", f'{kpi["골든존작업%"]}%')
m[5].metric("위험배치", kpi["위험배치"])

st.download_button("📥 자리배치 엑셀 다운로드 (배치·라벨·매출·미보관)",
    data=build_excel(out, unst, summ, famorder, period),
    file_name=f"렉자리배치_{period}.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

tab1, tab5, tab2, tab3, tab4 = st.tabs(["🗺️ 배치 단면도","🧊 3D 입체 모형","📋 배치(지종별)","🧾 매출요약","🚫 미보관제품"])
with tab1:
    components.html(elevation_html(out, famorder, cfg), height=560, scrolling=True)
with tab5:
    st.caption("드래그로 회전 · 마우스를 올리면 지종·평량 · 열 상단 라벨 = 슬롯 열코드(C 중앙·T 상부·R 우측)")
    components.html(model3d_html(out, famorder, cfg), height=620, scrolling=False)
with tab2:
    st.dataframe(out[["슬롯","구역","단","지종계열","지종","평량","규격","건수","중량","비고"]], use_container_width=True, height=560)
with tab3:
    st.dataframe(summ, use_container_width=True, height=560)
with tab4:
    st.caption("사유: 제외 규칙 / 특정품목 제외 / 미적재(정원초과·저빈도)")
    st.dataframe(unst[["규격","지종","평량","건수","수량","중량","사유"]], use_container_width=True, height=560)
