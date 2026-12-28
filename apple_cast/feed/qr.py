# -*- coding: utf-8 -*-
# Copyright (c) 2026 粗糙的鹿包 (Clumsy Fawn) · X: https://x.com/svip1321
# 仅限个人非商业使用，禁止商用（详见 LICENSE.txt）
# Non-commercial use only. Commercial use is prohibited. See LICENSE.txt
"""
内置收款码：图片数据写在 qr_data.py 里（不读文件夹里的图片，替换图片也换不掉收款码），
用指纹核对有没有被改过，被改过的码不会显示。
"""
import base64
import functools
import hashlib

# 内置收款码的指纹：qr_data.py 里的图片被改过，指纹就对不上，软件不会显示被改过的码
QR_SHA256 = {"wx": "df445a04334d7fa2ddc3d17cde5a2811700dd862026e407065d5aa2ad075026f",
             "zfb": "f9627de0ae717f40f5288f771fdb97b88734a99da931829d1dafccd26220e99e"}


@functools.lru_cache(maxsize=None)
def _check(key):
    """读一次、核对一次，结果记住（文件检查和网页取码共用，不重复拼接、算指纹）。返回 (状态, base64 文本或 None)。"""
    try:
        from . import qr_data
    except Exception:
        return "missing", None
    data = "".join(getattr(qr_data, key.upper(), ()) or ())
    if not data:
        return "missing", None
    if hashlib.sha256(data.encode()).hexdigest() != QR_SHA256[key]:
        return "changed", None
    try:
        base64.b64decode(data, validate=True)  # 确认数据完整
    except Exception:
        return "changed", None
    return "ok", data


def qr_state(key):
    """内置收款码的状态："ok" 正常、"missing" 缺了 qr_data.py、"changed" 被改动过。"""
    return _check(key)[0]


def qr_data_uri(key):
    """给网页用的图片地址（data:image/png;base64,...）；收款码缺失或被改过时返回 None。"""
    data = _check(key)[1]
    return None if data is None else "data:image/png;base64," + data
