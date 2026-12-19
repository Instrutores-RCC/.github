# Sigilo por cargo

Todo instrutor lê o código dos repositórios da org, porque precisa disso para trabalhar. Então **conteúdo restrito por cargo não entra no git**: nem em arquivo, nem em issue, nem em PR, nem em print. Ele mora no Firestore ou na planilha, e quem barra é a regra de lá.

Hoje são restritos por cargo (decisão do lider-dev, 19/12/2026): as aulas restritas do System, as abas do Ministério e tudo da Central do Ministério. A matriz completa está na spec `docs/specs/2026-12-19-sigilo-por-cargo` da `central-dev`.

## O portão no PR

Todo repositório que usa o `pr-padrao.yml` roda `scripts/sigilo.py` deste repositório no PR. Ele falha quando o PR adiciona:

- uma linha que começa com `[sigilo: <cargo>]`. Todo conteúdo restrito começa com essa linha onde ele mora, então copiar o texto para um arquivo trava o PR;
- uma linha cujo hash está em `marcadores_sha256` do `sigilo.json` do repositório;
- um arquivo num caminho de `proibidos` do `sigilo.json`;
- exportação de planilha (`.csv`, `.tsv`, `.xlsx`, `.xls`, `.ods`), fora dos caminhos de `permitidos`.

BBCode (`.bb`, `.bbcode`) só gera aviso: confira que não é conteúdo restrito.

O erro diz o arquivo, nunca a linha restrita.

## `sigilo.json` (opcional, na raiz do repositório)

```json
{
  "proibidos": ["dados/real/*"],
  "permitidos": ["testes/*"],
  "marcadores_sha256": []
}
```

Para marcar um trecho, o lider-dev roda na própria máquina `python3 scripts/sigilo.py --marcador "linha do conteúdo restrito"` e põe só o hash no arquivo. O texto nunca vai para o git. A linha precisa ter 20 caracteres ou mais, e a comparação ignora maiúsculas e espaços a mais.

## Caiu no portão?

Tire o arquivo ou a linha do PR. Se o conteúdo já foi para a `main`, avise o lider-dev em privado: não apague em PR público, porque o histórico continua com o texto.

## O que o portão não pega

Texto restrito reescrito com outras palavras. Para isso vale a revisão do PR.
