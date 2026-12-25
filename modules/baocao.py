"""Xuất báo cáo Excel: danh sách em cần quan tâm, bảng điểm tô màu từng lớp, thống kê, tiêu chí."""
from __future__ import annotations

import io
import re

import pandas as pd
from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from .docfile import cot_diem
from .phathien import CAN_SUA, MUC_DO, QUAN_TAM, THEO_DOI, Nguong, con_thieu, khoi_cua, so, theo_hoc_sinh, xep_muc

NEN_MUC = {CAN_SUA: "F8C4C4", QUAN_TAM: "FBD8C6", THEO_DOI: "FDEBB9"}
VIEN = Border(*[Side(style="thin", color="C9D1DA")] * 4)


def cot_bi_bao(cot: str) -> list[str]:
    """Tên cột trong cảnh báo -> các cột cần tô trên bảng điểm."""
    if cot.startswith("TX –"):
        return ["ĐTB"]
    if cot in ("Mã HS", "Họ tên", "Lớp"):
        return ["Họ tên"]
    return cot.split(", ")


def ban_do_mau(dh: pd.DataFrame) -> dict[tuple[int, str], tuple[str, str]]:
    """(idx, cột) -> (mức độ nặng nhất, giải thích)."""
    kq: dict = {}
    for r in dh.sort_values("MucDo").itertuples():
        for c in cot_bi_bao(r.Cot):
            muc, gt = kq.get((r.idx, c), (str(r.MucDo), ""))
            kq[(r.idx, c)] = (muc, f"{gt} {r.GiaiThich}".strip())
    return kq


def _ghi(ws, r, c, v, dam=False, nen=None, giua=False, vien=True):
    o = ws.cell(r, c)
    o.value = v
    if isinstance(v, str):
        o.data_type = "s"  # không cho nội dung bắt đầu bằng "=" thành công thức
    o.font = Font(name="Times New Roman", size=12, bold=dam)
    o.alignment = Alignment(horizontal="center" if giua else "left", vertical="center", wrap_text=True)
    if vien:
        o.border = VIEN
    if nen:
        o.fill = PatternFill("solid", fgColor=nen)
    return o


def _bang(ws, r0, tieu_de, dong, rong, giua=()):
    for c, t in enumerate(tieu_de, 1):
        _ghi(ws, r0, c, t, dam=True, nen="DCE8F5", giua=True)
        ws.column_dimensions[get_column_letter(c)].width = rong[c - 1]
    for i, d in enumerate(dong, r0 + 1):
        for c, v in enumerate(d, 1):
            _ghi(ws, i, c, v, giua=c in giua)


