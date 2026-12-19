# PostgreSQL com Docker Compose

Executar os comandos na raiz do projeto, com Docker Desktop em modo Linux (ou
Docker Engine com Compose). Atualmente so existe o servico PostgreSQL: `api/`
e `interface-pc/` ainda nao possuem aplicacoes para executar em contentores.

## Configuracao e inicializacao

1. Copiar `.env.example` para `.env` (`Copy-Item .env.example .env` em PowerShell,
   ou `cp .env.example .env` em Linux/macOS), se `.env` ainda nao existir.
2. Substituir `POSTGRES_PASSWORD` por uma palavra-passe forte e unica.
3. Executar:

```sh
docker compose config --quiet
docker compose up -d --wait --wait-timeout 120
docker compose ps
```

`.env` e ignorado pelo Git e pelos contextos de build Docker. Nao publicar esse
ficheiro nem a saida de `docker compose config` sem `--quiet`, que pode mostrar
credenciais. `.env.example` contem apenas valores de exemplo.

| Variavel | Utilizacao |
| --- | --- |
| `COMPOSE_PROJECT_NAME` | Prefixo dos recursos Docker; manter estavel para reutilizar o mesmo volume |
| `POSTGRES_IMAGE` | Imagem oficial, por defeito `postgres:18-alpine` |
| `POSTGRES_DB` | Base criada na primeira inicializacao |
| `POSTGRES_USER` | Utilizador de inicializacao, com privilegios de administrador |
| `POSTGRES_PASSWORD` | Palavra-passe obrigatoria; usar um utilizador com permissoes limitadas quando existir uma API |
| `POSTGRES_BIND_ADDRESS` | Interface do computador onde a porta e publicada; por defeito `127.0.0.1` |
| `POSTGRES_PORT` | Porta publicada no computador, por defeito `5432`; alterar se estiver ocupada |

So o PostgreSQL publica uma porta neste Compose. A porta interna do protocolo
permanece `5432`; futuros servicos na rede `backend` devem ligar a `postgres:5432`,
independentemente de `POSTGRES_PORT`. O streaming Python existente executa fora
deste Compose e nao e publicado por ele.

O health check usa `pg_isready` por TCP, a cada 5 segundos. O comando `up --wait`
so conclui com sucesso quando o servico fica saudavel. Futuras APIs devem usar
uma dependencia com `condition: service_healthy` para este servico.

A imagem oficial e descarregada diretamente, sem build local. `.dockerignore`
prepara os futuros builds para excluir credenciais, caches e ficheiros locais.

## Volume e rede

O volume nomeado `postgres_data` guarda os dados em `/var/lib/postgresql`, como
requer a imagem PostgreSQL 18+. A rede bridge dedicada `backend` permite que os
servicos deste projeto comuniquem entre si. A publicacao em localhost permite
ferramentas locais sem abrir a porta na LAN.

```sh
docker compose stop
docker compose start --wait
docker compose down
docker compose up -d --wait
```

`stop`, `restart` e `down` conservam o volume. **`docker compose down --volumes`
apaga os dados** e nao deve ser usado para uma paragem normal. Um volume nao
substitui backups. Nao alterar o nome do projeto ao tentar reutilizar os dados.

As variaveis `POSTGRES_DB`, `POSTGRES_USER` e `POSTGRES_PASSWORD` inicializam apenas
volumes vazios. Alterar `.env` nao altera automaticamente as credenciais ou a base
ja existente: efetuar a alteracao em SQL. Uma atualizacao de versao principal
exige um plano de migracao/backup; nao basta trocar a tag da imagem.

## Verificar persistencia

Abrir uma sessao SQL (nao precisa de instalar `psql` no computador):

```sh
docker compose exec postgres sh -c 'exec psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
```

Criar um registo de teste e sair:

```sql
CREATE TABLE public.compose_persistence_check (id integer PRIMARY KEY, message text NOT NULL);
INSERT INTO public.compose_persistence_check VALUES (1, 'persistencia-confirmada');
\q
```

Recriar o contentor, preservando o volume:

```sh
docker compose down
docker compose up -d --wait --wait-timeout 120
```

Voltar a abrir a sessao SQL anterior e confirmar:

```sql
SELECT * FROM public.compose_persistence_check;
-- Resultado esperado: 1 | persistencia-confirmada
DROP TABLE public.compose_persistence_check;
\q
```

O teste cria e remove apenas a tabela de verificacao. Para diagnosticar problemas:

```sh
docker compose logs --tail 100 postgres
docker compose ps
```

## Resultado da verificacao local

Validado em 17/12/2026 com Docker Desktop e PostgreSQL 18:

- Configuracao Compose valida e servico `healthy`.
- Criacao e leitura de um registo por uma ligacao SQL autenticada na rede Docker.
- `docker compose down` seguido de `up --wait`: contentor diferente, mesmo volume
  e mesmo registo; tabela temporaria removida no fim.
- Publicacao local verificada em `127.0.0.1:55432`.
- Palavra-passe incorreta rejeitada numa ligacao pela rede Docker.
- `.env` confirmado como ignorado pelo Git, com credencial aleatoria local.

A porta `5432` ja estava ocupada nesta maquina, pelo que o `.env` local usa
`POSTGRES_PORT=55432`. O modelo `.env.example` conserva `5432` como valor inicial.
O servico foi deixado em execucao com o volume persistente.

Referencias: [imagem oficial PostgreSQL](https://hub.docker.com/_/postgres) e
[variaveis no Compose](https://docs.docker.com/compose/how-tos/environment-variables/variable-interpolation/).
