## Questão 1.1

Nessa questão, eu dividiria em quatro serviços principais:

- Serviço de pedidos (orders-service):

  Esse serviço gerenciaria o ciclo de vida de um pedido, como por exemplo: rascunho, pendente, reservado, faturado ou cancelado. Orquestraria o fluxo de criação sem ser dono das regras internas de saldo ou de cobrança.

- Serviço de estoque(inventory-service):

  Esse serviço seria a fonta da verdado do saldo e movimentações, como por exemplo: entradas, reservas, baixas ou estornos.
  Isolando essa parte, protege a consistência de quantidade em cenários de concorrência.

- Serviço de financeiro (billing-service):

  Esse serviço cuida dos títulos, cobranças, condições de pagamento e faturamento, tem as regras fiscais e contábeis

- Serviço de clientes (customers-service):

  Esse serviço contem os dados cadastrais, status, limites de crédito. Centralizando validações de crédito e elegibilidade do cliente.

## Questão 1.2

Utizaria ambas aborgagens:

Síncrona: para leitura e validação imediata.
Assíncrona: para coordenação eventual e efeitos colaterais.

### Síncrona (REST)

**Quando usar:** Quando o usuário ou fluxo atual precisa de uma resposta imediata para prosseguir e a latência de rede é aceitável (exemplos: validar se o cliente está ativo/tem limite antes de abrir o pedido, ou consultar dados pontuais).

**Cuidados necessários:** Timeouts curtos, retries com backoff em falhas transitórias e circuit breaker para evitar efeito cascata.

### Assíncrona (filas ou mensageria)

**Quando usar:** Quando um passo pode ocorrer em seguida sem bloquear a resposta imediata ou quando vários serviços precisam reagir ao mesmo fato (exemplos: PedidoCriado →→ inventory-service reserva itens; EstoqueReservado →→ billing-service gera cobrança, ou em caso de falta de estoque, dispara ReservaEstoqueFalhou para cancelar ou marcar o pedido).

**Cuidados:** Consumidores idempotentes (para lidar com entrega), correlation ID para rastrear o fluxo ponta a ponta.

## Questão 1.3

**PostgreSQL:**

Banco relacional principal de cada microsserviço (schemas isolados por domínio), garantindo transações ACID (Atomicity, Consistency, Isolation, Durability), integridade referencial local e consultas consistentes para o estado de cada serviço.

**Redis:**

- **Cache:** Armazenar leituras frequentes e de baixa volatilidade (exemplo: dados de cliente ou consultas de catálogo, saldo com TTL curto), reduzindo carga no PostgreSQL.
- **Filas/Broker:** Suportar filas leves de processamento assíncrono quando a complexidade não exige um broker pesado dedicado.
- **Pub/Sub:** Notificações leves em tempo real (exemplo: atualizar painéis e sessões), sabendo que Pub/Sub puro não guarda histórico para consumidores offline (para eventos duráveis de negócio, prefere-se fila/stream/broker persistente).
- **Locks distribuídos:** Evitar condição de corrida em operações críticas concorrentes (exemplo: lock por SKU/item durante reserva de estoque, sempre com TTL para evitar deadlock caso um worker caia).

## Questão 1.4

O API Gateway atua na borda da plataforma como ponto único de entrada para clientes externos/frontends:

- **Roteamento e versionamento:** Direciona requisições para os serviços corretos sem expor topologia interna.
- **Autenticação e autorização de borda:** Valida JWT/tokens e injeta contexto do usuário nos headers internos.
- **Rate limiting e proteção:** Protege os serviços contra picos abusivos ou loops de clientes.
- **Observabilidade e políticas transversais:** Padroniza logs de acesso, métricas HTTP, CORS e headers de rastreamento (X-Request-ID / X-Correlation-ID).

## Questão 1.5

**Logs:** Estruturados em JSON , contendo sempre timestamp, level, service, correlation_id e contexto relevante (sem vazar segredos ou dados sensíveis), centralizados em ferramenta de busca, exemplo: Logit.

**Métricas:** Coletadas via Prometheus e visualizadas no Grafana (latência, taxa de erro , throughput, uso de conexões/pools).

Prioridades de monitoramento em um ERP:

