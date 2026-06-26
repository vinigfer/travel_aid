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
