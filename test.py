from DataAPI.CommonStockAPI import CCommonStockApi
from DataAPI.XtQuantAPI import CXtQuant
from DataAPI.BaoStockAPI import CBaoStock
from Common.CEnum import KL_TYPE

api = CXtQuant("000001.SZ", k_type=KL_TYPE.K_30M, begin_date="2025-01-01-09-30-00", end_date="2025-09-30-15-00-00")
api.SetBasciInfo()
for kl in api.get_kl_data():
    print(kl)
    break
