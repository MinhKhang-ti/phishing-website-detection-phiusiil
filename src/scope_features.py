"""Shared contract with web/app.js. Only counts leave the browser."""
from pathlib import Path
import re
import numpy as np

SCOPED = Path(__file__).resolve().parents[1] / "models/scoped.joblib"
PATH_LABELS = ("Độ dài đường dẫn", "Số đoạn", "Đoạn dài nhất", "Chữ số", "Dấu gạch ngang",
               "Dấu gạch dưới", "Dấu chấm", "Dấu phần trăm", "Độ dài truy vấn",
               "Dấu bằng", "Dấu &", "Dấu @", "Dấu hai chấm", "Chuỗi chữ dài nhất",
               "Dãy số dài nhất", "Ký tự ngoài ASCII", "Dấu cộng", "Đuôi tệp web")


def path_counts(rest):
    rest = rest.partition("#")[0].rstrip("/")
    path, _, query = rest.partition("?")
    if not path.strip("/") and not query:
        return None
    parts = [s for s in path.split("/") if s]
    return (len(path),len(parts),max(map(len,parts), default=0),len(re.findall("[0-9]",rest)),
            rest.count("-"),rest.count("_"),rest.count("."),rest.count("%"),len(query),
            query.count("="),query.count("&"),rest.count("@"),rest.count(":"),
            max(map(len,re.findall("[a-zA-Z]+",rest)),default=0),
            max(map(len,re.findall("[0-9]+",rest)),default=0),sum(ord(c)>127 for c in rest),
            rest.count("+"),int(bool(re.search(r"\.(?:php|html?|aspx?)$",path,re.I))))


def validate_counts(values):
    if (not isinstance(values,list) or len(values)!=len(PATH_LABELS)
            or any(type(v) is not int or v<0 or v>4096 for v in values)
            or not 0 < values[0]+values[8] <= 4096 or values[-1]>1):
        raise ValueError("Đặc trưng đường dẫn không hợp lệ.")
    return tuple(values)


def domain_matrix(hosts, vocab, old_ranks, new_ranks):
    from demo_model import host_features, extended_features, approx_etld1
    base = [host_features(h)+extended_features(h,vocab) for h in hosts]
    root = np.array([h==approx_etld1(h) for h in hosts])
    return np.column_stack((base, np.where(root,old_ranks,np.nan),np.where(root,new_ranks,np.nan),
                            np.where(root,np.nan,old_ranks),np.where(root,np.nan,new_ranks)))
