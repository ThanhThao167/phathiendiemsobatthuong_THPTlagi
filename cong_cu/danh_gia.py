"""Đo khả năng phát hiện trên dữ liệu mô phỏng (biết trước lỗi nằm ở đâu).

Mỗi loại lỗi được cài 60 hoặc 200 lần, mỗi lần vào một học sinh ngẫu nhiên của một lớp 42 em.
Đồng thời đếm số em bị nhắc trong các lớp KHÔNG cài lỗi để biết mức cảnh báo nền.

Chạy:  python cong_cu/danh_gia.py
"""
from __future__ import annotations

import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cong_cu.sinh_du_lieu import LOAI_LOI, MON, cai_loi, cham_diem, sinh_hoc_sinh  # noqa: E402
from modules.docfile import _hien, doc_diem  # noqa: E402
from modules.phathien import NEN_KT, CAN_SUA, Nguong, chuan_bi, phat_hien  # noqa: E402

BO_NGUONG = {"Ít cảnh báo": Nguong(3.5, 4.0, 3.5), "Vừa": Nguong(), "Nhiều cảnh báo": Nguong(2.5, 2.5, 2.0)}
# Lỗi bắt bằng quy tắc cho kết quả tất định nên 60 lần là đủ; tiêu chí thống kê cần nhiều hơn.
SO_LAN = {None: 200, "nham_so": 200, "tx_cao_dk_thap": 200}
SO_LAN_QUY_TAC = 60


def thanh_bang(ds: list[dict], mon: str, lop: str) -> pd.DataFrame:
    kq = []
    for i, d in enumerate(ds, 1):
        r = {"Mon": mon, "Lop": lop, "STT": i, "MaHS": d["MaHS"], "HoTen": f"{d['HoDem']} {d['Ten']}"}
        for c in ("TX1", "TX2", "TX3", "GK", "CK", "DTB"):
            v = "" if d[c] is None else d[c]
            r[c], loi = doc_diem(v)
            r[f"{c}__goc"], r[f"{c}__loi"] = _hien(v), loi or ""
        kq.append(r)
    return pd.DataFrame(kq)


def do_mot_loai(ma_loi: str | None) -> dict:
    """Trả về, theo từng bộ ngưỡng: tỉ lệ tìm thấy lỗi (hoặc số em bị nhắc / lớp nếu ma_loi là None)."""
    rng = np.random.default_rng([7, 0 if ma_loi is None else 1 + list(LOAI_LOI).index(ma_loi)])
    n = SO_LAN.get(ma_loi, SO_LAN_QUY_TAC)
    mons, bang, truth = list(MON), [], []
    lop_hs = [sinh_hoc_sinh(rng, "11A1", 42) for _ in range(10)]  # tên không ảnh hưởng kết quả, dùng lại cho nhanh
    for k in range(n):
        mon = mons[k % len(mons)]
        ds = cham_diem(rng, lop_hs[k % 10], mon)
        if ma_loi:
            i = int(rng.integers(1, 42))
            cai_loi(rng, ds, ma_loi, i)
            truth.append((f"L{k}", i + 1))
        bang.append(thanh_bang(ds, mon, f"L{k}"))
    df = chuan_bi(pd.concat(bang, ignore_index=True))
    kq = {}
    for ten, ng in BO_NGUONG.items():
        dh = phat_hien(df, ng)
        if ma_loi:
            co = set(zip(dh.Lop, dh.STT))
            kq[ten] = 100 * sum(t in co for t in truth) / n
        else:
            kq[ten] = (dh.idx.nunique() / n,
                       dh[dh.MucDo.isin([CAN_SUA, NEN_KT])].idx.nunique() / n)
    return kq


def main():
    viec = [None, "nham_so", "tx_cao_dk_thap", *[k for k in LOAI_LOI if k not in SO_LAN]]
    with ProcessPoolExecutor(max_workers=max(1, min(4, (os.cpu_count() or 2) // 2))) as ex:
        nen, *thay = ex.map(do_mot_loai, viec)
    kq = pd.DataFrame(thay, index=[LOAI_LOI[k] for k in viec[1:]])
    print("Tỉ lệ tìm thấy lỗi đã cài (%)")
    print(kq.round(1).to_string(), "\n")
    nen = pd.DataFrame(nen, index=["Số em được nhắc / lớp 42 em", "Trong đó mức Cần sửa, Nên kiểm tra"])
    print("Lớp không cài lỗi")
    print(nen.round(2).to_string())
    return kq, nen


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
