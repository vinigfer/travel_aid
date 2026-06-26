# Buscador de voos (SerpApi) — Design

**Data:** 2026-06-25
**Status:** Aprovado para planejamento

## Objetivo

Script em Python que encontra os melhores itinerários de ida-e-volta para uma
rota, aplicando filtros pessoais de qualidade (sem conexões ruins, sem pernoites,
compráveis direto na companhia aérea) e devolve os 10 primeiros itinerários
válidos, ordenados do mais barato ao mais caro, no terminal e em um arquivo JSON.

Usa o **SerpApi SDK for Python** (engine `google_flights`).

## Decisões tomadas no brainstorming

- **Provedor/API:** SerpApi, SDK oficial de Python.
- **Pernoite (regra escolhida):** uma conexão é "pernoite" e deve ser rejeitada
  quando o voo seguinte **parte em dia de calendário posterior** ao dia de
  chegada do voo anterior. Aplica-se a cada conexão de cada perna.
- **Sem intermediários:** manter o itinerário apenas se as booking options
  contiverem ao menos uma opção com `airline: true` (compra direta na companhia).
- **Estratégia de custo:** econômica — iterar e parar assim que juntar 10
  itinerários válidos, com teto de exploração para limitar o número de chamadas.
- **Ordenação na API:** `sort_by=1` (top flights).
- **Ordenação do resultado final:** por preço total crescente (terminal e JSON).
- **Saída:** tabela no terminal **e** arquivo JSON (não CSV).
- **Testes:** fora de escopo nesta versão; a estrutura modular é mantida para
  facilitar testes futuros.

## Realidade técnica: fluxo de tokens (ida-e-volta)

Ida-e-volta (`type=1`) no SerpApi é um fluxo de 3 níveis de chamadas:

1. **Busca de ida** → opções de ida, cada uma com `departure_token` e preço
   estimado de ida-e-volta.
2. **Busca de volta** (1 chamada por ida escolhida, passando `departure_token`)
   → opções de volta, cada uma com `booking_token` e o preço total real.
3. **Booking options** (1 chamada por itinerário completo, passando
   `booking_token`) → indica se há compra direta na companhia (`airline: true`).

Um itinerário completo verificado custa, portanto, até 3 chamadas. A estratégia
econômica e o teto `MAX_IDAS_EXPLORADAS` mantêm o custo limitado.

### Consequência conhecida do `sort_by=1`

Como a iteração segue a ordem "top flights" do Google (não preço) e para no 10º
itinerário válido, o resultado são "os 10 primeiros válidos na ordem do Google",
depois reordenados por preço apenas para exibição. **Não são necessariamente os
10 mais baratos do universo de voos.** Para isso seria preciso `sort_by=2`.
Decisão consciente do usuário.

## Configuração (variáveis no topo)

```python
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
SORT_BY              = 1                # 1=top flights (ordem da API)
# SERPAPI_API_KEY vem de variável de ambiente, nunca hardcoded
```

## Pipeline / algoritmo

1. **Busca de ida** com filtros aplicados na API para reduzir custo:
   - `departure_id=ORIGEM`, `arrival_id=DESTINO`, `type=1`
   - `outbound_date=DATA_IDA`, `return_date=DATA_VOLTA`
   - `exclude_conns=AEROPORTOS_EXCLUIDOS`
   - `layover_duration="120,1440"` (mín. 2h na API; máx. alto = 24h, já que a
     regra de "sem pernoite" é por dia de calendário, não por duração)
   - `sort_by=SORT_BY`, `currency=MOEDA`, `travel_class=CLASSE`, `adults=ADULTOS`
2. **Para cada ida** (na ordem retornada, até `MAX_IDAS_EXPLORADAS`):
   - Valida a perna de ida no cliente: sem aeroporto excluído, ≥2h por conexão,
     sem pernoite.
   - **Busca de volta** (com `departure_token`) usando os mesmos filtros.
   - **Para cada volta** válida (validada no cliente da mesma forma):
     - Monta o itinerário completo (ida+volta, preço total, `booking_token`).
     - **Booking options** → mantém apenas se houver opção `airline: true`;
       guarda o nome da companhia para exibir.
     - Acumula. **Se atingir `MAX_RESULTADOS` (10) → encerra todo o processo.**
3. Ordena os ≤10 itinerários por preço total crescente e gera a saída.

Se o teto `MAX_IDAS_EXPLORADAS` se esgotar antes de juntar 10, exibe os que
foram encontrados e avisa que o teto foi atingido.

## Filtros (detalhe)

- **Excluir conexões:** `exclude_conns` na API **e** checagem no cliente dos
  códigos de aeroporto de cada conexão (defesa dupla).
- **Mín. 2h por conexão:** validado em *cada* conexão da ida e da volta.
- **Sem pernoite:** rejeita a conexão se o voo seguinte parte em dia de
  calendário posterior ao da chegada do voo anterior (regra escolhida).
- **Sem intermediários:** mantém o itinerário apenas se `booking_options` tiver
  ao menos uma opção com `airline: true`.

## Saída

- **Terminal:** tabela legível com: `#`, preço total, companhias, duração total,
  nº de escalas, escalas (aeroporto + duração da conexão), "comprar direto com".
- **Arquivo JSON:** detalhes completos de cada itinerário (pernas, voos,
  escalas, preços, opção de compra direta). Nome:
  `resultados_<origem>_<destino>_<data_ida>.json`.

## Estrutura de código

Módulos pequenos, de responsabilidade única:

- `config.py` — variáveis de configuração.
- `serpapi_client.py` — invólucro fino do SDK: `buscar_idas()`,
  `buscar_voltas(departure_token)`, `buscar_booking_options(booking_token)`.
- `filters.py` — funções puras: `tem_aeroporto_excluido()`, `conexao_min_ok()`,
  `tem_pernoite()`, `bookavel_direto()`.
- `search.py` — orquestra o pipeline.
- `output.py` — tabela no terminal + escrita do JSON.
- `main.py` — ponto de entrada.

(Sem `tests/` nesta versão; funções de filtro são puras para permitir testes
posteriores sem rede.)

## Fora de escopo

- Testes automatizados (versão futura).
- Multi-cidade (`type=3`) e só-ida (`type=2`).
- Bagagem, emissões, filtros de horário de partida/chegada.
- Cache/persistência entre execuções.
```
