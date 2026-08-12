# GeoResolve — decisões da Sprint 0

## Objetivo

Entregar a atividade da PCC5978 adicionando ao agente uma ferramenta funcional de geocodificação baseada em dados abertos.

## Critério de sucesso

- o agente conhece a ferramenta `geocode_address`;
- a ferramenta recupera candidatos de uma amostra do cadastro fiscal;
- o resultado contém endereço, latitude, longitude e uma medida de similaridade;
- os testes locais funcionam sem Ollama, MQTT ou banco vetorial.

## Restrições

- não construir interface;
- não adicionar Docker, API ou banco de dados;
- não tentar processar o Brasil inteiro;
- não otimizar antes de validar o protótipo;
- não incluir bases grandes, certificados ou credenciais no Git.

## Hipótese posterior

Embeddings locais podem melhorar a recuperação de candidatos para geocodificação com dados abertos. Essa hipótese será comparada com baselines lexicais somente depois da entrega mínima.

