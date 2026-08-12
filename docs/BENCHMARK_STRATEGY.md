# Estratégia de benchmark do GeoResolve

Revisada em **12 de agosto de 2026**.

## Resposta curta

Sim: comparar o GeoResolve apenas com outros geocodificadores é insuficiente. Se
Pelias, Nominatim ou outro serviço discorda, não sabemos automaticamente qual
está certo. Esse experimento mede **concordância entre sistemas**, não precisão.

O benchmark correto usa consultas reais com coordenadas de referência obtidas de
forma independente. Todos os geocodificadores recebem a mesma consulta, e o erro
de cada resposta é medido contra essa referência.

## Quatro trilhas de avaliação

### A. Teste funcional interno

É o teste já existente no projeto: retirar um endereço do próprio índice,
degradá-lo e verificar se ele volta ao Top-1/Top-5.

Serve para regressão, robustez a acentos/CEP/ordem e latência. Não mede
generalização nem qualidade das coordenadas.

### B. Verdade-terreno operacional independente

Usar cadastros de estabelecimentos com endereço e coordenadas coletadas por outra
operação administrativa. As duas melhores fontes nacionais encontradas são ANP e
CNES.

### C. Verdade-terreno cadastral municipal reservada

Selecionar pontos de endereço de municípios do catálogo AddressForAll que não
entrem no índice. Essa trilha mede endereços prediais em cidades com cadastro
detalhado.

### D. Comparação entre geocodificadores

Executar GeoResolve, Pelias, Nominatim e geocodebr sobre os mesmos conjuntos B e
C. A coordenada oficial/reservada é a referência; os outros geocodificadores são
sistemas avaliados, nunca árbitros.

## Fontes candidatas de verdade-terreno

### 1. ANP — postos de combustíveis e revendedores de GLP

