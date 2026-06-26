import json

import config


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
        print(f"{i:>2}. {it['preco']:>9} {config.MOEDA} | {it['duracao_total']} min total | comprar com: {it['comprar_com']}")
        print(f"     ida:   {_rota(it['perna_ida'])}  | conexões: {_conexoes(it['perna_ida'])}")
        print(f"     volta: {_rota(it['perna_volta'])}  | conexões: {_conexoes(it['perna_volta'])}")
        print()


def salvar_json(itinerarios, caminho):
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(itinerarios, f, ensure_ascii=False, indent=2)
