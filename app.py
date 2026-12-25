"""Phát hiện bất thường trong dữ liệu điểm học sinh – Trường THPT La Gi."""
from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd
import streamlit as st

from modules import bieudo as bd
from modules.baocao import ban_do_mau, xuat_excel
from modules.docfile import LoiDocTep, cot_diem, doc_bang_diem, doc_danh_sach, gop_bang
from modules.phathien import (CAN_SUA, MUC_DO, NEN_KT, NHOM_A, THEO_DOI, Nguong, chuan_bi, con_thieu, nhan_xet_lop,
                              phat_hien, so, theo_hoc_sinh, tinh_hinh_lop, vang_trong_bang, xep_muc)

TRUONG = "Trường THPT La Gi"
SO_GD = "Sở Giáo dục và Đào tạo Lâm Đồng"
TAC_GIA = "Triệu Thị Kim Khoa"
EMAIL = "khoatrieu0988@gmail.com"
TEN_DE_TAI = "Phát hiện bất thường trong dữ liệu điểm học sinh bằng Python"
MAU = Path(__file__).parent / "data_mau"
TEP_MAU = {"Tin học": "Mau_TinHoc_HK1.xlsx", "Toán": "Mau_Toan_HK1.xlsx",
           "Ngữ văn": "Mau_NguVan_HK1.xlsx", "Tiếng Anh": "Mau_TiengAnh_HK1.xlsx"}
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
BO_NGUONG = {"Ít": Nguong(3.5, 4.0, 3.5), "Vừa": Nguong(), "Nhiều": Nguong(2.5, 2.5, 2.0)}
BIEU_TUONG = {CAN_SUA: "🔴", NEN_KT: "🟠", THEO_DOI: "🟡"}
NEN_O = {CAN_SUA: "#f8c4c4", NEN_KT: "#fbd8c6", THEO_DOI: "#fdebb9"}

st.set_page_config(page_title=f"Phát hiện điểm bất thường – {TRUONG}", page_icon="🔎", layout="wide", initial_sidebar_state=350)


# ------------------------------------------------------------------ dữ liệu
def doc_co_nho(ham, data: bytes, ten: str):
    """Nhớ kết quả đọc tệp trong phiên của riêng giáo viên này (không dùng bộ nhớ chung của máy chủ)."""
    kho = st.session_state.setdefault("kho", {})
    khoa = (ham.__name__, ten, hashlib.sha256(data).hexdigest())
    if khoa not in kho:
        kho[khoa] = ham(data, ten)
    return kho[khoa]


def bam_xem_mau(mon: str):
    st.session_state.mau = mon


# ------------------------------------------------------------------ đầu trang
st.html(f"""
<div style="background:linear-gradient(100deg,#0e3d7e,#1757ac 60%,#2370cd);color:#fff;border-radius:14px;padding:22px 28px">
  <div style="font-size:15px;opacity:.9">{SO_GD}</div>
  <div style="font-size:21px;font-weight:700;margin-top:2px">{TRUONG.upper()}</div>
  <div style="font-size:31px;font-weight:700;line-height:1.25;margin:12px 0 10px">Phát hiện bất thường trong dữ liệu điểm học sinh</div>
  <div style="font-size:16px">Sáng kiến kinh nghiệm của cô <b>{TAC_GIA}</b> &nbsp;·&nbsp; Liên hệ:
    <a href="mailto:{EMAIL}" style="color:#fff">{EMAIL}</a></div>
</div>""")

