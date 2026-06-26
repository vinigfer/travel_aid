# Buscador de voos (SerpApi) — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Script em Python que busca itinerários de ida-e-volta no SerpApi, aplica filtros pessoais (conexões ≥2h, sem pernoite, sem aeroportos excluídos, compráveis direto na companhia) e devolve os 10 primeiros válidos, ordenados por preço, no terminal e em JSON.

**Architecture:** Pipeline de 3 níveis de chamadas ao SerpApi (busca de ida → busca de volta por `departure_token` → booking options por `booking_token`). Respostas brutas são normalizadas em estruturas internas limpas; funções de filtro puras decidem o que manter; a orquestração para assim que junta 10 itinerários válidos (estratégia econômica, com teto de exploração).

**Tech Stack:** Python 3, SerpApi SDK for Python (pacote `serpapi`), biblioteca padrão (`json`, `os`).

## Global Constraints

- Engine SerpApi: `google_flights`, `type=1` (ida-e-volta).
- `sort_by=1` (top flights) na chamada à API; resultado final ordenado por **preço crescente**.
- Chave da API **sempre** via variável de ambiente `SERPAPI_API_KEY`, nunca hardcoded.
- Regra de pernoite: rejeitar conexão quando o voo seguinte parte em **dia de calendário posterior** ao dia de chegada do voo anterior.
- Sem intermediários: manter itinerário só se houver opção de booking com compra direta na companhia (`airline: true`, com fallback por nome da companhia).
- Estratégia econômica: parar ao juntar `MAX_RESULTADOS` (10); teto `MAX_IDAS_EXPLORADAS` (30) limita o custo.
- Saída em JSON (não CSV). Sem testes automatizados nesta versão; verificação é manual (rodar e inspecionar).
- **Git não inicializado neste diretório.** Para usar os passos de commit, rode `git init` antes; caso contrário, pule os passos "Commit".
- Defaults de configuração: ORIGEM=POA, DESTINO=KRK, DATA_IDA=2026-08-01, DATA_VOLTA=2026-08-17, AEROPORTOS_EXCLUIDOS=[GIG,CGH], MIN_CONEXAO_MIN=120, MAX_RESULTADOS=10, MAX_IDAS_EXPLORADAS=30, ADULTOS=1, CLASSE=1, MOEDA=BRL, SORT_BY=1.

---

### Task 1: Scaffolding, dependências e configuração

**Files:**
- Create: `requirements.txt`
- Create: `config.py`
- Create: `.gitignore`

**Interfaces:**
- Consumes: nada.
- Produces: módulo `config` com as constantes (ORIGEM, DESTINO, DATA_IDA, DATA_VOLTA, AEROPORTOS_EXCLUIDOS, MIN_CONEXAO_MIN, MAX_RESULTADOS, MAX_IDAS_EXPLORADAS, ADULTOS, CLASSE, MOEDA, SORT_BY) e `SERPAPI_API_KEY`.

- [ ] **Step 1: Criar `requirements.txt`**

```
serpapi
```

- [ ] **Step 2: Criar `.gitignore`**

```
__pycache__/
*.pyc
.venv/
resultados_*.json
samples/
```

- [ ] **Step 3: Criar `config.py`**

```python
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
```

- [ ] **Step 4: Instalar dependências e verificar config**

Run:
```bash
python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
python3 -c "import serpapi, config; print(config.ORIGEM, config.DESTINO, bool(config.SERPAPI_API_KEY))"
```
Expected: imprime `POA KRK True` (ou `False` se a env var não estiver setada — nesse caso `export SERPAPI_API_KEY=...` antes de rodar o script de verdade).

- [ ] **Step 5: Commit** (pule se git não inicializado)

```bash
git add requirements.txt config.py .gitignore
git commit -m "chore: scaffolding e configuração do buscador de voos"
```

---

### Task 2: Cliente SerpApi e normalização das respostas

**Files:**
- Create: `serpapi_client.py`
- Create: `dump_sample.py` (script auxiliar para capturar uma resposta real)

**Interfaces:**
- Consumes: `config` (Task 1).
- Produces:
  - `buscar_idas() -> dict` — resposta bruta da busca de ida.
  - `buscar_voltas(departure_token: str) -> dict` — resposta bruta das voltas.
  - `buscar_booking_options(booking_token: str) -> dict` — resposta bruta das opções de compra.
  - `normalizar_perna(grupo: dict) -> dict` — converte um grupo de voos numa perna normalizada: `{"segmentos": [{"de","para","partida","chegada","companhia","voo"}], "conexoes": [{"aeroporto","duracao_min"}]}`. Campos de tempo são strings `"YYYY-MM-DD HH:MM"`.

