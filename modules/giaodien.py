"""Phần nhìn của ứng dụng: màu, CSS, đầu trang, ô số liệu và bảng HTML.

Quy ước màu: xanh navy là khung; đỏ, cam, vàng chỉ dành cho ba mức cảnh báo; tím dành cho thiếu điểm.
"""
from __future__ import annotations

import base64
import math
import re
from functools import lru_cache
from html import escape
from pathlib import Path

from .phathien import CAN_SUA, QUAN_TAM, THEO_DOI

THIEU_DIEM = "Còn thiếu điểm"
#            màu đậm    chữ trên màu đậm   nền nhạt
MAU = {
    CAN_SUA: ("#c62828", "#ffffff", "#fbd3d3"),
    QUAN_TAM: ("#d9480f", "#ffffff", "#ffd8c0"),
    THEO_DOI: ("#f2b01e", "#3a2900", "#ffebb0"),
    THIEU_DIEM: ("#6b3fa0", "#ffffff", "#e9def6"),
}

CSS = """<style>
:root{--navy:#102e78;--xanh:#1f5fbf;--chu:#16243a;--phu:#44546a;--vien:#b9c7da;--nhat:#dfe9f7}
[data-testid=stMainBlockContainer]{max-width:1240px;padding-top:3.2rem}
[data-testid=stHeader]{background:transparent}
[data-testid=stCaptionContainer], [data-testid=stCaptionContainer] p{color:var(--phu)!important;opacity:1}

/* đầu trang */
.dau{position:relative;overflow:hidden;display:flex;align-items:center;justify-content:space-between;gap:28px;color:#fff;
  background:var(--navy);border-radius:16px;border-bottom:6px solid #f2b01e;padding:26px 34px}
.dau .so{font-size:15px;font-weight:500;color:#cfdef5}
.dau .truong{font-size:20px;font-weight:700;letter-spacing:.02em;margin-top:2px}
.dau h1{font-size:33px;line-height:1.28;font-weight:800;color:#fff;margin:14px 0 14px;padding:0;text-wrap:balance}
.dau .tg{font-size:16px;line-height:1.6;color:#e6eefb}.dau .tg b{color:#fff;white-space:nowrap}.dau .ten2{font-size:18px;margin:2px 0 6px}.dau a{color:#ffd67a}
.dau>div{flex:1 1 auto;min-width:0}.dau .logo{flex:0 0 152px;width:152px;height:auto}.dau .cong{flex:0 0 310px;width:310px}

/* thẻ nội dung */
[class*="st-key-the_"]{background:#fff;border:1px solid var(--vien)!important;border-radius:14px!important;
  box-shadow:0 2px 8px rgba(16,46,120,.09);padding:0 22px 20px!important;overflow:hidden}
.td{margin:0 -22px;padding:13px 22px;background:var(--nhat);border-bottom:2px solid var(--navy);color:var(--navy);
  font-size:19px;font-weight:700;line-height:1.35}
.td small{display:block;font-size:14.5px;font-weight:500;color:var(--phu);margin-top:3px;line-height:1.5}

[class*="st-key-the_khoi"]{border:2px solid var(--navy)!important}
[class*="st-key-the_khoi"] .td{background:var(--navy);color:#fff;font-size:23px;font-weight:800;border:0}
[class*="st-key-the_khoi"] .td small{color:#d5e1f6;font-size:15px}
.nho{font-size:17px;font-weight:700;color:var(--navy)}
.ghi{background:var(--nhat);border-left:8px solid var(--navy);border-radius:10px;padding:12px 18px;font-size:16.5px;line-height:1.5;color:var(--chu)}

@media(min-width:641px){.bang td.goi{min-width:250px}}

/* nút */
[data-testid=stButton] button,[data-testid=stDownloadButton] button{border:2px solid var(--navy);color:var(--navy);background:#fff;min-height:46px}
[data-testid=stButton] button p,[data-testid=stDownloadButton] button p{font-weight:600}
[data-testid=stButton] button:hover,[data-testid=stDownloadButton] button:hover{background:var(--nhat);color:var(--navy);border-color:var(--navy)}
button[data-testid$="-primary"]{background:var(--navy)!important;color:#fff!important}
button[data-testid$="-primary"]:hover{background:var(--xanh)!important;border-color:var(--xanh)!important}
[data-testid=stFileUploaderDropzone]{background:#f3f7fd;border:2px dashed var(--xanh);min-height:112px;align-items:center}
[data-testid=stMainBlockContainer] h3{font-weight:700;color:var(--navy)}
[data-testid=stFileUploaderDropzone] button{background:var(--navy);color:#fff;border-color:var(--navy)}
[data-testid=stFileUploaderDropzone] button:hover{background:var(--xanh);color:#fff}
[data-testid=stWidgetLabel] p{font-weight:600;font-size:16px;color:var(--chu)}
[data-testid=stExpander] details{background:#fff;border-color:var(--vien)}

/* hai khối lớn: xem từng lớp, tổng hợp */
.stTabs [role=tablist]{display:grid!important;grid-template-columns:1fr 1fr;gap:14px;border:0!important;box-shadow:none!important;
  width:100%;overflow:visible;padding:2px 2px 8px}
.stTabs [role=tablist]::before,.stTabs [role=tablist]::after{display:none!important}
.stTabs [role=tab]{height:auto;min-height:74px;justify-content:center;border-radius:14px;border:2px solid var(--navy);background:#fff;
  color:var(--navy);padding:12px 18px;margin:0;cursor:pointer;transition:background .15s}
.stTabs [role=tab] p{font-size:20px!important;font-weight:700;color:inherit;white-space:normal;text-align:center;line-height:1.35}
.stTabs [role=tab]:hover{background:#cfdef4;color:var(--navy)}
.stTabs [role=tab][aria-selected=true]{background:var(--navy);color:#fff;box-shadow:0 5px 14px rgba(16,46,120,.32)}
.stTabs [role=tab][aria-selected=true] *{color:#fff!important}
.stTabs .react-aria-SelectionIndicator{display:none!important}
.stTabs>div{border:0!important}

/* nút chọn lớp, chọn cột điểm */
[data-testid=stButtonGroup] [role=radiogroup]{gap:8px}
[data-testid=stButtonGroup] [role=radio]{border:2px solid #8fa6c6!important;border-radius:10px!important;background:#fff;min-width:76px;min-height:44px;margin:0}
[data-testid=stButtonGroup] [role=radio] p{font-size:17px;font-weight:600;color:var(--navy)}
[data-testid=stButtonGroup] [role=radio]:hover{background:var(--nhat)}
[data-testid=stButtonGroup] [role=radio][aria-checked=true]{background:var(--navy)!important;border-color:var(--navy)!important}
[data-testid=stButtonGroup] [role=radio][aria-checked=true] p{color:#fff}
button:focus-visible,[role=tab]:focus-visible{outline:3px solid #f2b01e!important;outline-offset:2px}

/* ô số liệu */
.kpis{display:grid;grid-template-columns:repeat(5,1fr);gap:12px}
.kpi{border-radius:14px;padding:15px 18px 14px;border:2px solid var(--m);background:var(--m);color:var(--c)}
.kpi b{display:block;font-size:17px;font-weight:700;line-height:1.3}
.kpi .so{display:block;font-size:42px;font-weight:800;line-height:1.2;font-variant-numeric:tabular-nums}
.kpi span:last-child{display:block;font-size:14px;line-height:1.4}
.kpi.khong{background:#fff;color:var(--chu)}.kpi.khong .so{color:#6b7b91}

/* bảng */
.bang{overflow:auto;max-height:660px;border:1px solid var(--vien);border-radius:10px}
.bang table{width:100%;border-collapse:separate;border-spacing:0;font-size:16px;line-height:1.5;color:var(--chu);margin:0}
.bang th{position:sticky;top:0;z-index:1;background:var(--navy);color:#fff;font-weight:600;text-align:left;padding:11px 13px;border:0;white-space:nowrap}
.bang td{padding:10px 13px;border:0;border-top:1px solid #d3dde9;vertical-align:middle}
.bang tbody tr:nth-child(even) td{background:#f3f7fc}
.bang .g{text-align:center;font-variant-numeric:tabular-nums}.bang .k{white-space:nowrap}
.bang .ten{font-weight:600;white-space:nowrap}
.bang tr.tong td{background:var(--nhat)!important;font-weight:700;border-top:2px solid var(--navy)}
.muc{display:inline-block;border-radius:7px;padding:4px 11px;font-weight:700;font-size:15px;white-space:nowrap;background:var(--m);color:var(--c)}
.chu-giai{display:flex;flex-wrap:wrap;gap:8px}

/* thiếu điểm */
.thieu{border-radius:14px;border:2px solid #6b3fa0;background:#f4eefb;overflow:hidden;font-size:17px;line-height:1.6;color:var(--chu)}
.thieu>b{display:block;background:#6b3fa0;color:#fff;padding:10px 20px;font-size:18px}
.thieu ul{margin:0;padding:12px 20px 13px 40px}.thieu li{margin:2px 0}

/* câu kết luận của phần tổng hợp */
.sosanh{display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px}
.sosanh div{background:#fff;border:2px solid var(--m);border-left-width:12px;border-radius:14px;padding:14px 20px}
.sosanh span{display:block;font-size:16px;font-weight:600;color:var(--phu)}
.sosanh b{font-size:31px;font-weight:800;color:var(--m);line-height:1.35}.sosanh i{font-style:normal;font-size:19px;font-weight:600;margin-left:8px}

@media(max-width:1000px){.dau .cong{display:none}.kpis{grid-template-columns:repeat(3,1fr)}}
@media(max-width:640px){
  .dau{padding:20px;flex-direction:column;align-items:flex-start;gap:14px}.dau .logo{flex:none;width:96px}.dau h1{font-size:25px}.kpis{grid-template-columns:1fr 1fr;gap:10px}.kpi .so{font-size:34px}.sosanh{grid-template-columns:1fr}
  .stTabs [role=tab]{padding:10px 8px}.stTabs [role=tab] p{font-size:16px!important}
  .xep{max-height:none;border:0}.xep thead{display:none}.xep table,.xep tbody,.xep tr,.xep td{display:block;width:100%}
  .xep tr{border:1px solid var(--vien);border-radius:10px;margin-bottom:12px;overflow:hidden}
  .xep td{border-top:1px solid #e1e8f1;padding:8px 13px;text-align:left!important}
  .xep td::before{content:attr(data-n);display:block;font-size:13px;font-weight:600;color:var(--phu)}
}
</style>"""