# ------------------------------------------------------------------ thanh bên
with st.sidebar:
    st.subheader("1. Tải bảng điểm")
    tep = st.file_uploader("Bảng điểm môn học (.xls, .xlsx, .csv)", type=["xls", "xlsx", "csv"], accept_multiple_files=True,
                           help="Tải đúng tệp biểu mẫu nhập điểm của trường. Mỗi lớp một sheet; có thể chọn nhiều tệp cùng lúc.")
    st.subheader("2. Chọn mức nhắc")
    muc = st.segmented_control("Số lượng cảnh báo", [*BO_NGUONG, "Tự chỉnh"], default="Vừa",
                               help="Lỗi dữ liệu luôn được báo đủ. Lựa chọn này chỉ ảnh hưởng đến các điểm khác lạ.") or "Vừa"
    if muc == "Tự chỉnh":
        ng = Nguong(
            z=st.slider("Lệch so với lớp (Z-score)", 1.5, 4.0, 3.0, 0.1, help="Số độ lệch chuẩn so với trung bình lớp."),
            lech=st.slider("Lệch so với các điểm còn lại của em", 1.5, 6.0, 3.0, 0.5),
            tx_dk=st.slider("Chênh giữa thường xuyên và định kỳ", 1.0, 6.0, 2.5, 0.5),
        )
    else:
        ng = BO_NGUONG[muc]
    st.subheader("3. Đối chiếu danh sách (không bắt buộc)")
    tep_ds = st.file_uploader("Danh sách học sinh toàn trường", type=["xls", "xlsx", "csv"],
                              help="Tệp có các cột Lớp học, Mã học sinh, Họ và tên. Dùng để phát hiện sai mã, sai lớp, nhập lệch dòng.")
    an_ten = st.toggle("Ẩn họ tên và mã khi trình chiếu", help="Thay họ tên bằng số thứ tự, chỉ giữ 3 số cuối của mã. Báo cáo Excel tải về lúc này cũng được ẩn.")
    st.caption("Tệp chỉ được xử lý trong bộ nhớ của phiên làm việc, ứng dụng không lưu lại. Đóng trang là dữ liệu bị xóa.")

# ------------------------------------------------------------------ nạp dữ liệu
bang, luu_y, dang_mau = [], [], None
for t in tep or []:
    try:
        b, l = doc_co_nho(doc_bang_diem, t.getvalue(), t.name)
        bang.append(b)
        luu_y += l
    except LoiDocTep as e:
        st.error(str(e), icon=":material/error:")
if not tep and st.session_state.get("mau"):
    dang_mau = st.session_state.mau
    bang.append(doc_co_nho(doc_bang_diem, (MAU / TEP_MAU[dang_mau]).read_bytes(), TEP_MAU[dang_mau])[0])


def phan_huong_dan():
    st.subheader("Cách dùng")
    c = st.columns(3)
    for cot, tieu_de, nd in zip(c, ["1. Tải tệp", "2. Xem kết quả", "3. Đối chiếu và tải báo cáo"], [
        "Chọn tệp bảng điểm đang dùng ở thanh bên trái, mỗi lớp là một sheet. Chỉ cần có họ tên và các cột điểm; cột mã học sinh có hay không đều được.",
        "Ứng dụng xếp các em cần xem trước lên đầu, tô màu ô điểm và ghi lý do bằng lời.",
        "So với bài kiểm tra, sửa điểm trong tệp gốc nếu cần. Tải báo cáo Excel để lưu hoặc gửi tổ chuyên môn.",
    ]):
        with cot.container(border=True, height="stretch"):
            st.markdown(f"**{tieu_de}**")
            st.write(nd)
    st.subheader("Ứng dụng kiểm tra những gì?")
    st.markdown(f"""
| Mức | Ý nghĩa | Ví dụ |
|---|---|---|
| {BIEU_TUONG[CAN_SUA]} **{CAN_SUA}** | Sai quy tắc, chắc chắn phải xem lại | Điểm 75 thay vì 7,5; ô có chữ; ĐTB tính sai; trùng mã học sinh |
| {BIEU_TUONG[NEN_KT]} **{NEN_KT}** | Thiếu dữ liệu hoặc điểm rất khác lạ | Còn trống điểm GK; điểm 0; ba cột 9–10 nhưng một cột 4 |
| {BIEU_TUONG[THEO_DOI]} **{THEO_DOI}** | Khác lạ ở mức nhẹ | Một điểm thấp hơn các điểm còn lại của em khoảng 3 điểm |
""")
    st.markdown(f"""
**Các ngưỡng đang dùng:** lệch trung bình lớp quá {so(ng.z)} độ lệch chuẩn (Z-score) và ít nhất {so(ng.lech_toi_thieu)} điểm;
một cột lệch từ {so(ng.lech)} điểm so với các cột còn lại của chính em; trung bình thường xuyên và định kỳ chênh từ {so(ng.tx_dk)} điểm.
ĐTB được tính lại theo công thức (tổng TX + 2 × GK + 3 × CK) ÷ (số cột TX + 5); cột chưa có điểm thì chưa tính.""")
    st.info("Điểm bất thường không có nghĩa là điểm sai. Kết quả chỉ giúp giáo viên biết nên xem lại ở đâu; "
            "quyết định cuối cùng thuộc về giáo viên bộ môn.", icon=":material/info:")


