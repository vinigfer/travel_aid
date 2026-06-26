import os

ORIGEM               = "POA"
DESTINO              = "KRK"
DATA_IDA             = "2026-08-01"
DATA_VOLTA           = "2026-08-17"
AEROPORTOS_EXCLUIDOS = ["GIG", "CGH"]   # nunca como conexão
MIN_CONEXAO_MIN      = 120              # 2h mínimo em cada conexão
MAX_RESULTADOS       = 10
MAX_IDAS_EXPLORADAS  = 30               # teto de custo
ADULTOS              = 1
CLASSE               = 1                # 1=econômica
MOEDA                = "BRL"
SORT_BY              = 1                # 1=top flights

SERPAPI_API_KEY = os.environ.get("SERPAPI_API_KEY")