def _duong_cong() -> str:
    """Đường cong phân bố chuẩn; các chấm vàng nằm ngoài ±Z là điểm bất thường."""
    X = lambda z: 175 + z * 40  # noqa: E731
    Y = lambda z: 128 - 104 * math.exp(-z * z / 2)  # noqa: E731
    buoc = [i / 10 for i in range(-41, 42)]
    ve = " ".join(f"{X(z):.1f},{Y(z):.1f}" for z in buoc)
    vung = " ".join(f"{X(z):.1f},{Y(z):.1f}" for z in buoc if abs(z) <= 2.5)
    cham = "".join(f'<circle cx="{X(z):.0f}" cy="{y}" r="3.4" fill="#fff" opacity=".6"/>' for z, y in (
        (-1.7, 118), (-1.2, 106), (-.8, 120), (-.7, 92), (-.3, 74), (-.2, 110), (.1, 92), (.3, 58), (.5, 116), (.8, 98), (1.2, 118), (1.6, 116)))
    la = "".join(f'<circle cx="{X(z):.0f}" cy="{y}" r="7" fill="#f2b01e" stroke="#102e78" stroke-width="2"/>' for z, y in ((-3.5, 113), (3.2, 111), (3.8, 116)))
    bien = "".join(f'<line x1="{X(z)}" x2="{X(z)}" y1="46" y2="128" stroke="#ffd67a" stroke-width="1.6" stroke-dasharray="5 4"/>' for z in (-2.5, 2.5))
    chu = "".join(f'<text x="{X(z)}" y="148" text-anchor="middle" font-size="14" font-weight="600" fill="{m}">{t}</text>'
                  for z, t, m in ((-2.5, "−Z", "#ffd67a"), (0, "Trung bình lớp", "#e6eefb"), (2.5, "+Z", "#ffd67a")))
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 350 158" width="700" height="316" font-family="Segoe UI, Arial, sans-serif">'
            f'<polygon points="{X(-2.5)},128 {vung} {X(2.5)},128" fill="#fff" opacity=".13"/>'
            f'<polyline points="{ve}" fill="none" stroke="#fff" stroke-width="3"/><line x1="8" x2="342" y1="128" y2="128" stroke="#8fb0e0" stroke-width="1.5"/>'
           f"{bien}{cham}{la}{chu}</svg>")
    # st.html lọc bỏ thẻ <svg> nên nhúng dưới dạng ảnh
    return ('<img class="cong" alt="Đường cong phân bố điểm, các điểm ngoài ngưỡng Z là bất thường" src="data:image/svg+xml;base64,'
            + base64.b64encode(svg.encode()).decode() + '">')


