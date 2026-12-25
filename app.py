"""Xây dựng ứng dụng Python phát hiện và cảnh báo điểm số bất thường – Trường THPT La Gi."""
from __future__ import annotations

import hashlib
from html import escape
from pathlib import Path

import pandas as pd
import streamlit as st

from modules import bieudo as bd
from modules import giaodien as gd
from modules.baocao import ban_do_mau, xuat_excel
from modules.docfile import LoiDocTep, cot_diem, doc_bang_diem, doc_danh_sach, gop_bang
from modules.phathien import (MUC_DO, Nguong, chuan_bi, con_thieu, gom_khoi, khoi_cua, nhan_xet_lop, phat_hien, so,
                              theo_hoc_sinh, tinh_hinh_lop, vang_trong_bang)

TRUONG = "Trường THPT La Gi"
SO_GD = "Sở Giáo dục và Đào tạo Lâm Đồng"
TAC_GIA = ("Triệu Thị Kim Khoa", "Trương Ngọc Đan Thanh")
EMAIL = "khoatrieu0988@gmail.com"
TEN_DE_TAI = "Xây dựng ứng dụng Python phát hiện và cảnh báo điểm số bất thường"
MAU = Path(__file__).parent / "data_mau"
TEP_DEMO = "Mau_TinHoc_HK1.xlsx"
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

st.set_page_config(page_title=f"{TEN_DE_TAI} – {TRUONG}", page_icon=str(Path(__file__).parent / "hinh" / "icon.png"), layout="wide")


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
st.html(gd.CSS)
st.html(gd.dau_trang(SO_GD, TRUONG, TEN_DE_TAI, TAC_GIA, EMAIL))

# ------------------------------------------------------------------ tải bảng điểm
trai, phai = st.columns([3, 2], gap="medium")
with trai.container(border=True, height="stretch", key="the_tai"):
    st.html(gd.tieu_de("Tải bảng điểm của thầy cô lên"))
    tep = st.file_uploader("Chọn tệp Excel bảng điểm, mỗi lớp một sheet. Có thể chọn nhiều tệp.", type=["xls", "xlsx", "csv"],
                           accept_multiple_files=True)
with phai.container(border=True, height="stretch", key="the_demo"):
    st.html(gd.tieu_de("Chưa có tệp?"))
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
        st.markdown(":orange-badge[:material/science: Đang xem demo] Họ tên, mã và điểm do máy sinh, đã cài sẵn một số trường hợp khác thường.")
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

tab_lop, tab_chung = st.tabs(["Xem từng lớp", f"Tổng hợp các lớp đang dạy ({len(cac_lop)} lớp)"])

# ------------------------------------------------------------------ 1. từng lớp
with tab_lop.container(border=True, key="the_chon"):
    st.html(gd.tieu_de("Chọn lớp và ngưỡng cảnh báo"))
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
                            f"Bao_cao_diem_{mon.replace(' ', '_')}.xlsx", XLSX, icon=":material/download:", on_click="ignore", type="primary")

