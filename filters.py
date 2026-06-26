def tem_aeroporto_excluido(perna, excluidos):
    return any(c["aeroporto"] in excluidos for c in perna["conexoes"])


def conexao_min_ok(perna, min_min):
    return all(c["duracao_min"] >= min_min for c in perna["conexoes"])


def tem_pernoite(perna):
    # Regra: pernoite se o voo seguinte parte em dia de calendário posterior
    # ao da chegada do voo anterior. Datas ISO "YYYY-MM-DD" comparam
    # corretamente como string.
    # Pré-condição: tempos estão no formato "YYYY-MM-DD HH:MM" separados por
    # espaço (garantido por serpapi_client.normalizar_perna), portanto
    # split(" ")[0] extrai corretamente a parte da data.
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
    # Matching por subconjunto de tokens (palavras inteiras) para evitar
    # falsos positivos com nomes curtos (ex.: "LOT" não deve casar com "Lots of Travel").
    companhias = {_normalizar_nome(c) for c in companhias_do_voo if c}
    for opcao in booking_result.get("booking_options", []):
        o = opcao.get("together") or opcao.get("departing") or opcao
        book_with = o.get("book_with", "")
        if not book_with:
            continue
        vendedor = _normalizar_nome(book_with)
        tokens_vendedor = set(vendedor.split())
        for c in companhias:
            tokens_c = set(c.split())
            if not tokens_c:
                continue
            if vendedor == c or tokens_c <= tokens_vendedor or tokens_vendedor <= tokens_c:
                return book_with
    return None