@lru_cache
def _logo() -> str:
    du_lieu = (Path(__file__).resolve().parent.parent / "hinh" / "logo.webp").read_bytes()
    return f'<img class="logo" alt="Logo Trường THPT La Gi" src="data:image/webp;base64,{base64.b64encode(du_lieu).decode()}">'


def _giu_tu_ghep(ten: str) -> str:
    """Nối từ ghép bằng khoảng trắng không ngắt để tiêu đề không bị tách giữa “cảnh” và “báo”."""
    for t in ("Xây dựng", "ứng dụng", "phát hiện", "cảnh báo", "điểm số", "bất thường"):
        ten = ten.replace(t, t.replace(" ", "\u00a0"))
    return ten


def dau_trang(so_gd: str, truong: str, ten_de_tai: str, tac_gia: tuple[str, str], email: str) -> str:
    return (f'<div class="dau">{_logo()}<div><div class="so">{so_gd}</div><div class="truong">{truong.upper()}</div>'
            f"<h1>{_giu_tu_ghep(ten_de_tai)}</h1>"
            f'<div class="tg">Sáng kiến kinh nghiệm của:<div class="ten2">'
            + "".join(f"<div>Cô <b>{t}</b></div>" for t in tac_gia) + "</div>"
            f'Liên hệ: <a href="mailto:{email}">{email}</a></div></div>{_duong_cong()}</div>')


