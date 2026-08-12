# GeoResolve

Protótipo experimental de recuperação de endereços para geocodificação com dados abertos.

**Repositório:** [github.com/feromes/GeoResolve](https://github.com/feromes/GeoResolve)

O objetivo imediato é a Sprint 0 da PCC5978: acrescentar uma ferramenta de
geocodificação ao agente fornecido na disciplina. O protótipo usa uma pequena
amostra do Cadastro Fiscal de São Paulo e mantém o mecanismo de busca separado
do agente para que possa ser testado sem Ollama.

## Problema

Endereços reais raramente chegam em uma forma única e padronizada. Abreviações,
acentos ausentes, erros de digitação, CEP incompleto e alterações na ordem dos
componentes dificultam a ligação entre um texto informado pelo usuário e um
registro que possua coordenadas conhecidas. Geocodificadores completos resolvem
esse problema com grandes bases, parsers, índices e regras de ranking; para a
atividade, investigamos uma versão pequena, local e reproduzível desse fluxo.

O GeoResolve separa duas responsabilidades:

1. o mecanismo de recuperação normaliza a consulta e classifica candidatos;
2. a LLM interpreta o pedido em linguagem natural, decide quando geocodificar e
   apresenta o resultado da ferramenta ao usuário.

## Por que uma LLM local?

A LLM não inventa coordenadas nem substitui o índice de endereços. Ela funciona
como orquestradora das ferramentas do agente. O uso local com Ollama foi escolhido
porque segue a arquitetura apresentada na disciplina e oferece execução offline,
maior controle sobre os dados enviados ao modelo, custo marginal baixo para
experimentos repetidos e reprodutibilidade sem depender de uma API comercial.
Nesta Sprint, o modelo utilizado é o `qwen3.5:0.8b`.

## O que foi alterado no agente da disciplina

A nova função recebe um endereço livre, consulta o mecanismo local e devolve até
cinco candidatos em JSON:

```python
@tool
def geocode_address(address: str) -> str:
    """Find likely geographic coordinates for an address in Sao Paulo."""
    candidates = get_address_geocoder().search(address, limit=5)
    return json.dumps(
        {"query": address, "candidates": candidates},
        ensure_ascii=False,
    )
```

Ela foi registrada entre as ferramentas disponíveis para o agente:

```python
tools = [
    current_time,
    word_count,
    geocode_address,
    read_and_analyze_mqtt,
]
```

O `SYSTEM_PROMPT` também passou a informar quando utilizá-la:

```python
"Use geocode_address when the user asks to locate an address "
"or obtain coordinates."
```

Assim, uma pergunta como `Qual é a latitude e longitude da Rua São Caetano, 27?`
faz o Qwen selecionar autonomamente `geocode_address`, receber os candidatos e
formular a resposta final.

## Estrutura

- `pcc5978_agent.py`: agente da disciplina com a nova ferramenta;
- `georesolve/geocoder.py`: busca local de candidatos;
- `scripts/prepare_sample.py`: gera uma amostra deduplicada da base integral;
- `data/address_sample.csv`: amostra local, não versionada;
- `tests/`: testes do mecanismo de busca;
- `evaluate.py`: benchmark reproduzível com endereços degradados;
- `notebooks/georesolve_experiments.ipynb`: consultas e experimentos interativos;
- `docs/DATA_SOURCES_BR.md`: catálogo de bases públicas brasileiras e plano de ingestão;
- `docs/BENCHMARK_STRATEGY.md`: fontes independentes e protocolo de avaliação;
- `data/catalog/datasets_br.csv`: inventário tabular das fontes pesquisadas;
- `DECISIONS.md`: escopo congelado da Sprint 0.

## Preparação rápida

1. Crie e ative um ambiente virtual.
2. Instale `requirements.txt`.
3. Instale o [Ollama](https://ollama.com/download) e baixe os modelos:
   `ollama pull qwen3.5:0.8b` e `ollama pull nomic-embed-text`.
4. Baixe a [base pública compactada](https://github.com/geoinfo-smdu/cadastro-fiscal/blob/master/antigo_arrumar/resultados/sao-paulo-address-IPTU-2021.csv.zip),
   descompacte o CSV e gere a amostra local:

   ```bash
   python scripts/prepare_sample.py /caminho/sao-paulo-address-IPTU-2021.csv data/address_sample.csv --size 20000
   ```

5. Inicie o Ollama com `./scripts/start_ollama.sh` no macOS ou `ollama serve`.
6. Coloque pelo menos um PDF em `pdfs/` caso queira usar a ferramenta RAG.
7. Execute `.venv/bin/python pcc5978_agent.py`.

Para testar apenas o GeoResolve, sem Ollama:

```bash
python -m unittest discover -s tests -v
```

Para repetir a avaliação usada no resumo:

```bash
.venv/bin/python evaluate.py --addresses 50
```

Para abrir o notebook nesta máquina:

```bash
.venv/bin/jupyter lab notebooks/georesolve_experiments.ipynb
```

Para executar o agente completo, mantenha o Ollama aberto em um terminal e,
em outro, execute:

```bash
.venv/bin/python pcc5978_agent.py
```

## Validação funcional da Sprint 0

O teste reproduzível em `results/evaluation.json` contém 250 consultas:
50 endereços em cinco formas (original, sem acentos, sem CEP, ordem invertida
e erro simples de digitação). O protótipo obteve 100% Top-1 e Top-5, com tempo
médio de aproximadamente 57 ms. Esses números medem recuperação dentro da
amostra conhecida. Portanto, são uma verificação funcional e de robustez básica,
não um benchmark de generalização.

Aumentar apenas o número de registros dessa mesma amostra ajuda a medir escala e
latência, mas não remove esse viés. Uma avaliação comparável a geocodificadores
como Pelias exigirá um conjunto independente de consultas com coordenadas de
referência, cobertura geográfica equivalente e as mesmas métricas de distância,
Top-k, taxa de cobertura e tempo de resposta para todos os sistemas.

O levantamento de fontes nacionais e o desenho dessa próxima avaliação estão em
[`docs/DATA_SOURCES_BR.md`](docs/DATA_SOURCES_BR.md) e
[`docs/BENCHMARK_STRATEGY.md`](docs/BENCHMARK_STRATEGY.md). A recomendação atual
é construir o índice nacional em camadas (CNEFE, Faces de Logradouros, cadastros
municipais e OSM) e reservar ANP, CNES e municípios selecionados como conjuntos
independentes de referência.

## Fonte dos endereços

Cadastro fiscal da Prefeitura de São Paulo, processado no repositório público `geoinfo-smdu/cadastro-fiscal`.