- [ ] **Step 1: Criar `serpapi_client.py`**

```python
import serpapi
import config


def _base_params():
    return {
        "engine": "google_flights",
        "departure_id": config.ORIGEM,
        "arrival_id": config.DESTINO,
        "outbound_date": config.DATA_IDA,
        "return_date": config.DATA_VOLTA,
        "type": "1",
        "travel_class": str(config.CLASSE),
        "adults": str(config.ADULTOS),
        "currency": config.MOEDA,
        "sort_by": str(config.SORT_BY),
        "layover_duration": f"{config.MIN_CONEXAO_MIN},1440",
        "exclude_conns": ",".join(config.AEROPORTOS_EXCLUIDOS),
        "api_key": config.SERPAPI_API_KEY,
    }


def _client():
    return serpapi.Client(api_key=config.SERPAPI_API_KEY)


def buscar_idas():
    return dict(_client().search(_base_params()))


def buscar_voltas(departure_token):
    params = _base_params()
    params["departure_token"] = departure_token
    return dict(_client().search(params))


def buscar_booking_options(booking_token):
    params = _base_params()
    params["booking_token"] = booking_token
    return dict(_client().search(params))


def normalizar_perna(grupo):
    segmentos = []
    for f in grupo.get("flights", []):
        partida = f.get("departure_airport", {})
        chegada = f.get("arrival_airport", {})
        segmentos.append({
            "de": partida.get("id", ""),
            "para": chegada.get("id", ""),
            "partida": partida.get("time", ""),
            "chegada": chegada.get("time", ""),
            "companhia": f.get("airline", ""),
            "voo": f.get("flight_number", ""),
        })
    conexoes = []
    for l in grupo.get("layovers", []):
        conexoes.append({
            "aeroporto": l.get("id", ""),
            "duracao_min": l.get("duration", 0),
        })
    return {"segmentos": segmentos, "conexoes": conexoes}
```

- [ ] **Step 2: Criar `dump_sample.py` para capturar uma resposta real**

```python
import json
import os
from serpapi_client import buscar_idas, buscar_voltas, buscar_booking_options

os.makedirs("samples", exist_ok=True)

idas = buscar_idas()
with open("samples/idas.json", "w", encoding="utf-8") as f:
    json.dump(idas, f, ensure_ascii=False, indent=2)

grupos = (idas.get("best_flights", []) or []) + (idas.get("other_flights", []) or [])
token = next((g.get("departure_token") for g in grupos if g.get("departure_token")), None)
print("departure_token encontrado:", bool(token))

if token:
    voltas = buscar_voltas(token)
    with open("samples/voltas.json", "w", encoding="utf-8") as f:
        json.dump(voltas, f, ensure_ascii=False, indent=2)
    gv = (voltas.get("best_flights", []) or []) + (voltas.get("other_flights", []) or [])
    bt = next((g.get("booking_token") for g in gv if g.get("booking_token")), None)
    print("booking_token encontrado:", bool(bt))
    if bt:
        opts = buscar_booking_options(bt)
        with open("samples/booking.json", "w", encoding="utf-8") as f:
            json.dump(opts, f, ensure_ascii=False, indent=2)
```

- [ ] **Step 3: Rodar a captura e confirmar a estrutura real**

Run:
```bash
. .venv/bin/activate && export SERPAPI_API_KEY=... && python3 dump_sample.py
```
Expected: imprime `departure_token encontrado: True` e `booking_token encontrado: True`; gera `samples/idas.json`, `samples/voltas.json`, `samples/booking.json`.

**Confirmar nos arquivos `samples/`** (ajustar o código se divergir):
- Em `voltas.json`, cada grupo de `best_flights`/`other_flights` representa **uma volta** e contém `booking_token`, `price` (total ida-e-volta), `total_duration`, `flights[]` e `layovers[]`.
- Em `booking.json`, o caminho exato dos vendedores: `booking_options[].together` (ou `departing`/`returning`) com `book_with` e o booleano que indica companhia (`airline`). Anotar o nome exato do campo booleano para usar na Task 3.

- [ ] **Step 4: Verificar `normalizar_perna` contra a amostra**