A [API de Revendedores da ANP](https://www.gov.br/anp/pt-br/centrais-de-conteudo/paineis-dinamicos-da-anp/paineis-dinamicos-do-abastecimento/painel-dinamico-de-relatorio-de-revenda)
publica dados cadastrais, endereço e coordenadas geográficas quando disponíveis:

- `https://revendedoresapi.anp.gov.br/v1/combustivel`
- `https://revendedoresapi.anp.gov.br/v1/glp`
- [documentação Swagger](https://revendedoresapi.anp.gov.br/swagger/index.html)

Por que é promissora:

- cobertura nacional e endereços operacionais reais;
- identificadores estáveis como CNPJ;
- coordenadas obtidas em fiscalização ou declaradas voluntariamente pelo
  revendedor por procedimento próprio da ANP.

Filtros necessários:

- manter somente registros ativos, com latitude/longitude válidas;
- rejeitar `(0, 0)`, centroides repetidos e pontos fora do município declarado;
- remover duplicatas e unidades com endereço incompleto;
- criar uma amostra manual estratificada para estimar a taxa de erro da própria
  referência.

Status recomendado: **primeiro benchmark nacional**.

### 2. CNES — estabelecimentos de saúde

O [CNES](https://dadosabertos.saude.gov.br/dataset/cnes-cadastro-nacional-de-estabelecimentos-de-saude)
é o cadastro oficial de estabelecimentos de saúde. O recurso nacional de
[estabelecimentos em XML](https://dadosabertos.saude.gov.br/dataset/cnes-cadastro-nacional-de-estabelecimentos-de-saude/resource/4600a142-12c4-4c1c-ae5c-ffcb0cc71e59)
é atualizado periodicamente. A documentação do CNES confirma campos de endereço,
latitude e longitude e a obrigatoriedade de localização geográfica.

Limitação importante: a
[orientação oficial de geolocalização](https://wiki.datasus.gov.br/cnes/index.php/Como_informar_a_localiza%C3%A7%C3%A3o_geogr%C3%A1fica_do_estabelecimento)
permite preenchimento manual ou seleção em mapa e informa que, na ausência de
coordenada, a visualização pode abrir no centro do município. Isso exige filtros
contra centroides e uma auditoria amostral.

Status recomendado: **segundo benchmark nacional**, após saneamento.

### 3. Catálogo de Escolas — Inep

O [Catálogo de Escolas](https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/inep-data/catalogo-de-escolas)
reúne endereços de mais de 226 mil escolas e permite exportação. Há coordenadas
no cadastro educacional, mas o esquema do arquivo exportado vigente precisa ser
confirmado antes de promovê-lo a verdade-terreno.

Status recomendado: **candidato em validação**. Se o export trouxer endereço e
coordenadas, aplicar os mesmos testes espaciais de ANP/CNES e investigar como as
coordenadas foram obtidas.

### 4. Pontos municipais reservados

O catálogo do [AddressForAll](https://www.addressforall.org/pt/downloads/) tem
pontos de endereço para cidades como Belo Horizonte, Contagem, Porto Alegre,
Manaus, Teresina, Maringá, Toledo, Rio de Janeiro, Pelotas, Campinas, Guarulhos,
Itanhaém, Jundiaí, Santos, São Bernardo do Campo e São Vicente.

Para o primeiro conjunto público, priorizar licenças explícitas, por exemplo
Belo Horizonte, Contagem e Porto Alegre (CC0 no catálogo). Escolher pelo menos
uma capital e cidades médias de regiões distintas.

Regra: um município reservado para teste não pode ser ingerido por outra rota.
Se o índice usar Overture, OpenAddresses ou AddressForAll, a proveniência precisa
ser filtrada para excluir a mesma fonte municipal.

Status recomendado: **benchmark cadastral de alta precisão**.

## O que não foi encontrado

Não foi localizado um benchmark público, nacional e maduro de **consultas de
usuários brasileiros** com endereço digitado livremente, coordenada confirmada e
licença clara. Logs reais de entregas, deslocamentos ou buscas normalmente
contêm dados pessoais e não devem ser publicados sem base legal e anonimização.

ANP, CNES e cadastros municipais fornecem endereços reais, mas ainda são textos
cadastrais relativamente organizados. Para simular consultas humanas, pode-se:

1. manter a forma cadastral original como trilha “limpa”;
2. aplicar perturbações reproduzíveis como trilha “ruidosa”;
3. futuramente coletar um pequeno conjunto consentido, sem nomes de pessoas, com
   localização confirmada em campo.

## Barreira contra vazamento

Antes de cada execução, congelar dois manifestos:

- `index_manifest`: tudo que o geocodificador pode consultar;
- `benchmark_manifest`: origem das consultas e coordenadas de referência.

O teste deve falhar se houver igualdade de `source_id`, hash de arquivo ou
identificador de registro entre os manifestos. Também é preciso detectar
dependência indireta, por exemplo:

- CNEFE → AddressForAll → Overture;
- cadastro municipal → AddressForAll/OpenAddresses → Pelias;
- OSM → Nominatim/Pelias/Overture.

Compartilhar o mesmo **endereço do mundo real** não é vazamento por si só; usar a
mesma observação ou coordenada de origem nos dois lados é.

## Protocolo mínimo

### Amostragem

- no mínimo 10 mil registros válidos para a primeira rodada;
- estratificar por UF, capital/interior, urbano/rural e qualidade da coordenada;
- limitar a contribuição de um único município;
- publicar a semente e os critérios de inclusão/exclusão;
- auditar manualmente uma amostra estratificada antes de chamar a base de
  “verdade-terreno”.

### Consultas

Executar as mesmas versões para todos os sistemas:

1. endereço completo original;
2. sem CEP;
3. sem acentos e com abreviações;
4. ordem livre dos componentes;
5. um erro de digitação plausível;
6. versão incompleta, sem bairro ou complemento.

### Métricas

- cobertura: proporção que retorna uma coordenada válida;
- distância geodésica mediana, P90 e P95;
- proporção dentro de 25 m, 50 m, 100 m, 500 m e 1 km;
- Top-1 e Top-5, quando o sistema retorna candidatos;
- acerto de município, CEP, logradouro e número;
- latência mediana/P95 e erros por lote;
- métricas separadas por UF, densidade, área urbana/rural e nível de ruído.

Não usar apenas a média: poucos erros de centenas de quilômetros podem ser
escondidos por uma maioria de casos fáceis.

## Como comparar com Pelias

O [Pelias](https://github.com/pelias/pelias) normalmente combina OpenStreetMap,
OpenAddresses, Who's On First e GeoNames, além de interpolação. Há dois
experimentos diferentes:

1. **sistema completo**: cada geocodificador usa suas fontes usuais; mede o produto
   real, incluindo cobertura;
2. **mesmos dados**: GeoResolve e Pelias recebem o mesmo snapshot; mede parser,
   índice, ranking e interpolação.

Os dois são válidos, mas respondem perguntas diferentes e não devem ser misturados
na mesma tabela.

O [geocodebr/Ipea](https://github.com/ipea/geocodebr), baseado no CNEFE, é outro
comparador especialmente relevante. Com a mesma base, ele ajuda a avaliar a
qualidade do mecanismo do GeoResolve sem confundir o resultado com diferenças de
cobertura.

## Plano recomendado

1. baixar e auditar a API da ANP;
2. produzir `benchmark_anp_v1` com registros válidos e rastreáveis;
3. repetir com CNES, mantendo os resultados separados;
4. reservar dois ou três cadastros municipais de licença explícita;
5. adaptar `evaluate.py` para métricas de distância e estratos;
6. só então comparar GeoResolve, geocodebr, Pelias e Nominatim.

O resultado será mais defensável do que aumentar indefinidamente o atual teste de
20 mil registros: escala e latência continuam importantes, mas a base independente
é o que permite falar em **precisão**.
