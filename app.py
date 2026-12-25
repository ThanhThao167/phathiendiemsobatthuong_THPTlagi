"""Phát hiện bất thường trong dữ liệu điểm học sinh – Trường THPT La Gi."""
from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd
import streamlit as st

from modules import bieudo as bd
from modules.baocao import ban_do_mau, xuat_excel
from modules.docfile import LoiDocTep, cot_diem, doc_bang_diem, doc_danh_sach, gop_bang
from modules.phathien import (CAN_SUA, MUC_DO, NEN_KT, THEO_DOI, Nguong, chuan_bi, con_thieu, nhan_xet_lop, phat_hien,
                              so, theo_hoc_sinh, tinh_hinh_lop, vang_trong_bang)

TRUONG = "Trường THPT La Gi"
SO_GD = "Sở Giáo dục và Đào tạo Lâm Đồng"
TAC_GIA = ("Triệu Thị Kim Khoa", "Trương Ngọc Đan Thanh")
EMAIL = "khoatrieu0988@gmail.com"
TEN_DE_TAI = "Phát hiện bất thường trong dữ liệu điểm học sinh bằng Python"
MAU = Path(__file__).parent / "data_mau"
TEP_DEMO = "Mau_TinHoc_HK1.xlsx"
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
BIEU_TUONG = {CAN_SUA: "🔴", NEN_KT: "🟠", THEO_DOI: "🟡"}
NEN_O = {CAN_SUA: "#f8c4c4", NEN_KT: "#fbd8c6", THEO_DOI: "#fdebb9"}

st.set_page_config(page_title=f"Phát hiện điểm bất thường – {TRUONG}", page_icon="🔎", layout="wide")


def doc_co_nho(ham, data: bytes, ten: str):
    """Nhớ kết quả đọc tệp trong phiên của riêng giáo viên này (không dùng bộ nhớ chung của máy chủ)."""
    kho = st.session_state.setdefault("kho", {})
    khoa = (ham.__name__, ten, hashlib.sha256(data).hexdigest())
    if khoa not in kho:
        kho[khoa] = ham(data, ten)
    return kho[khoa]


def bat_demo(bat: bool):
    st.session_state.demo = bat


# ------------------------------------------------------------------ đầu trang
st.html(f"""
<div style="background:linear-gradient(100deg,#0e3d7e,#1757ac 60%,#2370cd);color:#fff;border-radius:14px;padding:20px 28px">
  <div style="font-size:15px;opacity:.9">{SO_GD}</div>
  <div style="font-size:21px;font-weight:700;margin-top:2px">{TRUONG.upper()}</div>
  <div style="font-size:30px;font-weight:700;line-height:1.25;margin:10px 0 8px">Phát hiện bất thường trong dữ liệu điểm học sinh</div>
  <div style="font-size:16px">Sáng kiến kinh nghiệm của cô <b>{TAC_GIA[0]}</b> và cô <b>{TAC_GIA[1]}</b> &nbsp;·&nbsp; Liên hệ:
    <a href="mailto:{EMAIL}" style="color:#fff">{EMAIL}</a></div>
</div>""")

# ------------------------------------------------------------------ tải bảng điểm
trai, phai = st.columns([3, 2], gap="medium")
with trai.container(border=True, height="stretch"):
    st.markdown("#### :material/upload_file: Tải bảng điểm của thầy cô lên")
    tep = st.file_uploader("Chọn tệp Excel bảng điểm, mỗi lớp một sheet. Có thể chọn nhiều tệp.", type=["xls", "xlsx", "csv"],
                           accept_multiple_files=True)
with phai.container(border=True, height="stretch"):
    st.markdown("#### Chưa có tệp?")
    st.download_button("Tải biểu mẫu", (MAU / "Bieu_mau_trong.xlsx").read_bytes(), "Bieu_mau_nhap_diem.xlsx", XLSX,
                       icon=":material/download:", width="stretch", on_click="ignore")
    st.button("Xem demo môn Tin học", on_click=bat_demo, args=(True,), icon=":material/play_arrow:", width="stretch")
    st.caption("Bảng điểm demo do máy sinh, không phải học sinh thật.")

bang, luu_y = [], []
for t in tep or []:
    try:
        b, l = doc_co_nho(doc_bang_diem, t.getvalue(), t.name)
        bang.append(b)
        luu_y += l
    except LoiDocTep as e:
        st.error(str(e), icon=":material/error:")
la_demo = not tep and st.session_state.get("demo", False)
if la_demo:
    bang.append(doc_co_nho(doc_bang_diem, (MAU / TEP_DEMO).read_bytes(), TEP_DEMO)[0])

