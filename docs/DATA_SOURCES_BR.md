# Fontes públicas de endereços no Brasil

Levantamento para o GeoResolve, revisado em **12 de agosto de 2026**.

## Resumo executivo

É viável construir um geocodificador aberto com cobertura nacional. A combinação
mais promissora é:

1. **CNEFE 2022**, do IBGE, como camada nacional de pontos de endereço;
2. **Base de Faces de Logradouros 2022**, do IBGE, para ruas, faces e
   interpolação;
3. **cadastros municipais**, catalogados pelo AddressForAll, para corrigir e
   enriquecer localidades com dados melhores;
4. **OpenStreetMap** para vias, edifícios, pontos de interesse e atualização
   comunitária;
5. **edificações da Microsoft** como apoio geométrico onde faltarem construções.

O GeoResolve deve registrar a origem de cada registro. Overture, OpenAddresses e
AddressForAll são excelentes distribuidores, mas agregam fontes que podem também
aparecer no conjunto de teste. Sem proveniência, um benchmark pode ficar
contaminado sem que isso seja visível.

Os arquivos brutos são grandes e mutáveis, portanto não devem ser versionados no
Git. Este repositório guarda o catálogo, os endereços de download, as licenças
declaradas e a função recomendada de cada fonte. O catálogo tabular está em
[`data/catalog/datasets_br.csv`](../data/catalog/datasets_br.csv).

## Prioridades

| Fonte | Cobertura | Coordenadas | Melhor função | Prioridade |
|---|---|---:|---|---:|
| CNEFE 2022/IBGE | Brasil | Sim, pontos | índice nacional principal | 1 |
| Faces de Logradouros 2022/IBGE | Brasil | Sim, linhas | vias e interpolação | 1 |
| AddressForAll/cadastros municipais | Municípios selecionados | Varia | enriquecimento local | 1 |
| OpenStreetMap | Brasil/mundo | Sim | vias, edifícios e POIs | 2 |
| Microsoft Global ML Building Footprints | Brasil/mundo | Sim, polígonos | apoio geométrico | 2 |
| Overture Addresses | Brasil/mundo | Sim, pontos | distribuição normalizada | 2 |
| OpenAddresses | Brasil/mundo | Sim, pontos | catálogo e distribuição | 2 |
| CNPJ/RFB | Brasil | Não | nomes e endereços de empresas | 3 |
| DNE/Correios | Brasil | Não necessariamente | CEP e nomenclatura postal | Condicional |

## 1. CNEFE 2022 — IBGE

