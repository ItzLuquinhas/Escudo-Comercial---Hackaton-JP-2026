#!/usr/bin/env bash
# Backup do banco e das fotos/laudos, criptografado (AES-256). Rode no servidor, por exemplo todo dia às 3h (cron).
# Guarde uma cópia FORA do servidor e teste a restauração de tempos em tempos.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${BACKUP_PASSPHRASE:?Defina BACKUP_PASSPHRASE no ambiente (guarde em local seguro: sem ela o backup não abre)}"
DC="docker compose -f docker-compose.prod.yml --env-file .env.prod"
STAMP=$(date +%Y%m%d-%H%M%S)
FILE="escudo-${STAMP}.bak"
SQL="BACKUP DATABASE escudo_comercial TO DISK = N'/var/opt/mssql/backup/${FILE}' WITH COMPRESSION, CHECKSUM, INIT"

$DC exec -T -e SQL="$SQL" db bash -c 'mkdir -p /var/opt/mssql/backup && /opt/mssql-tools18/bin/sqlcmd -C -S localhost -U sa -P "$MSSQL_SA_PASSWORD" -Q "$SQL" -b'
mkdir -p backups
$DC cp "db:/var/opt/mssql/backup/${FILE}" "backups/${FILE}"
$DC exec -T db rm -f "/var/opt/mssql/backup/${FILE}"
$DC exec -T backend tar czf - -C /app media > "backups/media-${STAMP}.tgz"

for f in "backups/${FILE}" "backups/media-${STAMP}.tgz"; do
  openssl enc -aes-256-cbc -pbkdf2 -salt -in "$f" -out "$f.enc" -pass env:BACKUP_PASSPHRASE
  rm -f "$f"
done
ls -1t backups/escudo-*.enc 2>/dev/null | tail -n +15 | xargs -r rm -f
ls -1t backups/media-*.enc 2>/dev/null | tail -n +15 | xargs -r rm -f
echo "Backup concluído em backups/ (arquivos .enc). Copie para fora do servidor."