CHAN = f"{TRUONG} · SKKN “{TEN_DE_TAI}” · Cô {TAC_GIA[0]} và cô {TAC_GIA[1]} · {EMAIL}"
if not bang:
    st.caption("Tệp chỉ được xử lý trong bộ nhớ của phiên làm việc, ứng dụng không lưu lại.")
    st.caption(CHAN)
    st.stop()

# ------------------------------------------------------------------ chuẩn bị dữ liệu
if la_demo:
    with st.container(horizontal=True, vertical_alignment="center"):
        st.markdown(":orange-badge[:material/science: Đang xem demo] Họ tên, mã và điểm do máy sinh, đã cài sẵn một số lỗi.")
        st.button("Thoát demo", on_click=bat_demo, args=(False,), icon=":material/close:")
for l in luu_y:
    st.caption(f":material/info: {l}")

df_that = gop_bang(bang)
if df_that.groupby(["Mon", "Lop"]).ngroups < df_that.groupby(["Tep", "Mon", "Lop"]).ngroups:
    st.warning("Có lớp xuất hiện trong nhiều tệp của cùng một môn. Kiểm tra lại, có thể một tệp bị tải lên hai lần.",
               icon=":material/content_copy:")
df_that = chuan_bi(df_that)

with st.expander("Tùy chọn thêm: ẩn họ tên, đối chiếu danh sách trường", icon=":material/tune:"):
    an_ten = st.toggle("Ẩn họ tên và mã học sinh khi trình chiếu", help="Báo cáo Excel tải về lúc này cũng được ẩn.")
    tep_ds = st.file_uploader("Danh sách học sinh toàn trường (các cột Lớp học, Mã học sinh, Họ và tên), dùng để tìm em sai mã, sai lớp",
                              type=["xls", "xlsx", "csv"])
    danh_sach = None
    if tep_ds:
        try:
            danh_sach = doc_co_nho(doc_danh_sach, tep_ds.getvalue(), tep_ds.name)
        except LoiDocTep as e:
            st.error(str(e), icon=":material/error:")

cac_mon = list(dict.fromkeys(df_that.Mon))
dau = df_that.iloc[0]
with st.container(horizontal=True, vertical_alignment="bottom", horizontal_alignment="distribute"):
    if len(cac_mon) > 1:
        mon = st.selectbox("Môn", cac_mon, width=240)
    else:
        mon = cac_mon[0]
        st.subheader(f"Môn {mon}" + (f" · Học kỳ {dau.HocKy}" if dau.HocKy else "") + (f" · {dau.NamHoc}" if dau.NamHoc else ""))
    cho_nut_tai = st.empty()
df_that = df_that[df_that.Mon == mon]
cac_lop = list(dict.fromkeys(df_that.Lop))

tab_lop, tab_chung = st.tabs([":material/person_search: Xem từng lớp", f":material/groups: Tổng hợp các lớp đang dạy ({len(cac_lop)})"])

# ------------------------------------------------------------------ 1. từng lớp
with tab_lop:
    a, b = st.columns([3, 2], gap="large")
    lop = a.segmented_control("Chọn lớp", cac_lop, default=cac_lop[0], required=True, wrap=True, key=f"lop_{mon}") or cac_lop[0]
    z = b.slider("Ngưỡng Z-score", 1.5, 4.0, 3.0, 0.5,
                 help="Điểm cách trung bình lớp quá số độ lệch chuẩn này thì được nhắc. Kéo sang trái để nhắc nhiều hơn.")
    b.caption("Kéo sang trái: nhắc nhiều hơn. Kéo sang phải: chỉ nhắc điểm rất khác lạ.")

# kiểm tra bằng dữ liệu thật rồi mới che tên và mã trước khi hiển thị, xuất báo cáo
ng = Nguong(z=z)
dh_mon = phat_hien(df_that, ng, danh_sach)
df_mon = df_that
if an_ten:
    che = {"HoTen": [f"HS {s:02d} – {l}" for s, l in zip(df_that.STT, df_that.Lop)],
           "MaHS": ["•••" + m[-3:] if m else "" for m in df_that.MaHS]}
    df_mon = df_that.assign(**che)
    for c in che:
        dh_mon[c] = dh_mon.idx.map(df_mon[c])
    dh_mon.loc[dh_mon.Cot == "Họ tên", "GiaiThich"] = "Họ tên không khớp với danh sách trường."
cots = [c for c in cot_diem(df_mon) if (df_mon[f"{c}__goc"] != "").any()]
cho_nut_tai.download_button("Tải báo cáo Excel", lambda: xuat_excel(df_mon, dh_mon, ng, TRUONG.upper()),
                            f"Bao_cao_diem_{mon.replace(' ', '_')}.xlsx", XLSX, icon=":material/download:", on_click="ignore")