O [Cadastro Nacional de Endereços para Fins Estatísticos](https://www.ibge.gov.br/estatisticas/sociais/populacao/38734-cadastro-nacional-de-enderecos-para-fins-estatisticos.html)
é a fonte mais importante encontrada. A edição do Censo 2022 contém cerca de
111 milhões de endereços e, pela primeira vez, é 100% georreferenciada. Os campos
incluem UF, município, distrito, setor, quadra, face, tipo/título/nome de
logradouro, número, modificador, complementos, localidade, CEP, latitude,
longitude e espécie da unidade.

Downloads oficiais:

- [CSV por UF](https://ftp.ibge.gov.br/Cadastro_Nacional_de_Enderecos_para_Fins_Estatisticos/Censo_Demografico_2022/Arquivos_CNEFE/CSV/UF/);
- [CSV por município](https://ftp.ibge.gov.br/Cadastro_Nacional_de_Enderecos_para_Fins_Estatisticos/Censo_Demografico_2022/Arquivos_CNEFE/CSV/Municipio/);
- [GeoJSON por UF ou município](https://ftp.ibge.gov.br/Cadastro_Nacional_de_Enderecos_para_Fins_Estatisticos/Censo_Demografico_2022/Arquivos_CNEFE/GeoJSON/);
- [metodologia e dicionário do produto](https://www.ibge.gov.br/biblioteca/visualizacao/livros/liv102091.pdf).

Pontos fortes:

- cobertura nacional e coordenadas de pontos de endereço;
- coleta e atualização vinculadas ao Censo;
- classificação da qualidade da coordenada (`NV_GEO_COORD`);
- arquivos particionados por UF e município, facilitando pilotos.

Cuidados:

- a referência temporal é 2022; novos logradouros e mudanças de numeração
  precisarão de outras fontes;
- a precisão varia e deve ser estratificada por `NV_GEO_COORD`, área urbana/rural
  e espécie da unidade;
- os diretórios do IBGE declaram os arquivos públicos e a documentação do
  Overture registra o tema brasileiro derivado do IBGE como CC0. Antes de a SACi
  redistribuir um snapshot próprio, deve guardar a nota de licença e atribuição
  vigente na data da coleta.

Recomendação: usar como **camada nacional principal**, preservando o identificador
e todos os metadados de qualidade. Nunca usar as mesmas linhas como índice e como
verdade-terreno do benchmark.

## 2. Base de Faces de Logradouros 2022 — IBGE

A [Base de Faces de Logradouros](https://www.ibge.gov.br/geociencias/organizacao-do-territorio/malhas-territoriais/28971-base-de-faces-de-logradouros-do-brasil.html)
cobre todo o território brasileiro em SIRGAS 2000. Ela fornece geometrias lineares
e atributos como setor, quadra, face, tipo, título e nome do logradouro, além de
contagens de endereços residenciais e totais.

Downloads oficiais:

- [Shapefile por UF](https://geoftp.ibge.gov.br/recortes_para_fins_estatisticos/malha_de_setores_censitarios/censo_2022/base_de_faces_de_logradouros_versao_2022_censo_demografico/shp/);
- [JSON por UF](https://geoftp.ibge.gov.br/recortes_para_fins_estatisticos/malha_de_setores_censitarios/censo_2022/base_de_faces_de_logradouros_versao_2022_censo_demografico/json/).

Ela é especialmente útil para:

- recuperar o logradouro quando o número exato não estiver no índice;
- criar interpolação por face/quadra;
- validar se um ponto está próximo da via informada;
- apoiar cobertura em áreas onde os pontos de endereço forem incompletos.

O próprio IBGE alerta para nomes ausentes, divergentes ou desatualizados e para
discrepâncias posicionais em alguns locais. Portanto, a base complementa o CNEFE;
não substitui pontos de número predial.

## 3. AddressForAll e cadastros municipais

O [AddressForAll](https://www.addressforall.org/pt/) é uma organização sem fins
lucrativos que coleta, preserva, normaliza e distribui dados abertos de endereços.
O [catálogo de downloads](https://www.addressforall.org/pt/downloads/) registra
a fonte e a licença de cada pacote, com saídas filtradas como `geoaddress`,
`via`, `parcel`, `building` e `block`.

Exemplos já disponíveis com pontos de endereço (`geoaddress`):

| Município | Conteúdo relevante | Licença indicada no catálogo |
|---|---|---|
| Manaus/AM | endereços, vias, edifícios, lotes | obra governamental implícita; revisar |
| Cachoeiro de Itapemirim/ES | geoendereços urbanos e rurais | obra governamental implícita; revisar |
| Belo Horizonte/MG | pontos de endereço e vias | CC0 |
| Contagem/MG | geoendereços, vias e lotes | CC0 |
| Teresina/PI | geoendereços | obra governamental implícita; revisar |
| Maringá/PR | numeração predial | licença não explicitada; não redistribuir ainda |
| Toledo/PR | geoendereços, vias e quadras | obra governamental implícita; revisar |
| Rio de Janeiro/RJ | números de porta, vias, lotes e quadras | licença não explicitada; não redistribuir ainda |
| Pelotas/RS | geoendereços, lotes e vias | obra governamental implícita; revisar |
| Porto Alegre/RS | imóveis, bairros e eixos | CC0 |
| Brusque/SC | geoendereços e vias | obra governamental implícita; revisar |
| Campinas/SP | pontos de lotes e eixos | obra governamental implícita; revisar |
| Guarulhos/SP | endereços, bairros e logradouros | obra governamental implícita; revisar |
| Itanhaém/SP | geoendereços, lotes e vias | obra governamental implícita; revisar |
| Jundiaí/SP | números prediais, edifícios, lotes e vias | obra governamental implícita; revisar |
| Santos/SP | pontos de endereço | obra governamental implícita; revisar |
| São Bernardo do Campo/SP | pontos de endereço, lotes e eixos | obra governamental implícita; revisar |
| São Vicente/SP | pontos de endereço | obra governamental implícita; revisar |

Esta lista não é exaustiva. “Obra governamental implícita” e “unprecedented” são
rótulos do catálogo, não equivalem a uma licença permissiva explícita. Para uma
distribuição pública da SACi, a ingestão deve exigir uma licença confirmada e
armazenar sua evidência.

Recomendação: começar por pacotes **CC0 com `geoaddress`** e reservar uma ou mais
cidades exclusivamente para teste. Se um pacote for ingerido no índice, ele não
pode permanecer no conjunto de referência.

## 4. OpenStreetMap

O [OpenStreetMap](https://www.openstreetmap.org/) contém vias, endereços,
edificações, bairros e pontos de interesse. Os dados são distribuídos sob
[ODbL](https://www.openstreetmap.org/copyright), que exige atribuição e impõe
compartilhamento pela mesma licença em determinadas bases derivadas distribuídas.

Pontos fortes: atualização comunitária, cobertura de POIs e vias recentes,
detalhes úteis de edifícios e acessos. Limitação: cobertura de número predial e
qualidade variam muito entre municípios.

Recomendação: manter a camada OSM e seus derivados identificáveis e isolados no
pipeline de licenças. Isso evita misturar inadvertidamente obrigações ODbL com
camadas mais permissivas.

## 5. Overture Maps Addresses

O [tema de endereços do Overture](https://docs.overturemaps.org/guides/addresses/)
oferece um esquema uniforme e pontos provenientes de mais de 175 fontes. Em 2026,
o tema ainda está marcado como **Alpha**. A
[página de atribuição](https://docs.overturemaps.org/attribution/) informa que,
para o Brasil, os endereços são derivados do IBGE e distribuídos pelo
AddressForAll sob CC0.

Isso o torna uma alternativa conveniente de distribuição, mas não uma nova fonte
independente do CNEFE. Se o CNEFE/Overture estiver no índice, um teste criado a
partir do mesmo material terá vazamento.

## 6. OpenAddresses

O [OpenAddresses](https://github.com/openaddresses/openaddresses) cataloga e
processa fontes abertas de endereços, parcelas, edificações e eixos viários. Os
dados processados mantêm a licença de cada fonte original; apenas o catálogo de
fontes é CC0.

Recomendação: usar como catálogo/distribuidor e armazenar a URL, licença, data e
hash da fonte original. Não assumir uma única licença para todo o agregado.

## 7. Microsoft Global ML Building Footprints

O [Global ML Building Footprints](https://github.com/microsoft/GlobalMLBuildingFootprints)
publica polígonos de edificações detectadas em imagens, incluindo ampla cobertura
no Brasil, sob CDLA Permissive 2.0. Ele não contém endereço nem número predial.

Pode ajudar a:

- ajustar um ponto à edificação mais provável;
- identificar regiões edificadas sem bom mapeamento;
- detectar anomalias grosseiras, como coordenadas fora de qualquer construção.

Não deve ser usado como verdade-terreno de endereço.

## 8. CNPJ — Receita Federal

Os [dados abertos do CNPJ](https://www.gov.br/receitafederal/pt-br/acesso-a-informacao/dados-abertos/cadastros)
incluem endereço cadastral de estabelecimentos e podem gerar um grande corpus
nacional de nomes de empresas, logradouros, números, complementos, bairros,
municípios e CEPs. O [layout oficial](https://www.gov.br/receitafederal/dados/cnpj-metadados.pdf)
descreve os campos.

Não há coordenadas de referência. Portanto, o CNPJ é útil para testar parsing,
normalização e cobertura textual, mas não mede sozinho a precisão espacial.

## 9. DNE — Correios

O [Diretório Nacional de Endereços](https://www.correios.com.br/enviar/precisa-de-ajuda/guia-de-enderecamento/guia-de-enderecamento)
é a base postal oficial de CEPs e elementos de endereçamento. Os Correios o
descrevem como um banco **comercializado**, com mais de 900 mil registros.

É valioso para CEPs, nomes postais e validação, mas não é uma fonte aberta para
redistribuição. Só deve entrar num produto aberto se a SACi obtiver autorização
contratual compatível. Serviços gratuitos de consulta de CEP não transformam a
base subjacente em dados abertos.

## 10. Implementação relacionada: geocodebr/Ipea

O [geocodebr](https://github.com/ipea/geocodebr) é um geocodificador brasileiro
aberto desenvolvido pelo Ipea, baseado principalmente no CNEFE. Ele oferece
geocodificação direta, reversa, busca por CEP, categorias de precisão e estimativa
de incerteza.

Não é uma fonte de dados independente, mas é uma referência técnica importante e
um comparador natural. Com o mesmo snapshot do CNEFE, a comparação mede sobretudo
parser, recuperação, ranking e tratamento de empates — não cobertura da base.

## Estratégia de ingestão recomendada

Cada registro normalizado deve conservar, no mínimo:

- `source_id`, `source_record_id` e `source_url`;
- licença e texto/URL de atribuição;
- data de referência, data de download e hash do arquivo;
- tipo de geometria e método de obtenção da coordenada;
- nível de precisão/qualidade original;
- indicação `allowed_for_index`, `allowed_for_benchmark` ou `quarantine`.

Ordem sugerida para um primeiro piloto nacional:

1. escolher três UFs de perfis distintos e ingerir CNEFE + Faces;
2. adicionar OSM como camada separada;
3. enriquecer duas cidades com pacote municipal de licença explícita;
4. medir cobertura e conflitos de coordenadas;
5. somente depois ampliar para as 27 UFs.

## Nota de licença e privacidade

Este levantamento é técnico, não um parecer jurídico. “Acesso público” não é
sinônimo de “redistribuição irrestrita”. Antes de publicar uma base consolidada,
a SACi deve revisar licenças, atribuições, compatibilidade entre camadas e riscos
de privacidade. Endereços públicos de estabelecimentos são menos sensíveis do que
endereços residenciais associados a pessoas; o produto não deve criar vínculos
com indivíduos nem republicar atributos pessoais.