def tieu_de(ten: str, phu: str = "") -> str:
    return f'<div class="td">{escape(ten)}{f"<small>{escape(phu)}</small>" if phu else ""}</div>'


def _bien(m: str) -> str:
    return f"--m:{MAU[m][0]};--c:{MAU[m][1]}"


def nhan_muc(m: str) -> str:
    return f'<span class="muc" style="{_bien(m)}">{m}</span>'


def o_so_lieu(si_so: int, dem: dict[str, int]) -> str:
    """Ô có số lớn hơn 0 được tô đặc, ô bằng 0 để trắng: mắt đi thẳng tới chỗ cần xem."""
    mo_ta = {QUAN_TAM: "Điểm giảm hẳn, điểm 0 hoặc thiếu điểm",
             THEO_DOI: "Điểm thay đổi khác thường", CAN_SUA: "Ô điểm hoặc ĐTB chưa đúng", THIEU_DIEM: "Trong khi lớp đã có điểm"}
    o = f'<div class="kpi" style="--m:#102e78;--c:#fff"><b>Sĩ số</b><span class="so">{si_so}</span><span>học sinh</span></div>'
    for m, n in dem.items():
        o += (f'<div class="kpi{"" if n else " khong"}" style="{_bien(m)}"><b>{m}</b><span class="so">{n}</span>'
              f"<span>{mo_ta[m]}</span></div>")
    return f'<div class="kpis">{o}</div>'


def khung_thieu(dong: list[tuple]) -> str:
    li = "".join(f"<li>STT {stt}, <b>{escape(str(ten))}</b>: thiếu <b>{escape(cot)}</b> (cả lớp đã có {escape(da_co)})</li>"
                 for stt, ten, cot, da_co in dong)
    return f'<div class="thieu"><b>Còn thiếu điểm trong khi lớp đã có</b><ul>{li}</ul></div>'


def dam_diem(t: str) -> str:
    """In đậm phần “GK = 4,1” trong lời giải thích."""
    return re.sub(r"((?:TX\d*|GK|CK|ĐTB) = [\d,]+)", r"<b>\1</b>", escape(t))


def bang(cot: list[tuple[str, str]], dong: list[list], xep: bool = False, tong: bool = False) -> str:
    """cot: (tên, lớp CSS). Mỗi ô là HTML đã an toàn, hoặc cặp (HTML, style). `xep`: trên điện thoại đổi thành thẻ."""
    dau = "".join(f'<th class="{c}">{escape(t)}</th>' for t, c in cot)
    than = ""
    for i, d in enumerate(dong):
        o = ""
        for (t, c), v in zip(cot, d):
            v, s = v if isinstance(v, tuple) else (v, "")
            o += f'<td class="{c}" data-n="{escape(t)}"{f" style={chr(34)}{s}{chr(34)}" if s else ""}>{v}</td>'
        than += f'<tr{" class=tong" if tong and i == len(dong) - 1 else ""}>{o}</tr>'
    return f'<div class="bang{" xep" if xep else ""}" tabindex="0"><table><thead><tr>{dau}</tr></thead><tbody>{than}</tbody></table></div>'


def so_sanh(cot: str, cao: str, d_cao: str, thap: str, d_thap: str, chenh: str) -> str:
    return (f'<div class="sosanh"><div style="--m:#1f5fbf"><span>{cot} cao nhất khối</span><b>{escape(cao)}</b><i>{d_cao} điểm</i></div>'
            f'<div style="--m:#b4541f"><span>{cot} thấp nhất khối</span><b>{escape(thap)}</b><i>{d_thap} điểm</i></div>'
            f'<div style="--m:#102e78"><span>Chênh lệch trong khối</span><b>{chenh}</b><i>điểm</i></div></div>')