Run:
```bash
. .venv/bin/activate && python3 -c "
import json
from serpapi_client import normalizar_perna
g = (json.load(open('samples/voltas.json')).get('best_flights') or [])[0]
print(json.dumps(normalizar_perna(g), ensure_ascii=False, indent=2))
"
```
Expected: imprime uma perna com `segmentos` (cada um com de/para/partida/chegada não vazios) e `conexoes` com `aeroporto` e `duracao_min`.

- [ ] **Step 5: Commit** (pule se git não inicializado)

```bash
git add serpapi_client.py dump_sample.py
git commit -m "feat: cliente SerpApi e normalização de pernas"
```

---

### Task 3: Funções de filtro

**Files:**
- Create: `filters.py`

**Interfaces:**
- Consumes: pernas normalizadas (Task 2) e o resultado de `buscar_booking_options` (Task 2).
- Produces:
  - `tem_aeroporto_excluido(perna, excluidos) -> bool`
  - `conexao_min_ok(perna, min_min) -> bool`
  - `tem_pernoite(perna) -> bool`
  - `perna_valida(perna, excluidos, min_min) -> bool`
  - `bookavel_direto(booking_result, companhias_do_voo) -> str | None` — retorna o nome do vendedor se há compra direta na companhia, senão `None`.

- [ ] **Step 1: Criar `filters.py`**

```python
def tem_aeroporto_excluido(perna, excluidos):
    return any(c["aeroporto"] in excluidos for c in perna["conexoes"])


def conexao_min_ok(perna, min_min):
    return all(c["duracao_min"] >= min_min for c in perna["conexoes"])


def tem_pernoite(perna):
    # Regra: pernoite se o voo seguinte parte em dia de calendário posterior
    # ao da chegada do voo anterior. Datas ISO "YYYY-MM-DD" comparam
    # corretamente como string.
    segmentos = perna["segmentos"]
    for i in range(len(segmentos) - 1):
        data_chegada = segmentos[i]["chegada"].split(" ")[0]
        data_partida = segmentos[i + 1]["partida"].split(" ")[0]
        if data_partida > data_chegada:
            return True
    return False


def perna_valida(perna, excluidos, min_min):
    return (
        not tem_aeroporto_excluido(perna, excluidos)
        and conexao_min_ok(perna, min_min)
        and not tem_pernoite(perna)
    )


def _normalizar_nome(nome):
    return nome.strip().lower()


def bookavel_direto(booking_result, companhias_do_voo):
    # CONFIRMADO contra a API real (Task 2): booking_options NÃO tem campo
    # booleano de "é companhia". O único identificador do vendedor é a string
    # `book_with` (ex.: "LATAM", "eDreams", "martiGO"). Detectamos compra direta
    # comparando `book_with` com os nomes das companhias operadoras do voo.
    companhias = {_normalizar_nome(c) for c in companhias_do_voo if c}
    for opcao in booking_result.get("booking_options", []):
        o = opcao.get("together") or opcao.get("departing") or opcao
        book_with = o.get("book_with", "")
        if not book_with:
            continue
        vendedor = _normalizar_nome(book_with)
        if any(vendedor == c or c in vendedor or vendedor in c for c in companhias):
            return book_with
    return None
```

- [ ] **Step 2: Verificar os filtros com casos diretos**

Run:
```bash
. .venv/bin/activate && python3 -c "
from filters import tem_pernoite, conexao_min_ok, tem_aeroporto_excluido, perna_valida
p_ok = {'segmentos':[{'chegada':'2026-08-01 22:00'},{'partida':'2026-08-01 23:30'}],'conexoes':[{'aeroporto':'GRU','duracao_min':90}]}
p_pernoite = {'segmentos':[{'chegada':'2026-08-01 22:00'},{'partida':'2026-08-02 06:00'}],'conexoes':[{'aeroporto':'GRU','duracao_min':480}]}
print('pernoite ok=False:', tem_pernoite(p_ok))
print('pernoite True:', tem_pernoite(p_pernoite))
print('min 120 ok=False:', conexao_min_ok(p_ok,120))
print('excluido GRU=True:', tem_aeroporto_excluido(p_ok,['GRU']))
"
```
Expected:
```
pernoite ok=False: False
pernoite True: True
min 120 ok=False: False
excluido GRU=True: True
```

- [ ] **Step 3: Verificar `bookavel_direto` (caso positivo sintético + amostra real)**

