"""Chạy:  python -m pytest -q"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

GOC = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC))
from modules.baocao import xuat_excel  # noqa: E402
from modules.docfile import LoiDocTep, doc_bang_diem, doc_danh_sach, doc_diem, gop_bang  # noqa: E402
from modules.phathien import *  # noqa: E402,F403
from modules.phathien import LECH_DS, THIEU, chuan_bi, phat_hien, tinh_dtb, vang_trong_bang  # noqa: E402

MAU = GOC / "data_mau"
TEP = sorted(MAU.glob("Mau_*.xlsx"))


def doc(p):
    return chuan_bi(gop_bang([doc_bang_diem(p.read_bytes(), p.name)[0]]))


@pytest.mark.parametrize("v,kq", [("8,5", 8.5), (8, 8.0), ("7.25", 7.25), (-1, -1.0)])
def test_doc_diem_so(v, kq):
    assert doc_diem(v) == (kq, None)


@pytest.mark.parametrize("v", ["v", "8..5", "vắng", pd.Timestamp("2026-05-08")])
def test_doc_diem_loi(v):
    so_, loi = doc_diem(v)
    assert np.isnan(so_) and loi


def test_cong_thuc_dtb():
    assert tinh_dtb([8, 8, 7], 7.3) == 7.5              # biểu mẫu khi chưa có cuối kỳ
    assert tinh_dtb([8, 7, 9], 6.5, 7.0) == 7.3         # (24 + 13 + 21) / 8 = 7,25 -> 7,3
    assert np.isnan(tinh_dtb([]))


@pytest.mark.parametrize("p", TEP, ids=lambda p: p.stem)
def test_tim_thay_moi_loi_da_cai(p):
    df = doc(p)
    dh = phat_hien(df)
    da = pd.read_csv(MAU / "loi_da_cai_dat.csv")
    da = da[da.Mon == df.Mon.iloc[0]]
    assert len(da) == 8
    co = set(zip(dh.Lop, dh.STT))
    assert [x for x in zip(da.Lop, da.STT, da.LoiCaiDat) if x[:2] not in co] == []


def test_danh_sach_truong():
    df = doc(MAU / "Mau_TinHoc_HK1.xlsx")
    ds = doc_danh_sach((MAU / "Danh_sach_truong_mau.xlsx").read_bytes(), "ds.xlsx")
    dh = phat_hien(df, danh_sach=ds)
    assert (dh.Loai == LECH_DS).sum() == 0 and len(vang_trong_bang(df, ds)) == 0
    df.loc[3, "MaHS"] = df.MaHS[2]                      # sửa sai mã một em
    dh = phat_hien(df, danh_sach=ds)
    assert dh[dh.Loai == LECH_DS].idx.tolist() == [3] and len(vang_trong_bang(df, ds)) == 1


def test_du_lieu_mau_khong_trung_ma():
    ds = doc_danh_sach((MAU / "Danh_sach_truong_mau.xlsx").read_bytes(), "ds.xlsx")
    assert ds.MaHS.is_unique and all(doc(p).MaHS.is_unique for p in TEP)


def test_bieu_do():
    from modules import bieudo as bd
    df = doc(TEP[0])
    cots = ["TX1", "TX2", "TX3", "GK"]
    for lop, g in df.groupby("Lop"):
        dh = phat_hien(df, Nguong(z=1.5))  # noqa: F405
        ds = bd._so_sanh(g, dh[dh.idx.isin(g.index)], cots)
        assert ds and all(0 <= d["diem"] <= 10 and 0 <= d["moc"] <= 10 for d in ds)
        assert bd.diem_khac_la(g, dh[dh.idx.isin(g.index)], cots) is not None
    assert bd.diem_khac_la(g, dh.iloc[:0], cots) is None
    bd.tb_theo_lop(df, "DTB_tinh", list(df.Lop.unique()))


def test_cot_chua_nhap_khong_bao_thieu():
    dh = phat_hien(doc(MAU / "Mau_TinHoc_HK1.xlsx"))
    assert not dh[dh.Loai == THIEU].Cot.str.contains("CK").any()


def test_con_thieu_theo_lop():
    from modules.phathien import con_thieu, tinh_hinh_lop
    noi = "STT,MaHS,lop,TX1,TX2,GK,CK\n"
    for lop in ("10A1", "10A2"):
        noi += "".join(f"{i},99{lop[-1]}{i:02d},{lop},8,{'' if lop == '10A1' and i == 3 else 7},{'' if lop == '10A1' and i == 3 else 7.5},\n" for i in range(1, 13))
    df = chuan_bi(gop_bang([doc_bang_diem(noi.encode(), "x.csv")[0]]))
    dh = phat_hien(df)
    t = con_thieu(df, dh)
    assert t[["Lop", "STT", "CotThieu"]].values.tolist() == [["10A1", 3, "TX2, GK"]]   # CK cả lớp chưa có: không tính
    assert t.LopDaCo[0] == "TX2: 11/12 em; GK: 11/12 em"
    assert tinh_hinh_lop(df, dh).set_index("Lop").Thieu.to_dict() == {"10A1": 1, "10A2": 0}


def test_ghi_vang_la_thieu_diem():
    from modules.phathien import con_thieu
    noi = "STT,MaHS,lop,TX1,TX2,GK\n" + "".join(f"{i},99{i:03d},10A1,8,{'vắng' if i == 5 else 7},{'7..5' if i == 6 else 7.5}\n" for i in range(1, 13))
    df = chuan_bi(gop_bang([doc_bang_diem(noi.encode(), "x.csv")[0]]))
    dh = phat_hien(df)
    assert con_thieu(df, dh)[["STT", "CotThieu"]].values.tolist() == [[5, "TX2"]]
    assert dh[dh.Loai == "Ô điểm không phải số"].STT.tolist() == [6]


def _bo_cot_ma(bo_stt=False):
    """Biểu mẫu Tin học nhưng xóa cột mã học sinh, dồn các cột sang trái như tệp giáo viên tự làm."""
    import io
    import openpyxl
    wb = openpyxl.load_workbook(MAU / "Mau_TinHoc_HK1.xlsx")
    for ws in wb.worksheets:
        for m in list(ws.merged_cells.ranges):
            ws.unmerge_cells(str(m))
        ws.delete_cols(2)
        if bo_stt:
            ws.delete_cols(1)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


@pytest.mark.parametrize("bo_stt", [False, True])
def test_tep_khong_co_ma_hoc_sinh(bo_stt):
    goc = doc(MAU / "Mau_TinHoc_HK1.xlsx")
    df = chuan_bi(gop_bang([doc_bang_diem(_bo_cot_ma(bo_stt), "x.xlsx")[0]]))
    assert (df.MaHS == "").all() and df.HoTen.tolist() == goc.HoTen.tolist() and df.STT.tolist() == goc.STT.tolist()
    a, b = phat_hien(goc), phat_hien(df)
    assert b[["Lop", "STT", "Loai", "GiaiThich"]].values.tolist() == a[["Lop", "STT", "Loai", "GiaiThich"]].values.tolist()
    ds = doc_danh_sach((MAU / "Danh_sach_truong_mau.xlsx").read_bytes(), "ds.xlsx")
    assert len(phat_hien(df, danh_sach=ds)) == len(b) and len(vang_trong_bang(df, ds)) == 0
    assert xuat_excel(df, b, Nguong(), "T")[:2] == b"PK"  # noqa: F405


def test_tep_sai():
    with pytest.raises(LoiDocTep):
        doc_bang_diem(b"abc", "a.txt")
    with pytest.raises(LoiDocTep):
        doc_bang_diem("a,b\n1,2\n".encode(), "a.csv")
    with pytest.raises(LoiDocTep):
        doc_bang_diem((MAU / "Bieu_mau_trong.xlsx").read_bytes(), "trong.xlsx")


def test_csv_dang_phang():
    noi = "STT,MaHS,lop,TX1,TX2,TX3,GK,CK\n" + "".join(f"{i},99{i:03d},10A1,8,8,7,7.5,8\n" for i in range(1, 13)) + "13,99013,10A1,8,8,7,75,8\n"
    df = chuan_bi(gop_bang([doc_bang_diem(noi.encode("utf-8-sig"), "x.csv")[0]]))
    assert len(df) == 13 and list(phat_hien(df).STT) == [13]


def test_du_lieu_mau_an_cot_ma_nhu_bieu_mau():
    import openpyxl
    for p in [*TEP, MAU / "Bieu_mau_trong.xlsx"]:
        assert all(ws.column_dimensions["B"].hidden for ws in openpyxl.load_workbook(p).worksheets)
    assert doc(TEP[0]).MaHS.str.startswith("99").all()   # ẩn nhưng vẫn đọc được


def test_xuat_excel():
    df = doc(TEP[0])
    assert xuat_excel(df, phat_hien(df), Nguong(), "TRƯỜNG")[:2] == b"PK"  # noqa: F405


def test_gom_theo_khoi():
    from modules.phathien import gom_khoi, khoi_cua
    assert [khoi_cua(l) for l in ("10B7", "11A1", "12B3", "6A1", "Lớp 9/2", "Tin", "123")] == ["10", "11", "12", "6", "9", "", ""]
    assert gom_khoi(["12B3", "10B8", "11A1", "10B7"]) == {"10": ["10B8", "10B7"], "11": ["11A1"], "12": ["12B3"]}


def test_muc_theo_huong_thay_doi():
    """Điểm tụt hẳn là "Cần quan tâm" kèm gợi ý hỏi thăm; điểm tăng hẳn chỉ "Theo dõi" kèm gợi ý động viên."""
    noi = "STT,MaHS,lop,TX1,TX2,TX3,GK\n" + "".join(f"{i},99{i:03d},10A1,8,7,8,7.5\n" for i in range(1, 13))
    noi += "13,99013,10A1,9,9,9,4\n14,99014,10A1,5,5,5,10\n"
    df = chuan_bi(gop_bang([doc_bang_diem(noi.encode(), "10A1.csv")[0]]))
    dh = phat_hien(df)
    tut, tang = dh[(dh.STT == 13) & (dh.Cot == "GK")], dh[(dh.STT == 14) & (dh.Cot == "GK")]
    assert "Cần quan tâm" in set(tut.MucDo) and tut.GoiY.str.contains("hỏi thăm").all()
    assert len(tang) and set(tang.MucDo) == {"Theo dõi"} and tang.GoiY.str.contains("động viên").all()
