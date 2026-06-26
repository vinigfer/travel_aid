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


def _chave_itinerario(perna_ida, perna_volta, preco):
    def horarios(p):
        return tuple((s["de"], s["para"], s["partida"], s["chegada"]) for s in p["segmentos"])
    return (horarios(perna_ida), horarios(perna_volta), preco)


def buscar_itinerarios():
    encontrados = []
    vistos = set()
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

            preco = grupo_volta.get("price", 0)
            chave = _chave_itinerario(perna_ida, perna_volta, preco)
            if chave in vistos:
                continue
            vistos.add(chave)

            encontrados.append({
                "preco": preco,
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