with tab_lop:
    g = df_mon[df_mon.Lop == lop]
    dh = dh_mon[dh_mon.idx.isin(g.index)]
    hs, thieu = theo_hoc_sinh(dh), con_thieu(g, dh)

    k = st.columns(5)
    k[0].metric("Sĩ số", len(g), border=True)
    for cot, m in zip(k[1:4], MUC_DO):
        cot.metric(f"{BIEU_TUONG[m]} {m}", int((hs.MucDo == m).sum()), border=True,
                   help={CAN_SUA: "Sai quy tắc: điểm ngoài 0–10, gõ sai, ĐTB sai công thức.",
                         NEN_KT: "Thiếu điểm, điểm 0 hoặc điểm rất khác lạ.", THEO_DOI: "Điểm khác lạ ở mức nhẹ."}[m])
    k[4].metric("⬜ Còn thiếu điểm", len(thieu), border=True, help="Em chưa có điểm ở cột mà từ nửa lớp trở lên đã có.")

    if len(thieu):
        st.warning("**Còn thiếu điểm trong khi lớp đã có:**  \n" + "  \n".join(
            f"STT {r.STT} · {r.HoTen}: thiếu **{r.CotThieu}** (cả lớp đã có {r.LopDaCo})" for r in thieu.itertuples()),
            icon=":material/edit_off:")

    st.markdown(f"**Các vấn đề của lớp {lop}**")
    if hs.empty:
        st.success("Không có điểm nào cần xem lại với ngưỡng đang chọn.", icon=":material/check_circle:")
    else:
        lien = "\u00a0"  # khoảng trắng không ngắt dòng cho cột mức độ và họ tên
        st.table(pd.DataFrame({
            "Mức độ": [f"{BIEU_TUONG[m]} {m}".replace(" ", lien) for m in hs.MucDo], "STT": hs.STT,
            "Họ và tên": [t.replace(" ", lien) for t in hs.HoTen], "Vấn đề": hs.NoiDung, "Gợi ý": hs.GoiY}), hide_index=True)

    hinh = bd.diem_khac_la(g, dh, cots)
    if hinh:
        st.markdown("**Các điểm khác lạ của lớp**")
        st.caption("Cột màu là điểm cần xem lại, cột xám là mức để so sánh. Hai cột càng chênh nhau thì điểm càng khác lạ.")
        st.plotly_chart(hinh, config=bd.CAU_HINH, key="bd_khac_la")

    st.markdown("**Bảng điểm tô màu**")
    st.markdown(" ".join(f"{BIEU_TUONG[m]} {m} &nbsp;&nbsp;" for m in MUC_DO))
    mau = ban_do_mau(dh)
    ghi_chu = dh.groupby("idx").GiaiThich.agg(" ".join)
    hien = pd.DataFrame({"STT": g.STT, "Mã học sinh": g.MaHS, "Họ tên": g.HoTen})
    if not dh.Cot.eq("Mã HS").any():  # như biểu mẫu: ẩn cột mã, chỉ hiện khi có lỗi về mã
        hien = hien.drop(columns="Mã học sinh")
    for c in cots:
        hien[c] = [so(v) if pd.notna(v) else goc or ("thiếu" if (i, c) in mau else "")
                   for i, v, goc in zip(g.index, g[c], g[f"{c}__goc"])]
    hien["ĐTB"] = [so(v) if pd.notna(v) else "" for v in (g["DTB"].where(g["DTB"].notna(), g.DTB_tinh) if "DTB" in g else g.DTB_tinh)]
    hien["Ghi chú"] = [ghi_chu.get(i, "") for i in g.index]

    def to_mau(d):
        s = pd.DataFrame("", index=d.index, columns=d.columns)
        for (i, c), (m, _) in mau.items():
            if i in s.index and c in s.columns:
                s.loc[i, c] = f"background-color:{NEN_O[m]};color:#1f2937;font-weight:700"
        return s

    st.dataframe(hien.style.apply(to_mau, axis=None), hide_index=True, height="content",
                 column_config={"STT": st.column_config.NumberColumn(width=50), "Mã học sinh": st.column_config.TextColumn(width=110),
                                "Họ tên": st.column_config.TextColumn(width=200), "Ghi chú": st.column_config.TextColumn(width=620),
                                **{c: st.column_config.TextColumn(width=65, alignment="center") for c in [*cots, "ĐTB"]}})
    for x in nhan_xet_lop(g):
        st.caption(":material/info: " + x.split(": ", 1)[1])
    if danh_sach is not None:
        v = vang_trong_bang(df_that.loc[g.index], danh_sach)
        if len(v):
            st.warning(f"Có {len(v)} em trong danh sách trường nhưng không có trong bảng điểm lớp {lop}"
                       + ("." if an_ten else ": " + ", ".join(v.HoTen) + "."), icon=":material/person_search:")
        else:
            st.success(f"Bảng điểm lớp {lop} có đủ học sinh so với danh sách trường.", icon=":material/check_circle:")

