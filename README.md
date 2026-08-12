# GeoResolve

Protótipo experimental de recuperação de endereços para geocodificação com dados abertos.

O objetivo imediato é a Sprint 0 da PCC5978: acrescentar uma ferramenta de geocodificação ao agente fornecido na disciplina. O protótipo usa uma pequena amostra do Cadastro Fiscal de São Paulo e mantém o mecanismo de busca separado do agente para que possa ser testado sem Ollama.

## Estrutura

- `pcc5978_agent.py`: agente da disciplina com a nova ferramenta;
- `georesolve/geocoder.py`: busca local de candidatos;
- `scripts/prepare_sample.py`: gera uma amostra deduplicada da base integral;
- `data/address_sample.csv`: amostra local, não versionada;
- `tests/`: testes do mecanismo de busca;
- `evaluate.py`: benchmark reproduzível com endereços degradados;
- `notebooks/georesolve_experiments.ipynb`: consultas e experimentos interativos;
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

## Resultados da Sprint 0

O benchmark reproduzível em `results/evaluation.json` contém 250 consultas:
50 endereços em cinco formas (original, sem acentos, sem CEP, ordem invertida
e erro simples de digitação). O protótipo obteve 100% Top-1 e Top-5, com tempo
médio de aproximadamente 57 ms. Esses números medem recuperação dentro da
amostra conhecida e não representam ainda desempenho sobre endereços inéditos.

## Fonte dos endereços

Cadastro fiscal da Prefeitura de São Paulo, processado no repositório público `geoinfo-smdu/cadastro-fiscal`.