Run:
```bash
. .venv/bin/activate && python3 -c "
import json
from filters import bookavel_direto
# caso positivo sintético: vendedor == companhia operadora
pos = {'booking_options':[{'together':{'book_with':'LATAM'}}]}
print('direto (espera LATAM):', bookavel_direto(pos, {'LATAM','LOT'}))
# caso real do sample: só OTAs (eDreams/martiGO), sem companhia -> None
real = json.load(open('samples/booking.json'))
print('direto real (espera None):', bookavel_direto(real, {'LATAM','LOT','Lufthansa'}))
"
```
Expected:
```
direto (espera LATAM): LATAM
direto real (espera None): None
```

- [ ] **Step 4: Commit** (pule se git não inicializado)

```bash
git add filters.py
git commit -m "feat: funções de filtro (conexão, pernoite, excluídos, compra direta)"
```

---

### Task 4: Orquestração do pipeline

**Files:**
- Create: `search.py`

**Interfaces:**
- Consumes: `serpapi_client` (Task 2), `filters` (Task 3), `config` (Task 1).
- Produces:
  - `buscar_itinerarios() -> tuple[list[dict], bool]` — lista de itinerários (cada um: `{"preco", "duracao_total", "perna_ida", "perna_volta", "comprar_com", "companhias"}`) ordenada por `preco` crescente, e um booleano `teto_atingido`.

- [ ] **Step 1: Criar `search.py`**

```python
import config
from serpapi_client import (
    buscar_idas,
    buscar_voltas,
    buscar_booking_options,
    normalizar_perna,
)
from filters import perna_valida, bookavel_direto


def _grupos(resultado):
    return (resultado.get("best_flights") or []) + (resultado.get("other_flights") or [])


def buscar_itinerarios():
    encontrados = []
    idas_exploradas = 0

    for grupo_ida in _grupos(buscar_idas()):
        if idas_exploradas >= config.MAX_IDAS_EXPLORADAS:
            break

        token = grupo_ida.get("departure_token")
        if not token:
            continue

        perna_ida = normalizar_perna(grupo_ida)
        if not perna_valida(perna_ida, config.AEROPORTOS_EXCLUIDOS, config.MIN_CONEXAO_MIN):
            continue

        idas_exploradas += 1

        for grupo_volta in _grupos(buscar_voltas(token)):
            perna_volta = normalizar_perna(grupo_volta)
            if not perna_valida(perna_volta, config.AEROPORTOS_EXCLUIDOS, config.MIN_CONEXAO_MIN):
                continue

            booking_token = grupo_volta.get("booking_token")
            if not booking_token:
                continue

            companhias = (
                {s["companhia"] for s in perna_ida["segmentos"]}
                | {s["companhia"] for s in perna_volta["segmentos"]}
            )
            direto = bookavel_direto(buscar_booking_options(booking_token), companhias)
            if not direto:
                continue

            encontrados.append({
                "preco": grupo_volta.get("price", 0),
                "duracao_total": grupo_volta.get("total_duration", 0),
                "perna_ida": perna_ida,
                "perna_volta": perna_volta,
                "comprar_com": direto,
                "companhias": sorted(c for c in companhias if c),
            })

            if len(encontrados) >= config.MAX_RESULTADOS:
                encontrados.sort(key=lambda it: it["preco"])
                return encontrados, False

    encontrados.sort(key=lambda it: it["preco"])
    teto_atingido = len(encontrados) < config.MAX_RESULTADOS and idas_exploradas >= config.MAX_IDAS_EXPLORADAS
    return encontrados, teto_atingido
```

- [ ] **Step 2: Verificar importação do módulo**

Run:
```bash
. .venv/bin/activate && python3 -c "import search; print('ok', hasattr(search, 'buscar_itinerarios'))"
```
Expected: `ok True`

- [ ] **Step 3: Commit** (pule se git não inicializado)

```bash
git add search.py
git commit -m "feat: orquestração do pipeline de busca"
```

---

### Task 5: Saída (terminal + JSON) e ponto de entrada

**Files:**
- Create: `output.py`
- Create: `main.py`

**Interfaces:**
- Consumes: lista de itinerários (Task 4), `config` (Task 1).
- Produces:
  - `imprimir_tabela(itinerarios) -> None`
  - `salvar_json(itinerarios, caminho) -> None`
  - `main()` — ponto de entrada executável.

- [ ] **Step 1: Criar `output.py`**