if not bang:
    if tep:
        st.stop()
    st.write("")
    with st.container(border=True):
        st.markdown("#### Chưa có bảng điểm. Hãy tải tệp ở thanh bên trái, hoặc xem thử với dữ liệu mô phỏng:")
        with st.container(horizontal=True):
            for mon in TEP_MAU:
                st.button(f"Xem thử môn {mon}", key=f"mau_{mon}", on_click=bam_xem_mau, args=(mon,), icon=":material/play_arrow:",
                          type="primary" if mon == "Tin học" else "secondary")
            st.download_button("Tải biểu mẫu trống", (MAU / "Bieu_mau_trong.xlsx").read_bytes(), "Bieu_mau_nhap_diem.xlsx", XLSX,
                               icon=":material/download:")
        st.caption("Dữ liệu mô phỏng có họ tên, mã học sinh và điểm do máy sinh, đã cài sẵn một số lỗi để minh họa.")
    phan_huong_dan()
    st.stop()

# ------------------------------------------------------------------ phân tích
danh_sach = None
if tep_ds:
    try:
        danh_sach = doc_co_nho(doc_danh_sach, tep_ds.getvalue(), tep_ds.name)
    except LoiDocTep as e:
        st.error(str(e), icon=":material/error:")

df_goc = gop_bang(bang)
if len(df_goc.groupby(["Mon", "Lop"])) < df_goc.groupby(["Tep", "Mon", "Lop"]).ngroups:
    st.warning("Có lớp xuất hiện trong nhiều tệp của cùng một môn. Kiểm tra lại, có thể một tệp bị tải lên hai lần.",
               icon=":material/content_copy:")
df_that = chuan_bi(df_goc)
dh_all = phat_hien(df_that, ng, danh_sach)
df_all = df_that
if an_ten:  # kiểm tra bằng dữ liệu thật rồi mới che tên và mã trước khi hiển thị, xuất báo cáo
    che = {"HoTen": [f"HS {s:02d} – {l}" for s, l in zip(df_that.STT, df_that.Lop)], "MaHS": ["•••" + m[-3:] if m else "" for m in df_that.MaHS]}
    df_all = df_that.assign(**che)
    for c in che:
        dh_all[c] = dh_all.idx.map(df_all[c])
    dh_all.loc[dh_all.Cot == "Họ tên", "GiaiThich"] = "Họ tên không khớp với danh sách trường."

cac_mon = list(dict.fromkeys(df_all.Mon))
with st.container(horizontal=True, vertical_alignment="bottom"):
    mon = st.selectbox("Môn", cac_mon, width=220) if len(cac_mon) > 1 else cac_mon[0]
    lop_mon = list(dict.fromkeys(df_all.Lop[df_all.Mon == mon]))
    chon_lop = st.pills("Lớp (không chọn là xem tất cả)", lop_mon, selection_mode="multi", key=f"lop_{mon}") or lop_mon

df = df_all[(df_all.Mon == mon) & df_all.Lop.isin(chon_lop)]
dh = dh_all[dh_all.idx.isin(df.index)]
hs, thieu = theo_hoc_sinh(dh), con_thieu(df, dh)
cots = [c for c in cot_diem(df) if (df[f"{c}__goc"] != "").any()]
cac_lop = [l for l in lop_mon if l in chon_lop]
dau = df.iloc[0]

if dang_mau:
    with st.container(horizontal=True, vertical_alignment="center"):
        st.markdown(":orange-badge[:material/science: Dữ liệu mô phỏng] Họ tên, mã và điểm do máy sinh, đã cài sẵn lỗi để minh họa.")
        st.button("Thoát xem thử", on_click=bam_xem_mau, args=(None,), icon=":material/close:")
for l in luu_y:
    st.caption(f":material/info: {l}")

# ------------------------------------------------------------------ tóm tắt
n_muc = {m: int((hs.MucDo == m).sum()) for m in MUC_DO}
st.subheader(f"Môn {mon}" + (f" · Học kỳ {dau.HocKy}" if dau.HocKy else "") + (f" · {dau.NamHoc}" if dau.NamHoc else ""))
k = st.columns(5)
k[0].metric("Học sinh đã kiểm tra", len(df), border=True)
for cot, m in zip(k[1:4], MUC_DO):
    cot.metric(f"{BIEU_TUONG[m]} {m}", n_muc[m], border=True, help="Số học sinh, tính theo dấu hiệu nặng nhất của mỗi em.")
k[4].metric("⬜ Còn thiếu điểm", len(thieu), border=True, help="Số em còn trống ở cột mà từ nửa lớp trở lên đã có điểm. Các em này cũng được tính trong ba mức bên cạnh.")

