#!/usr/bin/env python3
"""
Prepara os documentos do painel a partir de oportunidades.json.

O painel e um artefato do Claude; o GitHub Actions nao consegue escrever
nele. Quem escreve e uma sessao Claude agendada, que roda este script e
depois manda os dois arquivos gerados para o banco do artefato.

Dois documentos, nao uma colecao com um documento por anuncio: so o
pipeline escreve, e sempre por inteiro, entao um documento por anuncio
custaria dezenas de leituras de versao a cada execucao sem nada em troca.

Uso:
    python3 sync_painel.py [destino]      # padrao: ./painel_docs
"""
import json
import sys
from pathlib import Path

ENTRADA = "oportunidades.json"
# Margem sob o limite de 1 MiB do banco do artefato.
LIMITE_BYTES = 700_000


def construir(payload: dict) -> tuple[dict, dict]:
    run = {
        "run":        payload.get("run"),
        "gerado_em":  payload.get("gerado_em"),
        "stats":      payload.get("stats", {}),
        "thresholds": payload.get("thresholds", {}),
    }
    lista = list(payload.get("arquivo", []))

    # Se o arquivo crescer demais, corta os mais antigos: a run corrente
    # e o que o painel abre, o arquivo e contexto.
    def tamanho(l):
        return len(json.dumps({"lista": l}, ensure_ascii=False).encode("utf-8"))

    cortados = 0
    while lista and tamanho(lista) > LIMITE_BYTES:
        lista.pop()          # ja vem ordenado do mais recente para o mais antigo
        cortados += 1

    if cortados:
        print(f"aviso: {cortados} registros antigos cortados por tamanho", file=sys.stderr)

    return run, {"lista": lista}


def main() -> int:
    destino = Path(sys.argv[1] if len(sys.argv) > 1 else "painel_docs")
    origem = Path(ENTRADA)

    if not origem.exists():
        print(f"erro: {ENTRADA} nao encontrado — rode o scraper antes", file=sys.stderr)
        return 1

    payload = json.loads(origem.read_text())
    run, anuncios = construir(payload)

    destino.mkdir(parents=True, exist_ok=True)
    (destino / "run.json").write_text(json.dumps(run, ensure_ascii=False, indent=2))
    (destino / "anuncios.json").write_text(json.dumps(anuncios, ensure_ascii=False, indent=2))

    print(f"run:       {run['run']}  ({run['stats'].get('oportunidades', 0)} oport, "
          f"{run['stats'].get('condicionais', 0)} cond)")
    print(f"arquivo:   {len(anuncios['lista'])} registros")
    print(f"gravado:   {destino / 'run.json'}")
    print(f"           {destino / 'anuncios.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
