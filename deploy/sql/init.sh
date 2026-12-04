#!/bin/bash
# Roda DENTRO do container do banco (veja o README). As senhas vêm das variáveis do container.
set -euo pipefail
/opt/mssql-tools18/bin/sqlcmd -C -S localhost -U sa -P "$MSSQL_SA_PASSWORD" \
  -v APP_PASSWORD="$APP_DB_PASSWORD" MIGRATOR_PASSWORD="$MIGRATOR_DB_PASSWORD" -i /sql/init.sql