if hs.empty:
    st.success("Không tìm thấy điểm nào cần xem lại với mức nhắc đang chọn.", icon=":material/check_circle:")
else:
    nhieu = hs.Lop.value_counts()
    cau = f"Có **{len(hs)}/{len(df)} học sinh** cần xem lại"
    if len(cac_lop) > 1:
        cau += f", nhiều nhất ở lớp **{nhieu.index[0]}** ({nhieu.iloc[0]} em)"
    loai_nhieu = dh.Loai.value_counts()
    cau += f". Dấu hiệu gặp nhiều nhất: **{loai_nhieu.index[0].lower()}** ({loai_nhieu.iloc[0]} lần)."
    if n_muc[CAN_SUA]:
        cau += f" Nên xử lý trước {n_muc[CAN_SUA]} em ở mức **{CAN_SUA}** vì đây là lỗi dữ liệu."
    st.markdown(cau)

st.markdown("**Tình hình từng lớp**")
th = tinh_hinh_lop(df, dh)
cao = max(1, int(th.SiSo.max()))
st.dataframe(
    th[["Lop", "SiSo", "TB", "CanXem", *MUC_DO, "Thieu", "GhiChuThieu"]], hide_index=True, height=38 + 36 * len(th),
    column_config={
        "Lop": st.column_config.TextColumn("Lớp", width=60), "SiSo": st.column_config.NumberColumn("Sĩ số", width=60),
        "TB": st.column_config.NumberColumn("TB lớp", format="%.1f", width=65),
        "CanXem": st.column_config.ProgressColumn("Cần xem lại", format="%d em", min_value=0, max_value=cao, width=115),
        **{m: st.column_config.NumberColumn(f"{BIEU_TUONG[m]} {m}", width=135 if m == NEN_KT else 105) for m in MUC_DO},
        "Thieu": st.column_config.NumberColumn("⬜ Thiếu điểm", width=125),
        "GhiChuThieu": st.column_config.TextColumn("Em còn thiếu điểm", width=380)})

tab_ds, tab_thieu, tab_bang, tab_bd, tab_lop, tab_hd = st.tabs([
    ":material/checklist: Cần xem lại", f":material/edit_off: Còn thiếu điểm ({len(thieu)})", ":material/table_chart: Bảng điểm tô màu", ":material/scatter_plot: Biểu đồ",
    ":material/groups: So sánh lớp", ":material/help: Hướng dẫn"])

# ------------------------------------------------------------------ tab 1
with tab_ds:
    with st.container(horizontal=True, vertical_alignment="bottom", horizontal_alignment="distribute"):
        loc = st.pills("Lọc theo mức độ", MUC_DO, selection_mode="multi", format_func=lambda m: f"{BIEU_TUONG[m]} {m} ({n_muc[m]})")
        st.download_button("Tải báo cáo Excel", lambda: xuat_excel(df, dh, ng, TRUONG.upper()), f"Bao_cao_diem_{mon.replace(' ', '_')}.xlsx",
                           XLSX, icon=":material/download:", type="primary", on_click="ignore")
    xem = hs[hs.MucDo.isin(loc)] if loc else hs
    xem = xem.reset_index(drop=True)
    if xem.empty:
        st.caption("Không có học sinh nào trong mục này.")
    else:
        st.caption("Bấm vào ô đầu dòng để xem điểm của từng em.")
        chon = st.dataframe(
            pd.DataFrame({"Mức độ": [f"{BIEU_TUONG[m]} {m}" for m in xem.MucDo], "Lớp": xem.Lop, "STT": xem.STT, "Họ và tên": xem.HoTen,
                          "Lý do": xem.NoiDung, "Gợi ý": xem.GoiY}),
            hide_index=True, on_select="rerun", selection_mode="single-row", height=min(430, 38 + 36 * len(xem)), key="bang_ds",
            column_config={"Mức độ": st.column_config.TextColumn(width=130), "Lớp": st.column_config.TextColumn(width=60),
                           "STT": st.column_config.NumberColumn(width=50), "Họ và tên": st.column_config.TextColumn(width=190),
                           "Lý do": st.column_config.TextColumn(width=520), "Gợi ý": st.column_config.TextColumn(width=330)})
        dong = chon.selection.rows
        em = xem.iloc[dong[0] if dong and dong[0] < len(xem) else 0]
        r = df.loc[em.idx]
        d_em = dh[dh.idx == em.idx].sort_values("MucDo")
        with st.container(border=True):
            st.markdown(f"#### {em.HoTen} · lớp {em.Lop} · STT {em.STT}")
            trai, phai = st.columns([5, 4], gap="large")
            with trai:
                bao = {c for x in d_em.Cot for c in x.split(", ")}
                st.plotly_chart(bd.ho_so_hoc_sinh(r, df[df.Lop == em.Lop], cots, bao), config=bd.CAU_HINH, key="ho_so")
            with phai:
                if pd.notna(r.DTB_tinh):
                    st.markdown(f"ĐTB tính lại: **{so(r.DTB_tinh)}** ({xep_muc(r.DTB_tinh)})"
                                + ("" if "CK" in cots else ", tạm tính khi chưa có điểm cuối kỳ"))
                for x in d_em.itertuples():
                    st.markdown(f"{BIEU_TUONG[x.MucDo]} **{x.Loai}**  \n{x.GiaiThich} *{x.GoiY}*")

