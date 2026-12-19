"""Portão de sigilo: barra no PR o conteúdo restrito por cargo antes de ele entrar no git.

Spec: Instrutores-RCC/central-dev, docs/specs/2026-12-19-sigilo-por-cargo.

O GitHub não esconde pasta: quem lê o repositório lê tudo. Então o conteúdo restrito
(aulas restritas, abas e dados da Central do Ministério) mora no Firestore ou na planilha,
e este script falha o PR quando ele aparece no diff. Ele olha só o que o PR adiciona.

Uso:
    python3 sigilo.py BASE_SHA               confere BASE_SHA...HEAD no repositório atual
    python3 sigilo.py --marcador "texto"     mostra o sha256 de um trecho, para pôr no sigilo.json

Configuração opcional na raiz do repositório, `sigilo.json`:
    {
      "proibidos": ["dados/*.json"],         # glob de caminho que nunca entra
      "permitidos": ["testes/fixtures/*"],   # glob que pula a regra de extensão
      "marcadores_sha256": ["<hex>"]         # linha exclusiva do conteúdo restrito, só o hash
    }
O arquivo guarda o hash, nunca o texto. Só biblioteca padrão.
"""
import fnmatch
import hashlib
import json
import re
import subprocess
import sys

# Formatos que só servem para carregar dado de fora (exportação de planilha).
EXT_PROIBIDA = (".csv", ".tsv", ".xlsx", ".xls", ".ods")
# BBCode copiado do fórum: pode ser mensagem do kit ou fixture, então só avisa.
EXT_AVISO = (".bb", ".bbcode")
# Linha que abre todo conteúdo restrito onde ele mora: "[sigilo: capacitador]".
MARCA = re.compile(r"^\s*\[sigilo:\s*[a-z][a-z -]*\]", re.IGNORECASE)
MINIMO_MARCADOR = 20


def normaliza(linha):
    return " ".join(linha.lower().split())


def hash_de(linha):
    return hashlib.sha256(normaliza(linha).encode("utf-8")).hexdigest()


def casa(caminho, padroes):
    return any(fnmatch.fnmatch(caminho, p) for p in padroes)


def le_config(texto):
    if not texto:
        return {"proibidos": [], "permitidos": [], "marcadores_sha256": []}
    d = json.loads(texto)
    return {
        "proibidos": list(d.get("proibidos", [])),
        "permitidos": list(d.get("permitidos", [])),
        "marcadores_sha256": {h.lower() for h in d.get("marcadores_sha256", [])},
    }


def linhas_adicionadas(diff):
    """Do `git diff -U0`, devolve {arquivo: [linhas novas]}."""
    atual, saida = None, {}
    for l in diff.splitlines():
        if l.startswith("+++ "):
            atual = l[6:] if l.startswith("+++ b/") else None
            if atual:
                saida.setdefault(atual, [])
        elif l.startswith("+") and atual is not None:
            saida[atual].append(l[1:])
    return saida


def confere(arquivos, adicionadas, config):
    """Devolve (erros, avisos), cada um uma lista de (arquivo, mensagem). Nunca repete a linha restrita."""
    erros, avisos = [], []
    for a in arquivos:
        nome = a.lower()
        if casa(a, config["proibidos"]):
            erros.append((a, "caminho proibido pelo sigilo.json deste repositório"))
        elif nome.endswith(EXT_PROIBIDA) and not casa(a, config["permitidos"]):
            erros.append((a, "exportação de planilha não entra no git; dado fica na planilha"))
        elif nome.endswith(EXT_AVISO) and not casa(a, config["permitidos"]):
            avisos.append((a, "BBCode do fórum: confira que não é conteúdo restrito por cargo"))
    for a, linhas in adicionadas.items():
        if a == "sigilo.json":
            continue
        if any(MARCA.match(l) for l in linhas):
            erros.append((a, "tem a linha [sigilo: ...] do conteúdo restrito"))
        elif config["marcadores_sha256"] and any(
            len(normaliza(l)) >= MINIMO_MARCADOR and hash_de(l) in config["marcadores_sha256"] for l in linhas
        ):
            erros.append((a, "tem um trecho marcado como restrito no sigilo.json"))
    return erros, avisos


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout


def main(argv):
    if len(argv) == 3 and argv[1] == "--marcador":
        if len(normaliza(argv[2])) < MINIMO_MARCADOR:
            print(f"trecho curto demais: use uma linha com {MINIMO_MARCADOR} caracteres ou mais", file=sys.stderr)
            return 2
        print(hash_de(argv[2]))
        return 0
    if len(argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    base = argv[1]
    try:
        texto = open("sigilo.json", encoding="utf-8").read()
    except FileNotFoundError:
        texto = ""
    config = le_config(texto)
    arquivos = [a for a in git("diff", "--name-only", "--diff-filter=AMR", f"{base}...HEAD").splitlines() if a]
    adicionadas = linhas_adicionadas(git("diff", "-U0", "--no-color", f"{base}...HEAD"))
    erros, avisos = confere(arquivos, adicionadas, config)
    for a, m in avisos:
        print(f"::warning file={a}::{m}")
    for a, m in erros:
        print(f"::error file={a}::Sigilo: {m}. Leia docs/SIGILO.md do Instrutores-RCC/.github.")
    return 1 if erros else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