```python
import json


def _rota(perna):
    segmentos = perna["segmentos"]
    if not segmentos:
        return "?"
    codigos = [s["de"] for s in segmentos] + [segmentos[-1]["para"]]
    return " > ".join(codigos)


def _conexoes(perna):
    if not perna["conexoes"]:
        return "direto"
    return ", ".join(f"{c['aeroporto']} ({c['duracao_min']}min)" for c in perna["conexoes"])


def imprimir_tabela(itinerarios):
    if not itinerarios:
        print("Nenhum itinerário encontrado com os critérios.")
        return
    for i, it in enumerate(itinerarios, 1):
        print(f"{i:>2}. {it['preco']:>9} {''}  | {it['duracao_total']} min total | comprar com: {it['comprar_com']}")
        print(f"     ida:   {_rota(it['perna_ida'])}  | conexões: {_conexoes(it['perna_ida'])}")
        print(f"     volta: {_rota(it['perna_volta'])}  | conexões: {_conexoes(it['perna_volta'])}")
        print()


def salvar_json(itinerarios, caminho):
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(itinerarios, f, ensure_ascii=False, indent=2)
```

- [ ] **Step 2: Criar `main.py`**

```python
import config
from search import buscar_itinerarios
from output import imprimir_tabela, salvar_json


def main():
    if not config.SERPAPI_API_KEY:
        raise SystemExit("Defina a variável de ambiente SERPAPI_API_KEY.")

    itinerarios, teto_atingido = buscar_itinerarios()
    imprimir_tabela(itinerarios)

    caminho = f"resultados_{config.ORIGEM}_{config.DESTINO}_{config.DATA_IDA}.json"
    salvar_json(itinerarios, caminho)
    print(f"Salvo em {caminho}")

    if teto_atingido:
        print(
            f"Aviso: teto de {config.MAX_IDAS_EXPLORADAS} idas exploradas atingido; "
            f"menos de {config.MAX_RESULTADOS} itinerários encontrados."
        )


if __name__ == "__main__":
    main()
```

- [ ] **Step 3: Verificar a saída com dados sintéticos (sem rede)**

Run:
```bash
. .venv/bin/activate && python3 -c "
from output import imprimir_tabela, salvar_json
it = [{'preco':5000,'duracao_total':1500,'comprar_com':'LATAM','companhias':['LATAM'],
'perna_ida':{'segmentos':[{'de':'POA','para':'GRU'},{'de':'GRU','para':'KRK'}],'conexoes':[{'aeroporto':'GRU','duracao_min':150}]},
'perna_volta':{'segmentos':[{'de':'KRK','para':'GRU'},{'de':'GRU','para':'POA'}],'conexoes':[{'aeroporto':'GRU','duracao_min':180}]}}]
imprimir_tabela(it); salvar_json(it,'/tmp/teste_saida.json'); print('json ok')
"
```
Expected: imprime a tabela com a linha do voo, escalas de ida/volta e `comprar com: LATAM`, depois `json ok`.

- [ ] **Step 4: Execução end-to-end real**

Run:
```bash
. .venv/bin/activate && export SERPAPI_API_KEY=... && python3 main.py
```
Expected: imprime até 10 itinerários ordenados por preço crescente, todos com `comprar com:` preenchido, e `Salvo em resultados_POA_KRK_2026-08-01.json`. Abrir o JSON e conferir que cada itinerário tem ida e volta com conexões ≥120min, sem pernoite e sem GIG/CGH.

- [ ] **Step 5: Commit** (pule se git não inicializado)

```bash
git add output.py main.py
git commit -m "feat: saída em tabela/JSON e ponto de entrada"
```

---

## Notas de verificação do plano (self-review)

- **Cobertura do spec:** configuração (Task 1), fluxo de 3 chamadas e tokens (Task 2), todos os filtros incl. pernoite por dia de calendário e compra direta (Task 3), estratégia econômica + teto + ordenação por preço (Task 4), saída tabela+JSON e aviso de teto (Task 5). Estrutura de módulos do spec respeitada (`config`, `serpapi_client`, `filters`, `search`, `output`, `main`); `tests/` omitido conforme spec.
- **Consequência do `sort_by=1`** documentada no spec; o pipeline itera na ordem da API e ordena por preço só na exibição — comportamento esperado.
- **Confirmado contra resposta real (Task 2):** os grupos de voltas carregam `booking_token` no nível do grupo; `booking_options` **não** tem campo booleano de "é companhia" — o vendedor é só a string `book_with`. Por isso `bookavel_direto` detecta compra direta exclusivamente por correspondência de nome entre `book_with` e as companhias operadoras do voo. Em algumas amostras o `best_flights` vem vazio e os resultados estão em `other_flights` (o código já une os dois).