# ------------------------------------------------------------------ còn thiếu điểm
with tab_thieu:
    st.caption("Các em chưa có điểm (ô trống hoặc ghi “v”, “vắng”) ở cột mà từ nửa lớp trở lên đã có. Cột cả lớp chưa nhập (ví dụ cuối kỳ) không bị tính là thiếu.")
    do_dang = [x for x in nhan_xet_lop(df) if "mới nhập" in x]
    for l in cac_lop:
        t = thieu[thieu.Lop == l]
        with st.container(border=True):
            if t.empty:
                st.markdown(f"**Lớp {l}** :green-badge[:material/check: Đủ điểm]")
            else:
                st.markdown(f"**Lớp {l}** :orange-badge[{len(t)} em còn thiếu]")
                st.dataframe(t[["STT", "HoTen", "CotThieu", "LopDaCo"]], hide_index=True, column_config={
                    "STT": st.column_config.NumberColumn(width=50), "HoTen": st.column_config.TextColumn("Họ và tên", width=220),
                    "CotThieu": st.column_config.TextColumn("Cột còn thiếu", width=180),
                    "LopDaCo": st.column_config.TextColumn("Cả lớp đã có điểm", width=380)})
            for x in do_dang:
                if x.startswith(f"{mon} – {l}:"):
                    st.caption(":material/info: C" + x.split(": c", 1)[1])

# ------------------------------------------------------------------ tab 2
with tab_bang:
    l = st.segmented_control("Chọn lớp", cac_lop, default=cac_lop[0], key=f"bang_{mon}_{'_'.join(cac_lop)}") or cac_lop[0]
    st.markdown(" ".join(f"{BIEU_TUONG[m]} {m} &nbsp;&nbsp;" for m in MUC_DO) + " Ô không tô màu: không có dấu hiệu.")
    g = df[df.Lop == l]
    mau = ban_do_mau(dh)
    ghi_chu = dh.groupby("idx").GiaiThich.agg(" ".join)
    hien = pd.DataFrame({"STT": g.STT, "Mã học sinh": g.MaHS, "Họ tên": g.HoTen})
    if not dh[dh.idx.isin(g.index)].Cot.eq("Mã HS").any():  # như biểu mẫu: ẩn cột mã, chỉ hiện khi có lỗi về mã
        hien = hien.drop(columns="Mã học sinh")
    for c in cots:
        hien[c] = [so(v) if pd.notna(v) else goc or ("thiếu" if (i, c) in mau else "") for i, v, goc in zip(g.index, g[c], g[f"{c}__goc"])]
    hien["ĐTB"] = [so(v) if pd.notna(v) else "" for v in (g["DTB"].where(g["DTB"].notna(), g.DTB_tinh) if "DTB" in g else g.DTB_tinh)]
    hien["Ghi chú"] = [ghi_chu.get(i, "") for i in g.index]

    def to_mau(d):
        s = pd.DataFrame("", index=d.index, columns=d.columns)
        for (i, c), (m, _) in mau.items():
            if i in s.index and c in s.columns:
                s.loc[i, c] = f"background-color:{NEN_O[m]};color:#1f2937;font-weight:700"
        return s

    st.dataframe(hien.style.apply(to_mau, axis=None), hide_index=True, height=38 + 35 * len(hien),
                 column_config={"STT": st.column_config.NumberColumn(width=50), "Mã học sinh": st.column_config.TextColumn(width=110),
                                "Họ tên": st.column_config.TextColumn(width=200), "Ghi chú": st.column_config.TextColumn(width=560),
                                **{c: st.column_config.TextColumn(width=65, alignment="center") for c in [*cots, "ĐTB"]}})