- Erros e latência em fluxos críticos (criação de pedidos, reserva de estoque, faturamento e cobrança).
- Filas acumulando ou mensagens indo para DLQ (indica travamento de processamento assíncrono).
- Falhas de conexão/pool com PostgreSQL e Redis ou saturação de CPU/memória.
- Inconsistências de reserva de estoque e cobrança (alertas do negócio).

## Questão 2

```text
app/
├── main.py              # Instancia FastAPI, middlewares, exception handlers e routers
├── core/                # Configurações (env/Pydantic Settings), segurança,JWT, logging e db
├── api/                 # Endpoints HTTP, dependências e serialização de status
│   └── v1/
│       └── endpoints/
├── schemas/             # Contratos de entrada/saída e validações com Pydantic
├── models/              # Modelos ORM/tabelas do banco de dados
├── repositories/        # Acesso a dados (queries, transações, filtros)
├── services/            # Regras de negócio, casos de uso e orquestração
├── workers/             # Tasks assíncronas / consumidores de fila
└── tests/               # Testes unitários, de integração e de endpoints
```

**core/:** Centraliza configuração por ambiente, segurança, conexão com banco/Redis e utilitários transversais, evitando leitura espalhada de os.getenv ou lógica de token duplicada.

**api/:** recebe a requisição, valida tipos via schemas, injeta dependências (Depends) e chama o service. Não deve conter regra de negócio nem SQL direto.

**schemas/:** Define os contratos públicos da API e validações de payload, desacoplando o formato externo (request/response) do modelo interno do banco.

**models/:** Representa a estrutura persistida no banco, isolando detalhes de colunas/índices das regras de domínio.

**repositories/:** Encapsula consultas, paginação, filtros e operações de persistência. Se a forma de consultar mudar, o impacto fica contido aqui.

**services/:** Concentra as regras de negócio (exemplo: impedir venda sem saldo, validar transição de estado, disparar evento/fila). É o core do domínio.

**workers/:** Reaproveita services/repositories para processar tarefas fora do ciclo HTTP sem duplicar regras.

### Impacto em testabilidade e manutenção

**Testabilidade:** Como services recebem dependências (como sessão/repositório) por injeção, é simples testar regras de negócio com repositórios fakes/mocks sem subir banco, e testar rotas com TestClient/AsyncClient.

**Manutenção:** Mudanças pontuais ficam localizadas, ajustar um campo de resposta mexe em schemas, ajustar uma query mexe em repositories, ajustar uma regra de negócio mexe em services.

### Princípios que inspiram essa estrutura

- **SOLID** (especialmente Single Responsibility e Dependency Inversion, fazendo camadas de alto nível dependerem de abstrações/interfaces em vez de detalhes concretos).
- **Clean Architecture:** Mantém as regras de negócio no centro, independentes de framework web (FastAPI) ou banco de dados.
- **DDD leve (Domain-Driven Design):** Organiza o código em torno de conceitos e operações do domínio.

## Questão 3

- **asyncio:**

  **Como funciona:** Usa um event loop em uma única thread. As corrotinas (async def) cedem controle voluntariamente nos pontos de espera (await), sem sobrecarga de troca de contexto de thread/processo.

  **Quando usar:** Cenários Inbound/Outbound com alto volume de operações de rede ou espera não bloqueante (HTTP async, drivers assíncronos).

  **Exemplo em ERP:** Consultar simultaneamente APIs externas de frete, consulta cadastral ou fiscal e meio de pagamento/crédito durante o fechamento de um pedido.

- **threading:**

  **Como funciona:** Cria threads do sistema operacional compartilhando a mesma memória do processo.

  **Quando usar:** Tarefas Inbound/Outbound quando você precisa usar bibliotecas/SDKs síncronos que não têm versão async, ou paralelismo leve em operações de espera.

  **Exemplo em ERP:** Processar/enviar lotes de um arquivo CSV grande usando um cliente/driver síncrono ou disparar rotinas de integração legadas bloqueantes em paralelo.

- **multiprocessing :**

  **Como funciona:** Cria processos independentes, cada um com seu próprio interpretador Python, espaço de memória, permitindo rodar tarefas em paralelo real em múltiplos núcleos de CPU.

  **Quando usar:** Cenários pesados, onde o gargalo é processamento de dados/cálculo. O custo de criar processos e serializar/enviar dados entre eles é maior, então vale a pena quando o volume de cálculo compensa esse overhead.

  **Exemplo em ERP:** Gerar um relatório pesado em PDF (com gráficos, tabelas extensas e renderização) ou executar cálculos fiscais e custos em lote para milhares de itens.

