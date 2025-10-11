# -*- coding: utf-8 -*-
import pandas as pd
from xtquant import xtdata
from datetime import datetime

from Common.CEnum import AUTYPE, DATA_FIELD, KL_TYPE
from Common.CTime import CTime
from Common.func_util import kltype_lt_day, str2float
from KLine.KLine_Unit import CKLine_Unit

from .CommonStockAPI import CCommonStockApi


def create_item_dict(data, column_name):
    for i in range(len(data)):
        data[i] = parse_time_column(data[i]) if i == 0 else str2float(data[i])
    return dict(zip(column_name, data))


def parse_time_column(inp):
    """适配 xtquant 的时间字段，支持时间戳格式"""
    # 处理 Pandas Timestamp 类型
    if isinstance(inp, pd.Timestamp):
        return CTime(inp.year, inp.month, inp.day, inp.hour, inp.minute)
    
    s = str(inp).strip()  # 去除可能的空格
    
    # 处理时间戳格式 (毫秒级，可能带小数点)
    if s.replace('.', '', 1).isdigit():  # 允许有一个小数点
        # 转换为浮点数再取整
        timestamp = float(s)
        if timestamp > 1e12:  # 大于10^12，可能是毫秒级
            timestamp /= 1000.0  # 转换为秒级
        
        # 转换为 datetime 对象
        dt = datetime.fromtimestamp(timestamp)
        return CTime(dt.year, dt.month, dt.day, dt.hour, dt.minute)
    else:
        raise Exception(f"unknown time column from xtquant: {s}")


def GetColumnNameFromFieldList(fields: str):
    _dict = {
        "time": DATA_FIELD.FIELD_TIME,
        "date": DATA_FIELD.FIELD_TIME,
        "open": DATA_FIELD.FIELD_OPEN,
        "high": DATA_FIELD.FIELD_HIGH,
        "low": DATA_FIELD.FIELD_LOW,
        "close": DATA_FIELD.FIELD_CLOSE,
        "volume": DATA_FIELD.FIELD_VOLUME,
        "amount": DATA_FIELD.FIELD_TURNOVER,
        "turnover": DATA_FIELD.FIELD_TURNRATE,
    }
    return [_dict[x] for x in fields.split(",")]


class CXtQuant(CCommonStockApi):
    is_connect = True  # xtquant 无需登录

    def __init__(self, code, k_type=KL_TYPE.K_DAY, begin_date=None, end_date=None, autype=AUTYPE.QFQ):
        super(CXtQuant, self).__init__(code, k_type, begin_date, end_date, autype)
        if begin_date:
            self.begin_date = begin_date.replace("-", "")
        if end_date:
            self.end_date = end_date.replace("-", "")
        else:
            self.end_date = datetime.now().strftime("%Y%m%d")

    def get_kl_data(self):
        if kltype_lt_day(self.k_type):
            if not self.is_stock:
                raise Exception("没有获取到数据，注意指数是没有分钟级别数据的！")
            fields = "time,open,high,low,close"
        else:
            fields = "time,open,high,low,close,volume,amount"

        xtdata.download_history_data(self.code, self.__convert_type(), self.begin_date, self.end_date)
        df = xtdata.get_local_data([], [self.code], self.__convert_type(), self.begin_date, self.end_date, -1, "front_ratio", False)
        if df is None or len(df) == 0:
            raise Exception("未获取到数据")

        if not isinstance(df, pd.DataFrame):
            df = df[self.code]

        df = df.sort_values("time").reset_index(drop=True)

        for _, row in df.iterrows():
            values = [row[col] for col in fields.split(",")]
            yield CKLine_Unit(create_item_dict(values, GetColumnNameFromFieldList(fields)))

    def SetBasciInfo(self):
        try:
            info = xtdata.get_security_info(self.code)
            if info:
                self.name = info.get("cn_name", self.code)
                self.is_stock = info.get("type", "") in ["STOCK", "1"]
            else:
                self.name = self.code
                self.is_stock = True
        except Exception:
            self.name = self.code
            self.is_stock = True

    @classmethod
    def do_init(cls):
        cls.is_connect = True

    @classmethod
    def do_close(cls):
        cls.is_connect = None

    def __convert_type(self):
        _dict = {
            KL_TYPE.K_DAY: "1d",
            KL_TYPE.K_WEEK: "1w",
            KL_TYPE.K_MON: "1M",
            KL_TYPE.K_5M: "5m",
            KL_TYPE.K_15M: "15m",
            KL_TYPE.K_30M: "30m",
            KL_TYPE.K_60M: "60m",
        }
        return _dict[self.k_type]