# ------------------------------------------------------------------ tab 3
with tab_bd:
    if len(hs):
        a, b = st.columns(2, gap="large")
        with a:
            st.markdown("**Số học sinh cần xem lại ở mỗi lớp**")
            st.plotly_chart(bd.theo_lop(hs, cac_lop), config=bd.CAU_HINH, key="bd_lop")
        with b:
            st.markdown("**Các dấu hiệu đã gặp**")
            st.plotly_chart(bd.theo_loai(dh), config=bd.CAU_HINH, key="bd_loai")
    if df.TB_DK.notna().any() and df.TB_TX.notna().any():
        st.markdown("**Điểm thường xuyên so với điểm định kỳ**")
        st.caption("Mỗi chấm là một học sinh. Chấm nằm dưới vùng xanh nhạt: điểm thường xuyên cao nhưng bài định kỳ thấp hẳn. "
                   "Chấm nằm trên vùng xanh: ngược lại.")
        st.plotly_chart(bd.tx_va_dinh_ky(df, hs, ng), config=bd.CAU_HINH, key="bd_txdk")
    st.markdown("**Phân bố điểm trong lớp**")
    with st.container(horizontal=True):
        l2 = st.selectbox("Lớp", cac_lop, width=160, key=f"pb_lop_{mon}")
        c2 = st.selectbox("Cột điểm", [*cots, "ĐTB"], index=len(cots), width=160, key=f"pb_cot_{mon}")
    st.plotly_chart(bd.phan_bo(df[df.Lop == l2], "DTB_tinh" if c2 == "ĐTB" else c2, ng), config=bd.CAU_HINH, key="bd_pb")

# ------------------------------------------------------------------ tab 4
with tab_lop:
    st.markdown("**Mức kết quả theo ĐTB môn**")
    st.caption("Tốt từ 8,0 · Khá từ 6,5 · Đạt từ 5,0 · Chưa đạt dưới 5,0." + ("" if "CK" in cots else " ĐTB tạm tính khi chưa có điểm cuối kỳ."))
    st.plotly_chart(bd.xep_loai_lop(df, cac_lop), config=bd.CAU_HINH, key="bd_xl")
    st.markdown("**Độ trải điểm của từng lớp**")
    c3 = st.selectbox("Cột điểm", ["ĐTB", *cots], width=160, key=f"hop_{mon}")
    st.plotly_chart(bd.hop_theo_lop(df, "DTB_tinh" if c3 == "ĐTB" else c3, cac_lop), config=bd.CAU_HINH, key="bd_hop")
    st.caption("Hộp chứa một nửa số học sinh ở giữa; nét liền là trung vị, nét đứt là trung bình; mỗi chấm là một em.")
    tk = df.groupby("Lop", sort=False).agg(SiSo=("STT", "size"), TB=("DTB_tinh", "mean"), Thap=("DTB_tinh", "min"), Cao=("DTB_tinh", "max"))
    tk["CanXem"] = hs.groupby("Lop").size().reindex(tk.index, fill_value=0)
    st.dataframe(tk.reset_index(), hide_index=True, column_config={
        "Lop": "Lớp", "SiSo": "Sĩ số", "TB": st.column_config.NumberColumn("Trung bình lớp", format="%.2f"),
        "Thap": st.column_config.NumberColumn("ĐTB thấp nhất", format="%.1f"), "Cao": st.column_config.NumberColumn("ĐTB cao nhất", format="%.1f"),
        "CanXem": "Học sinh cần xem lại"})
    for nx in nhan_xet_lop(df):
        st.caption(f":material/info: {nx}")
    if danh_sach is not None:
        v = vang_trong_bang(df_that.loc[df.index], danh_sach)
        if len(v):
            st.warning(f"Có {len(v)} học sinh trong danh sách trường nhưng không có trong bảng điểm.", icon=":material/person_search:")
            st.dataframe(v.assign(HoTen="(đã ẩn)", MaHS=["•••" + m[-3:] for m in v.MaHS]) if an_ten else v, hide_index=True,
                         column_config={"Lop": "Lớp", "MaHS": "Mã học sinh", "HoTen": "Họ và tên"})
        else:
            st.success("Bảng điểm có đủ học sinh so với danh sách trường.", icon=":material/check_circle:")

# ------------------------------------------------------------------ tab 5
with tab_hd:
    phan_huong_dan()

st.caption(f"{TRUONG} · SKKN “{TEN_DE_TAI}” · Cô {TAC_GIA} · {EMAIL}")