## Questão 4

Endpoint: `GET /api/v1/contexto-pedido`

Consulta estoque, financeiro e cliente em paralelo (asyncio.gather). Cada fonte tem timeout próprio e até 2 tentativas. Se uma falhar, a resposta continua 200 com status "parcial".

Subir a API (a partir da pasta question4):

```bash
docker compose up --build
```

A documentação interativa fica em http://127.0.0.1:8004/docs.

Testes automatizados (na pasta question4):

```bash
docker compose run --rm api pytest tests -q
```

### Testes manuais

Caminho feliz:

```bash
curl "http://127.0.0.1:8004/api/v1/contexto-pedido?cliente_id=C1&sku=SKU-1"
```

Timeout só no estoque (financeiro e cliente seguem ok, status parcial):

```bash
curl "http://127.0.0.1:8004/api/v1/contexto-pedido?cliente_id=C1&sku=SKU-1&simular=timeout_estoque"
```

Timeout só no financeiro (estoque e cliente seguem ok, status parcial):

```bash
curl "http://127.0.0.1:8004/api/v1/contexto-pedido?cliente_id=C1&sku=SKU-1&simular=timeout_financeiro"
```

Timeout só no cliente (estoque e financeiro seguem ok, status parcial):

```bash
curl "http://127.0.0.1:8004/api/v1/contexto-pedido?cliente_id=C1&sku=SKU-1&simular=timeout_cliente"
```

Retry no financeiro (a 1ª tentativa falha, a 2ª sucede; tentativas igual a 2 e status ok):

```bash
curl "http://127.0.0.1:8004/api/v1/contexto-pedido?cliente_id=C1&sku=SKU-1&simular=instavel_financeiro"
```

## Questão 6

API de produtos e estoque em question6: CRUD, validação, PostgreSQL, JWT, cache Redis e fila arq.

Executar e testar: question6/README.md.
Subir tudo (na pasta question6):

```bash
cp .env.example .env
docker compose up --build
```

A migração e o usuário admin rodam no start da API. O passo a passo de seed, login, filtros, cache e alerta de estoque baixo está em question6/README.md.

## Questão 8

O módulo em question8 é um agente determinístico, sem provedor de LLM. Uma pergunta em português vira uma ação estruturada (ferramenta + argumentos) e só então a ferramenta consulta os produtos. A versão com modelo real troca o interpretador de regras por um LLM e mantém as ferramentas como código do ERP.

Executar e testar: question8/README.md.

## Questão 9

### Tool / function calling

O modelo não escreve SQL nem responde o número de estoque de memória. Ele escolhe uma ferramenta cujo schema a aplicação valida antes de executar.

**consultar_estoque (leitura):**

- quantidade_maxima: inteiro opcional, estoque estritamente abaixo desse valor
- nome: texto opcional
- preco_min e preco_max: número opcional, faixa inclusiva

**criar_pedido (escrita):**

- cliente_id: texto obrigatório
- itens: lista de { sku, quantidade }, quantidade inteira maior que zero
- observacao: texto opcional

O retorno da ferramenta volta para o modelo só para ele redigir a frase final. O dado exibido sai do serviço, não do texto gerado.

### MCP

Eu usaria um servidor MCP na borda do agente, não dentro de cada microsserviço. O servidor publica as ferramentas (consultar_estoque, criar_pedido, consultar_cliente, consultar_titulos) e, por baixo, chama os serviços que já existem:

- orders-service continua orquestrando o ciclo do pedido (rascunho, pendente, reservado, faturado, cancelado) e é quem recebe criar_pedido. Não passa a ser dono de saldo nem de cobrança.
- inventory-service continua a fonte do saldo. consultar_estoque e a reserva disparada pelo pedido falam com ele. A consistência da quantidade fica nesse serviço, inclusive com concorrência.
- billing-service entra como ferramenta de leitura e, depois do estoque reservado, como efeito do fluxo de faturamento. Regra fiscal não sobe para o agente.
- customers-service responde status e limite. criar_pedido consulta essa ferramenta antes de abrir o pedido; elegibilidade não é decidida pelo modelo.