with tab_lop:
    g = df_mon[df_mon.Lop == lop]
    dh = dh_mon[dh_mon.idx.isin(g.index)]
    hs, thieu = theo_hoc_sinh(dh), con_thieu(g, dh)

    st.html(gd.o_so_lieu(len(g), {**{m: int((hs.MucDo == m).sum()) for m in MUC_DO}, gd.THIEU_DIEM: len(thieu)}))
    if len(thieu):
        st.html(gd.khung_thieu(list(zip(thieu.STT, thieu.HoTen, thieu.CotThieu, thieu.LopDaCo))))

    with st.container(border=True, key="the_vande"):
        st.html(gd.tieu_de(f"Học sinh cần quan tâm của lớp {lop}", "Em cần quan tâm trước nằm trên cùng. Đây là dấu hiệu gợi ý, không phải kết luận về học lực hay tâm lí của em."))
        if hs.empty:
            st.success("Không có em nào có điểm khác thường với ngưỡng đang chọn.", icon=":material/check_circle:")
        else:
            st.html(gd.bang(
                [("Mức độ", "k"), ("STT", "g"), ("Họ và tên", "ten"), ("Dấu hiệu", ""), ("Gợi ý", "goi")],
                [[gd.nhan_muc(r.MucDo), r.STT, escape(str(r.HoTen)), gd.dam_diem(r.NoiDung), escape(r.GoiY)] for r in hs.itertuples()], xep=True))

    hinh = bd.diem_khac_la(g, dh, cots)
    if hinh:
        with st.container(border=True, key="the_khacla"):
            st.html(gd.tieu_de("Các điểm khác lạ của lớp", "Cột màu là điểm khác thường, cột xám là mức để so sánh. Hai cột càng chênh nhau thì điểm càng khác lạ."))
            st.plotly_chart(hinh, config=bd.CAU_HINH, key="bd_khac_la", theme=None)

    with st.container(border=True, key="the_bangdiem"):
        st.html(gd.tieu_de(f"Bảng điểm lớp {lop}", "Ô có dấu hiệu khác thường được tô màu theo mức độ."))
        st.html('<div class="chu-giai">' + "".join(map(gd.nhan_muc, MUC_DO)) + "</div>")
        mau = ban_do_mau(dh)
        ghi_chu = dh.groupby("idx").GiaiThich.agg(" ".join)
        co_ma = dh.Cot.eq("Mã HS").any()  # như biểu mẫu: ẩn cột mã, chỉ hiện khi có lỗi về mã

        def o(i, c, chu):
            return (f"<b>{escape(chu)}</b>", f"background:{gd.MAU[mau[i, c][0]][2]};box-shadow:inset 0 0 0 2px {gd.MAU[mau[i, c][0]][0]}") \
                if (i, c) in mau else escape(chu)

        dong = []
        for i, hs_ in g.iterrows():
            dtb = hs_["DTB"] if "DTB" in g and pd.notna(hs_["DTB"]) else hs_.DTB_tinh
            dong.append([hs_.STT, *([o(i, "Mã học sinh", hs_.MaHS)] if co_ma else []), o(i, "Họ tên", str(hs_.HoTen)),
                         *(o(i, c, so(hs_[c]) if pd.notna(hs_[c]) else hs_[f"{c}__goc"] or ("thiếu" if (i, c) in mau else "")) for c in cots),
                         o(i, "ĐTB", so(dtb) if pd.notna(dtb) else ""), gd.dam_diem(ghi_chu.get(i, ""))])
        st.html(gd.bang([("STT", "g"), *([("Mã học sinh", "k")] if co_ma else []), ("Họ và tên", "ten"),
                         *((c, "g") for c in cots), ("ĐTB", "g"), ("Ghi chú", "")], dong))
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
    cac_khoi = gom_khoi(cac_lop)
    th = tinh_hinh_lop(df_mon, dh_mon).set_index("Lop", drop=False).loc[[l for ls in cac_khoi.values() for l in ls]]
    with st.container(border=True, key="the_cot"):
        st.html(gd.tieu_de("Đánh giá theo từng khối", "Mỗi lớp chỉ được so sánh với các lớp cùng khối, vì chương trình học và đề kiểm tra của các khối khác nhau."))
        c3 = st.segmented_control("Cột điểm dùng để so sánh", ["ĐTB", *cots], default="ĐTB", required=True, wrap=True, key=f"tb_{mon}") or "ĐTB"
    cot_ss = "DTB_tinh" if c3 == "ĐTB" else c3

    def bang_khoi(d: pd.DataFrame, lops: list[str]) -> str:
        """Trung bình từng cột của các lớp trong khối, tô màu theo độ lệch so với trung bình khối."""
        ten_cot, dong = {**{c: c for c in cots}, "DTB_tinh": "ĐTB"}, []
        tb_khoi = {c: d[c][d[c].between(0, 10)].mean() for c in ten_cot}
        chu = lambda v: "" if pd.isna(v) else f"{v:.1f}".replace(".", ",")  # noqa: E731
        for l in lops:
            o = []
            for c in ten_cot:
                v = d[c][(d.Lop == l) & d[c].between(0, 10)].mean()
                x = round(round(v, 1) - round(tb_khoi[c], 1), 1)  # so theo số đã làm tròn để khớp với biểu đồ
                mau_o = f"background:rgba({'31,95,191' if x > 0 else '208,117,63'},{min(0.2 + abs(x) * 0.45, 0.6):.2f})"
                o.append((f"<b>{chu(v)}</b>", mau_o) if pd.notna(x) and abs(x) >= 0.1 else chu(v))
            dong.append([escape(str(l)), *o])
        nhieu = len(lops) > 1
        if nhieu:
            dong.append(["Trung bình khối", *map(chu, tb_khoi.values())])
        return gd.bang([("Lớp", "ten"), *((t, "g") for t in ten_cot.values())], dong, tong=nhieu)

    for khoi, lops in cac_khoi.items():
        d = df_mon[df_mon.Lop.isin(lops)]
        ten_khoi = f"Khối {khoi}" if khoi else "Các lớp chưa rõ khối"
        with st.container(border=True, key=f"the_khoi_{khoi or 'khac'}"):
            st.html(gd.tieu_de(ten_khoi, f"{len(lops)} lớp: {', '.join(map(str, lops))} · {len(d)} học sinh"))
            tb = d[d[cot_ss].between(0, 10)].groupby("Lop")[cot_ss].mean().reindex(lops).dropna().round(1)
            ten_so = "ĐTB" if c3 == "ĐTB" else f"Trung bình {c3}"
            if len(lops) == 1:
                st.html(f'<div class="ghi">{ten_khoi} chỉ có lớp <b>{escape(str(lops[0]))}</b> nên chưa có lớp cùng khối để so sánh.</div>')
            elif len(tb) > 1 and tb.max() == tb.min():
                st.html(f'<div class="ghi">Các lớp trong khối có {ten_so} bằng nhau: <b>{so(tb.max())} điểm</b>.</div>')
            elif len(tb) > 1:
                mot = lambda v: f"{v:.1f}".replace(".", ",")  # noqa: E731
                cao, thap = (", ".join(map(str, tb.index[tb == v])) for v in (tb.max(), tb.min()))  # nêu đủ các lớp bằng điểm
                st.html(gd.so_sanh(ten_so, cao, mot(tb.max()), thap, mot(tb.min()), mot(tb.max() - tb.min())))
            if len(lops) > 1:
                st.html(f'<div class="nho">So sánh {ten_so if c3 == "ĐTB" else ten_so.lower().replace(c3.lower(), c3)} giữa các lớp trong khối</div>')
                st.plotly_chart(bd.tb_theo_lop(d, cot_ss, lops), config=bd.CAU_HINH, key=f"bd_tb_{khoi}", theme=None)
            st.html('<div class="nho">Điểm trung bình từng cột</div>')
            st.html(bang_khoi(d, lops))
            if len(lops) > 1:
                st.caption("Ô xanh cao hơn trung bình khối, ô cam thấp hơn. Màu càng đậm thì chênh càng nhiều.")
            st.html('<div class="nho">Tỉ lệ các mức kết quả theo ĐTB</div>')
            st.plotly_chart(bd.xep_loai_lop(d, lops), config=bd.CAU_HINH, key=f"bd_xl_{khoi}", theme=None)
            st.caption("Tốt từ 8,0 · Khá từ 6,5 · Đạt từ 5,0 · Chưa đạt dưới 5,0." + ("" if "CK" in cots else " ĐTB tạm tính khi chưa có điểm cuối kỳ."))

    with st.container(border=True, key="the_dem"):
        st.html(gd.tieu_de("Số em cần quan tâm và còn thiếu điểm"))

        def o_dem(n, m):
            return (f"<b>{n}</b>", f"background:{gd.MAU[m][2]}") if n else "0"

        st.html(gd.bang([("Khối", "g"), ("Lớp", "ten"), ("Sĩ số", "g"), *((m, "g") for m in MUC_DO), ("Thiếu điểm", "g"), ("Em còn thiếu điểm", "")],
                        [[khoi_cua(r["Lop"]), escape(str(r["Lop"])), r["SiSo"], *(o_dem(r[m], m) for m in MUC_DO), o_dem(r["Thieu"], gd.THIEU_DIEM),
                          escape(r["GhiChuThieu"])] for r in th.to_dict("records")]))

st.caption("Điểm bất thường là dấu hiệu để thầy cô hỏi thăm và hỗ trợ học sinh kịp thời, không phải kết luận. Khi em có biểu hiện cần giúp đỡ, "
           "thầy cô trao đổi với giáo viên chủ nhiệm, gia đình và bộ phận tư vấn học đường. "
           "Tệp chỉ được xử lý trong bộ nhớ của phiên làm việc, ứng dụng không lưu lại.")
st.caption(CHAN)
