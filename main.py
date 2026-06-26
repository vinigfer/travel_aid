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
