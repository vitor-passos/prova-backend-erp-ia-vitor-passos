Questão 1.1:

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

Questão 1.2:

    Utizaria ambas aborgagens:

    Síncrona: para leitura e validação imediata.
    Assíncrona: para coordenação eventual e efeitos colaterais.

        Síncrona (REST):

            Quando usar: Quando o usuário ou fluxo atual precisa de uma resposta imediata para prosseguir e a latência de rede é aceitável (exemplos: validar se o cliente está ativo/tem limite antes de abrir o pedido, ou consultar dados pontuais).

            Cuidados necessários: Timeouts curtos, retries com backoff em falhas transitórias e circuit breaker para evitar efeito cascata.
        
        Assíncrona (filas ou mensageria):

            Quando usar: Quando um passo pode ocorrer em seguida sem bloquear a resposta imediata ou quando vários serviços precisam reagir ao mesmo fato (exemplos: PedidoCriado →→ inventory-service reserva itens; EstoqueReservado →→ billing-service gera cobrança, ou em caso de falta de estoque, dispara ReservaEstoqueFalhou para cancelar ou marcar o pedido).

            Cuidados: Consumidores idempotentes (para lidar com entrega), correlation ID para rastrear o fluxo ponta a ponta.

Questão 1.3:

    PostgreSQL: 
    
        Banco relacional principal de cada microsserviço (schemas isolados por domínio), garantindo transações ACID (Atomicity, Consistency, Isolation, Durability), integridade referencial local e consultas consistentes para o estado de cada serviço.

    Redis:

        Cache: Armazenar leituras frequentes e de baixa volatilidade (exemplo: dados de cliente ou consultas de catálogo, saldo com TTL curto), reduzindo carga no PostgreSQL.

        Filas/Broker: Suportar filas leves de processamento assíncrono quando a complexidade não exige um broker pesado dedicado.

        Pub/Sub: Notificações leves em tempo real (exemplo: atualizar painéis e sessões), sabendo que Pub/Sub puro não guarda histórico para consumidores offline (para eventos duráveis de negócio, prefere-se fila/stream/broker persistente).

        Locks distribuídos: Evitar condição de corrida em operações críticas concorrentes (exemplo: lock por SKU/item durante reserva de estoque, sempre com TTL para evitar deadlock caso um worker caia).

Questão 1.4:

    O API Gateway atua na borda da plataforma como ponto único de entrada para clientes externos/frontends:

        Roteamento e versionamento: Direciona requisições para os serviços corretos sem expor topologia interna.

        Autenticação e autorização de borda: Valida JWT/tokens e injeta contexto do usuário nos headers internos.

        Rate limiting e proteção: Protege os serviços contra picos abusivos ou loops de clientes.

        Observabilidade e políticas transversais: Padroniza logs de acesso, métricas HTTP, CORS e headers de rastreamento (X-Request-ID / X-Correlation-ID).

Questão 1.5:

    Logs: Estruturados em JSON , contendo sempre timestamp, level, service, correlation_id e contexto relevante (sem vazar segredos ou dados sensíveis), centralizados em ferramenta de busca, exemplo: Logit.

    Métricas: Coletadas via Prometheus e visualizadas no Grafana (latência, taxa de erro , throughput, uso de conexões/pools).

    Prioridades de monitoramento em um ERP:

        - Erros e latência em fluxos críticos (criação de pedidos, reserva de estoque, faturamento e cobrança).

        - Filas acumulando ou mensagens indo para DLQ (indica travamento de processamento assíncrono).

        - Falhas de conexão/pool com PostgreSQL e Redis ou saturação de CPU/memória.

        - Inconsistências de reserva de estoque e cobrança (alertas do negócio).