def xuat_excel(df: pd.DataFrame, dh: pd.DataFrame, ng: Nguong, truong: str) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Can quan tam"
    _ghi(ws, 1, 1, truong, dam=True, vien=False).alignment = Alignment(wrap_text=False)
    _ghi(ws, 2, 1, "DANH SÁCH HỌC SINH CẦN QUAN TÂM", dam=True, vien=False).alignment = Alignment(wrap_text=False)
    _ghi(ws, 3, 1, "Đây là dấu hiệu gợi ý để giáo viên hỏi thăm, hỗ trợ học sinh; không phải kết luận về học lực hay tâm lí của các em.", vien=False).alignment = Alignment(wrap_text=False)
    hs = theo_hoc_sinh(dh)
    _bang(ws, 5, ["TT", "Môn", "Lớp", "STT", "Mã học sinh", "Họ và tên", "Mức độ", "Nội dung", "Gợi ý", "Đã trao đổi, hỗ trợ"],
          [(i, r.Mon, r.Lop, r.STT, r.MaHS, r.HoTen, str(r.MucDo), r.NoiDung, r.GoiY, "") for i, r in enumerate(hs.itertuples(), 1)],
          [6, 12, 9, 7, 14, 28, 16, 60, 44, 24], giua=(1, 3, 4, 5, 7))
    for i, m in enumerate(hs.MucDo, 6):
        ws.cell(i, 7).fill = PatternFill("solid", fgColor=NEN_MUC[str(m)])
    ws.freeze_panes = "A6"

    ws = wb.create_sheet("Con thieu diem")
    thieu = con_thieu(df, dh)
    _bang(ws, 1, ["Môn", "Lớp", "STT", "Mã học sinh", "Họ và tên", "Cột còn thiếu", "Lớp đã có điểm", "Ngày bổ sung"],
          [(r.Mon, r.Lop, r.STT, r.MaHS, r.HoTen, r.CotThieu, r.LopDaCo, "") for r in thieu.itertuples()]
          or [("Không có học sinh nào thiếu điểm so với lớp.",)], [12, 9, 7, 14, 28, 18, 40, 16], giua=(2, 3, 4))
    ws.freeze_panes = "A2"

    mau = ban_do_mau(dh)
    cots = cot_diem(df)
    da_dung = {ws.title}
    for (mon, lop), g in df.groupby(["Mon", "Lop"], sort=False):
        ten = goc = re.sub(r"[\[\]:*?/\\]", "", f"{mon} {lop}")[:28]
        k = 2
        while ten in da_dung:
            ten, k = f"{goc[:25]} {k}", k + 1
        da_dung.add(ten)
        ws = wb.create_sheet(ten)
        _ghi(ws, 1, 1, f"MÔN {mon.upper()} – LỚP {lop}", dam=True, vien=False).alignment = Alignment(wrap_text=False)
        dung = [c for c in cots if (g[f"{c}__goc"] != "").any()]
        _bang(ws, 3, ["STT", "Mã học sinh", "Họ và tên", *dung, "ĐTB tính lại", "Mức"], [], [6, 14, 28] + [9] * len(dung) + [11, 11])
        for r, (idx, d) in enumerate(g.iterrows(), 4):
            gt = [d.STT, d.MaHS, d.HoTen]
            for c in dung:
                gt.append(d[c] if pd.notna(d[c]) else d[f"{c}__goc"] or ("thiếu" if (idx, c) in mau else ""))
            gt += [None if pd.isna(d.DTB_tinh) else d.DTB_tinh, xep_muc(d.DTB_tinh)]
            for c, (nhan, v) in enumerate(zip(["STT", "MaHS", "Họ tên", *dung, "ĐTB", "Mức"], gt), 1):
                o = _ghi(ws, r, c, v, giua=nhan != "Họ tên")
                if (idx, nhan) in mau:
                    muc, gthich = mau[(idx, nhan)]
                    o.fill = PatternFill("solid", fgColor=NEN_MUC[muc])
                    o.comment = Comment(f"{muc}: {gthich}", "Kiểm tra điểm", width=320, height=120)
        if not any((i, "Họ tên") in mau for i in g.index):
            ws.column_dimensions["B"].hidden = True  # như biểu mẫu của trường
        ws.freeze_panes = "D4"

    ws = wb.create_sheet("Thong ke")
    dong = []
    for (mon, lop), g in df.groupby(["Mon", "Lop"], sort=False):
        h = hs[(hs.Mon == mon) & (hs.Lop == lop)]
        x = g.DTB_tinh.map(xep_muc).value_counts()
        dong.append([mon, int(khoi_cua(lop) or 0) or None, lop, len(g), None if g.DTB_tinh.isna().all() else round(g.DTB_tinh.mean(), 2),
                     *[int(x.get(m, 0)) for m in ("Tốt", "Khá", "Đạt", "Chưa đạt")], *[int((h.MucDo == m).sum()) for m in MUC_DO]])
    dong.sort(key=lambda d: (d[0], d[1] or 99))  # xếp các lớp cùng khối cạnh nhau
    _bang(ws, 1, ["Môn", "Khối", "Lớp", "Sĩ số", "TB lớp", "Tốt", "Khá", "Đạt", "Chưa đạt", *MUC_DO], dong, [14, 8, 10, 9, 9, 9, 9, 9, 11, 13, 15, 13],
          giua=range(2, 13))

    ws = wb.create_sheet("Tieu chi")
    _bang(ws, 1, ["Tiêu chí", "Cách tính"], [
        ("Sửa dữ liệu", "Ô có chữ; quá 1 chữ số thập phân; ĐTB khác công thức (tổng TX + 2×GK + 3×CK) / (số TX + 5); không khớp danh sách trường."),
        ("Thiếu điểm, điểm 0", "Cột đã có điểm ở ít nhất nửa lớp nhưng em còn trống; hoặc điểm bằng 0."),
        ("Khác xa mặt bằng lớp", f"|Z| > {so(ng.z)} và lệch trung bình lớp từ {so(ng.lech_toi_thieu)} điểm."),
        ("Khác các điểm còn lại của em", f"Một cột lệch từ {so(ng.lech)} điểm so với trung bình các cột còn lại."),
        ("Thường xuyên và định kỳ chênh nhau", f"Chênh từ {so(ng.tx_dk)} điểm."),
    ], [34, 90])

    buf = io.BytesIO()
    if not df.MaHS.any():  # tệp gốc không có mã học sinh: ẩn cột trống
        for ws in wb.worksheets:
            for r in (1, 3, 5):
                for o in ws[r]:
                    if o.value == "Mã học sinh":
                        ws.column_dimensions[o.column_letter].hidden = True
    wb.save(buf)
    return buf.getvalue()
