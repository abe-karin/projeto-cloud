🔎 Service Status Monitor

API simples para monitorar disponibilidade e latência de serviços HTTP, com foco em observabilidade e operação.

Este projeto prioriza logs estruturados, métricas Prometheus e execução em container, não features de produto.

✨ Funcionalidades

Monitoramento periódico de serviços HTTP

Status UP / DOWN

Medição de latência

Logs estruturados (JSON)

Métricas no padrão Prometheus (/metrics)

Pronto para container e cloud

🧱 Stack

FastAPI

Python 3.10+

asyncio (background task)

Prometheus client

Docker / Docker Compose

🚀 Como rodar
Local
```
pip install -r requirements.txt
uvicorn app.main:app
```

⚠️ Não usar --reload (incompatível com Prometheus client).

Docker
```
docker compose build
docker compose up
```

🔌 Endpoints principais
| Método | Endpoint    | Descrição           |
| ------ | ----------- | ------------------- |
| GET    | `/`         | Aplicação no ar     |
| GET    | `/health`   | Healthcheck         |
| POST   | `/services` | Cadastra serviço    |
| GET    | `/services` | Lista serviços      |
| GET    | `/metrics`  | Métricas Prometheus |


Exemplo de cadastro:
```
{
  "name": "Google",
  "url": "https://www.google.com"
}

```

📊 Observabilidade
Métricas

http_requests_total

service_check_total{service_name, status}

service_check_latency_ms{service_name}

Logs

Formato JSON

Saída em stdout

Compatível com ELK / Loki / CloudWatch

Exemplo:
```
{
  "event": "service_check",
  "service_name": "Google",
  "status": "UP",
  "latency_ms": 132
}

```

⚠️ Limitações

Armazenamento em memória

Sem autenticação

Sem histórico persistido

Apenas HTTP GET

Sem retry/backoff

Essas escolhas são intencionais, para manter simplicidade operacional.

🧠 Objetivo do projeto

Projeto criado para demonstrar práticas de Platform / DevOps / SRE:

observabilidade desde o início

simplicidade operacional

foco em sinais (logs + métricas)

execução real em container