# ------------------------------------------------------------------ 2. tổng hợp các lớp
with tab_chung:
    th = tinh_hinh_lop(df_mon, dh_mon)
    tb = th.set_index("Lop").TB
    if len(cac_lop) == 1:
        st.info("Bảng điểm chỉ có một lớp. Tải thêm các lớp khác để so sánh.", icon=":material/info:")
    elif tb.notna().any():
        st.markdown(f"Lớp **{tb.idxmax()}** có điểm trung bình cao nhất ({so(round(tb.max(), 1))}), lớp **{tb.idxmin()}** thấp nhất "
                    f"({so(round(tb.min(), 1))}), chênh nhau **{so(round(round(tb.max(), 1) - round(tb.min(), 1), 1))} điểm**.")

    st.markdown("**Điểm trung bình từng cột của mỗi lớp**")
    st.caption("Xanh: cao hơn trung bình chung của các lớp. Cam: thấp hơn. Màu càng đậm thì chênh càng nhiều.")
    cot_tb = [*cots, "DTB_tinh"]
    tb_lop = pd.DataFrame({c: df_mon[df_mon[c].between(0, 10)].groupby("Lop")[c].mean() for c in cot_tb}).reindex(cac_lop)
    chung = pd.Series({c: df_mon[c][df_mon[c].between(0, 10)].mean() for c in cot_tb})
    bang_tb = pd.concat([tb_lop, chung.to_frame("Các lớp").T]).rename(columns={"DTB_tinh": "ĐTB"})

    def mau_lech(d):
        s = pd.DataFrame("", index=d.index, columns=d.columns)
        for l in cac_lop:
            for c in d.columns:
                x = d.loc[l, c] - d.loc["Các lớp", c]
                if pd.notna(x) and abs(x) >= 0.1:
                    r = "37,125,224" if x > 0 else "244,114,48"
                    s.loc[l, c] = f"background-color:rgba({r},{min(0.12 + abs(x) * 0.3, 0.5):.2f});color:#1f2937"
        s.loc["Các lớp"] = "font-weight:700"
        return s

    st.dataframe(bang_tb.style.apply(mau_lech, axis=None).format(lambda v: "" if pd.isna(v) else f"{v:.1f}".replace(".", ",")),
                 height="content", column_config={"_index": st.column_config.TextColumn("Lớp")})

    st.markdown("**So sánh điểm trung bình giữa các lớp**")
    c3 = st.segmented_control("Cột điểm", ["ĐTB", *cots], default="ĐTB", required=True, key=f"tb_{mon}") or "ĐTB"
    st.plotly_chart(bd.tb_theo_lop(df_mon, "DTB_tinh" if c3 == "ĐTB" else c3, cac_lop), config=bd.CAU_HINH, key="bd_tb")

    st.markdown("**Tỉ lệ các mức kết quả theo ĐTB**")
    st.caption("Tốt từ 8,0 · Khá từ 6,5 · Đạt từ 5,0 · Chưa đạt dưới 5,0." + ("" if "CK" in cots else " ĐTB tạm tính khi chưa có điểm cuối kỳ."))
    st.plotly_chart(bd.xep_loai_lop(df_mon, cac_lop), config=bd.CAU_HINH, key="bd_xl")

    st.markdown("**Số em cần xem lại và còn thiếu điểm**")
    st.dataframe(
        th[["Lop", "SiSo", *MUC_DO, "Thieu", "GhiChuThieu"]], hide_index=True, height="content",
        column_config={
            "Lop": st.column_config.TextColumn("Lớp", width=70), "SiSo": st.column_config.NumberColumn("Sĩ số", width=70),
            **{m: st.column_config.NumberColumn(f"{BIEU_TUONG[m]} {m}", width=135 if m == NEN_KT else 110) for m in MUC_DO},
            "Thieu": st.column_config.NumberColumn("⬜ Thiếu điểm", width=125),
            "GhiChuThieu": st.column_config.TextColumn("Em còn thiếu điểm", width=480)})

st.caption("Điểm bất thường không có nghĩa là điểm sai; giáo viên là người đối chiếu và quyết định. "
           "Tệp chỉ được xử lý trong bộ nhớ của phiên làm việc, ứng dụng không lưu lại.")
st.caption(CHAN)