Trocar o LLM não muda esses quatro serviços: muda o cliente do servidor MCP. O mesmo servidor pode atender outro agente depois, porque o contrato é a ferramenta, não o prompt.

### Guardrails

Ferramenta destrutiva (cancelar_pedido, deletar) não executa na primeira chamada. O servidor devolve que precisa de confirmação, e uma segunda chamada só segue se o argumento confirmado for true e a ação for a mesma que o usuário acabou de ver.

Argumento fora do schema é recusado antes de chegar no microsserviço. Quantidade negativa, preço inventado ou id que não existe não vira update.

Estoque, preço, limite e status vêm da ferramenta. Se o modelo narrar um número diferente do retorno, a API ignora a narração.

Interpretação falha do mesmo jeito que no módulo local: acao nula e erro nao_interpretada, sem resultado inventado. O modelo não ganha uma ferramenta genérica de "executar qualquer coisa".

### Custo, latência e observabilidade

Cada pergunta registra pergunta, ferramenta, argumentos, latência e o id da chamada. Prompt completo e resposta do provedor entram no log de diagnóstico, sem senha, token ou dado de pagamento.

Cache só para leitura idêntica (a mesma consultar_estoque com os mesmos argumentos), com TTL curto, porque estoque muda. criar_pedido não é cacheado.

Chamada ao provedor tem timeout. Se ele estiver fora, o fluxo cai no interpretador de regras do question8 para as perguntas de leitura que ele já reconhece, e recusa escrita em vez de adivinhar.

Há um teto de chamadas de ferramenta por pergunta. Isso corta loop do modelo e limita o custo quando ele insiste numa ferramenta que já falhou.

## Questão 10

- A minha reação seria orientada a métricas. Primeiro entenderia o volume, a latência exigida e onde está o gargalo real antes de opinar.
- Go faz sentido? Sim. Goroutines oferecem alta concorrência com baixo consumo de memória, o runtime tem overhead baixo para ingestão/throughput contínuo e o binário único simplifica build e deploy
- O custo é maior verbosidade, manutenção de mais uma linguagem no stack, e a curva de aprendizagem da equipe.
- Se discordasse: Argumentaria com base em gargalo real (exemplo: se o tempo vai todo em I/O de banco/rede, trocar de linguagem pode dar pouco ganho), custo de manter duas stacks e alternativas mais simples (como otimizar o serviço Python com asyncio/lotes ou isolar só o trecho crítico).
- Já tenho experiencia com Go, mas se não tivesse: Faria uma imersão rápida nos fundamentos e idiomatismo (erros, context.Context, goroutines, channels, go test), entregaria uma fatia vertical pequena com benchmarks de carga e pediria code review próximo do time para garantir qualidade desde o início.

## Uso de IA

Nas questões 4, 6 e 8 usei o Cursor para gerar a implementação e os trechos de README que explicam como subir e testar. Eu defini o que cada uma precisava cumprir e revisei o resultado rodando os projetos, não só lendo o diff.

O que eu revisei na prática:

- Questão 4: conferi o endpoint de contexto do pedido, pedi os curls de falha parcial (timeout de cada fonte) e a troca da porta para 8004, para não colidir com a questão 6.
- Questão 6: subi o compose, encontrei o NameError no startup (imports de Redis e settings) e validei de novo depois da correção. A suíte de testes entraram nessa revisão.
- Questão 8: conferi o agente local e a API na porta 8008.

Decisões que mantive depois de ler o código: SQLAlchemy assíncrono com Alembic, fila arq, cache só do GET por id, e o interpretador da questão 8 por regras, sem chamar um provedor de LLM.

## Questão 11

Link do meu Github: https://github.com/vitor-passos

Projeto escolhido: https://github.com/vitor-passos/load_database_go

Este projeto tem como objetivo ler o arquivo com grande quantidade de linhas, processar os dados nele contidos e salvá-los em um banco de dados relacional.

- Escrito em Golang
- Database escolhida: Postgresql
- Docker

Maior dificuldade foi entender como funciona threads na linguagem Go, que são chamados de workers, com essa técnica melhorou significamente o tempo de leitura do arquivo.
