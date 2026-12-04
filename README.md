# Escudo Comercial: versão completa (Fases 1 a 6)

Plataforma de prevenção climática para micro e pequenos negócios.
**Stack:** Django 5.2 LTS + Django REST Framework · SQL Server Express · Vue 3 + Vite + Pinia + Vue Router · Tailwind 4 · PWA · Capacitor (app de celular).

> **Aviso honesto:** a lógica foi testada de verdade (checklist, risco, alertas personalizados, apagão, distância, assinatura de webhook,
> validação de fotos e geração do laudo em PDF), e há uma suíte de testes do Django para rodar na sua máquina. Mas a conexão com o banco, o build do Vue,
> o Docker de produção e as integrações externas só rodam no seu ambiente. Se algo falhar, copie a mensagem inteira: costuma ser uma correção de uma linha.

## 1. O que existe (e de onde veio cada ideia)

| Ideia dos documentos | Onde está |
|---|---|
| Perfil rápido de vulnerabilidade (ramo, endereço, itens críticos, equipe) | "Meu negócio" |
| Contador de tempo limite de ação + notificações | Tela Início (contagem regressiva) e envio automático por e-mail, push e WhatsApp |
| Checklist por prioridade (pessoas, depois bens) | Início: plano completo e **os 3 passos mais importantes agora** (a ação de 3 passos da hipótese) |
| Modo Apagão e estoque perecível | "Modo Apagão": tempo seguro por equipamento (geladeira 4 h; freezer cheio 48 h; meio cheio 24 h, referência USDA) |
| Rede de geradores e câmaras frias parceiras | Dentro do Modo Apagão, ordenada por **destaque (patrocinado)** e distância |
| Registro preventivo para seguro, crédito e apoios | "Registro preventivo": fotos com hash SHA-256, localização, laudo em PDF e **envio ao parceiro com consentimento** |
| Plano gratuito x pago (freemium) | Limites reais por plano: 1 endereço e 10 fotos no gratuito; Pro com Apagão, fotos ilimitadas, até 5 endereços e alertas ajustados ao tipo de negócio |
| Parcerias com seguradoras e crédito | Adaptadores de entrega (webhook assinado, e-mail com link seguro, ambiente de teste). Veja `docs/INTEGRACAO_PARCEIROS.md` |
| Comissão ou destaque para parceiros | Campo "destaque (patrocinado)" no cadastro de parceiros, sempre rotulado na tela |
| Distribuição por associações, prefeituras e Defesa Civil | "Minha rede": convite por código, painel agregado para o gestor e comunicados a todos os comerciantes |
| Hipótese (70% executam os 3 passos) e critério de desistência (menos de 30%) | Tela **Métricas** (equipe) + pergunta pós-evento "o app de clima comum já bastava?" |
| Teste mais barato (grupo de WhatsApp, sem programar) | `python manage.py pilot_message` gera a mensagem de 3 passos por ramo |
| Segurança e proteção de dados | Seção 8 |
| Site primeiro, depois app de PC ou celular | PWA instalável (offline) + app nativo com Capacitor (seção 10) |

## 2. Se você já está rodando a Fase 1 (atualização)

O modelo de dados mudou (vários endereços e novos módulos). Como ainda não há dados importantes, o caminho mais seguro é recomeçar o banco de desenvolvimento.

1. Pare o `runserver` e o `npm run dev`.
2. Copie as pastas do zip por cima do seu projeto, **mantendo** seus arquivos `.env`, `backend/venv`, `frontend/node_modules`, `frontend/package.json` e `frontend/package-lock.json`.
3. Zere o banco e as migrações antigas (PowerShell, na raiz do projeto):

```powershell
docker compose exec db bash
/opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -P "$MSSQL_SA_PASSWORD" -C -Q "ALTER DATABASE escudo_comercial SET SINGLE_USER WITH ROLLBACK IMMEDIATE; DROP DATABASE escudo_comercial; CREATE DATABASE escudo_comercial"
exit
Get-ChildItem backend -Recurse -Filter "0*.py" | Where-Object { $_.Directory.Name -eq "migrations" } | Remove-Item
```

4. Backend:

```powershell
cd backend
venv\Scripts\activate
pip install -r requirements.txt
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_demo --manager seu@email.com
python manage.py runserver
```

5. Frontend (outro terminal): `cd frontend`, `npm install qrcode` e `npm run dev`.

## 3. Instalação do zero (desenvolvimento)

Pré-requisitos: Python 3.12, Node.js 22 LTS, Docker Desktop e o **ODBC Driver 18 for SQL Server** (site da Microsoft).

```bash
# Raiz: banco SQL Server Express
cp .env.example .env                      # Windows: copy .env.example .env
docker compose up -d
docker compose exec db bash               # dentro do container:
/opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -P "$MSSQL_SA_PASSWORD" -C -Q "CREATE DATABASE escudo_comercial"
exit

# Backend
cd backend
python -m venv venv && venv\Scripts\activate      # Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                              # edite DJANGO_SECRET_KEY (comando abaixo)
python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"
python manage.py makemigrations && python manage.py migrate
python manage.py createsuperuser
python manage.py seed_demo --manager seu@email.com
python manage.py runserver

# Frontend (outro terminal)
cd frontend
npm install vue vue-router pinia @lucide/vue qrcode @fontsource-variable/inter @fontsource-variable/plus-jakarta-sans
npm install -D vite @vitejs/plugin-vue tailwindcss @tailwindcss/vite
cp .env.example .env
npm run dev                                       # abra http://localhost:5173
```

**Commite as migrações** (`backend/*/migrations/0*.py`): a produção e o CI dependem delas.

## 4. Roteiro de demonstração (pitch)

1. Crie uma conta e cadastre o negócio (marque freezers e estoque no chão).
2. Em Início, clique em **Simular tempestade**: contagem regressiva, risco de queda de energia, os 3 passos e o botão "Avisar a equipe pelo WhatsApp".
3. Em Plano, clique em **Assinar o Pro** (simulado) para liberar o Modo Apagão.
4. Em Modo Apagão, cadastre um freezer, toque em "Faltou energia agora" e mostre o tempo restante e os geradores e câmaras frias por perto (dados de demonstração criados pelo `seed_demo`; use `--lat` e `--lon` da sua cidade para ver distâncias).
5. Em Registro preventivo, envie duas fotos, gere o **laudo em PDF** e envie a uma seguradora (ambiente de teste: protocolo `SBX-...`).
6. Em Minha rede, entre com o código `DEMO...` impresso pelo `seed_demo`; como gestor (`--manager`), envie um comunicado e veja o painel agregado.
7. Em Métricas (usuário staff: crie com `createsuperuser`), mostre a hipótese e o critério de desistência.

## 5. Notificações

- **Caixa de avisos no app:** sempre ativa.
- **E-mail:** sem `EMAIL_HOST` no `.env`, o texto aparece no terminal do Django (bom para testar). Com SMTP configurado, sai de verdade.
- **Push (celular e computador):** `python manage.py generate_vapid` e cole as duas chaves no `.env`. O service worker só roda na versão de produção do site: `npm run build` e `npm run preview` (http://localhost:4173).
- **WhatsApp:** botão "Avisar a equipe" (abre o WhatsApp com a mensagem pronta, sem custo) e integração opcional com a WhatsApp Cloud API da Meta (exige conta Meta Business e modelo de mensagem aprovado; preencha `WHATSAPP_*`).
- **Envio automático:** `python manage.py send_alerts` roda um ciclo; `--loop 600` repete a cada 10 minutos (em produção é o serviço `worker`). Só reavisa se o risco piorar.

## 6. Testar a hipótese do projeto

1. **Piloto barato (2 semanas, sem usar o app):** gere a mensagem de cada ramo e mande no grupo de WhatsApp dos 15 a 20 comerciantes.
   `python manage.py pilot_message --sector mercado --freezers --floor-stock --when "hoje às 18h"`
2. **Com o app:** a tela Métricas mostra quantos leram o alerta, quantos fizeram os 3 passos **antes da hora prevista**, quantos fizeram ao menos um e quantos disseram que o app de clima comum já bastava, comparando com a meta (70%) e o critério de desistência (30%).

## 7. Testes automáticos

```bash
cd backend
set DB_ENGINE=sqlite & set DJANGO_DEBUG=true & python manage.py test      # PowerShell: $env:DB_ENGINE="sqlite"; $env:DJANGO_DEBUG="true"
```

Cobrem: acesso a dados de outro usuário (IDOR), limites de plano, 2FA com proteção contra repetição de código, bloqueio por tentativas, upload de fotos falsas ou grandes,
link assinado do laudo (expiração e adulteração), deduplicação de alertas, métricas da hipótese e privacidade da rede.
O CI do GitHub (`.github/workflows/ci.yml`) roda os testes, `pip-audit` e `npm audit` a cada envio.

## 8. Segurança e proteção de dados

**Implementado**

- Senhas com Argon2 (mínimo de 10 caracteres), bloqueio de 15 minutos após 5 erros, **2FA por aplicativo autenticador** com segredo criptografado e código de uso único.
- Sessão em cookie HttpOnly, SameSite e Secure; CSRF inclusive no login; token com hash para o app nativo.
- Cada consulta filtra pelo dono do dado (testado contra acesso indevido); limites de requisição por rota (login, upload, envios).
- Fotos reencodadas como JPEG (remove EXIF e arquivos disfarçados), limite de tamanho e de pixels, armazenamento fora de qualquer pasta pública e entrega só ao dono.
- Laudo ao parceiro por **link assinado de 72 horas**, com contagem e registro de cada acesso; webhooks assinados com HMAC e carimbo de tempo.
- Compartilhamento com parceiros só com consentimento explícito; painel de rede só mostra médias de grupos com 3 ou mais comerciantes que autorizaram.
- Trilha de auditoria; cabeçalhos de segurança, CSP e HSTS no Caddy; usuário do banco sem permissão de alterar estrutura em produção; contêiner sem privilégios de administrador.
- LGPD: aceite registrado, exportar e excluir todos os dados (inclusive fotos e laudos do disco), exclusão por senha, fontes hospedadas localmente.
- Cache offline limitado a leituras e **apagado ao sair da conta**.

**Fora do código (precisa de você antes de lançar com dados reais)**

- Termos de uso e política de privacidade redigidos por advogado, base legal, encarregado de dados (DPO) e contrato com cada parceiro que receber dados.
- Revisão de segurança independente (teste de invasão), monitoramento de erros e alertas de disponibilidade.
- Backups testados (veja `deploy/backup.sh`) e uma cópia fora do servidor.

## 9. Produção (Docker + HTTPS automático)

1. Servidor com Docker e um domínio apontando para ele (portas 80 e 443 abertas). Commite as migrações antes.
2. `cp .env.prod.example .env.prod` e preencha tudo. Gere as chaves na sua máquina de desenvolvimento:
   `python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"`,
   `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` e `python manage.py generate_vapid`.
   Evite `; { } $ # '` nas senhas.
3. Banco e usuários (uma única vez):

```bash
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d db
docker compose -f docker-compose.prod.yml --env-file .env.prod exec db bash /sql/init.sh
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build
docker compose -f docker-compose.prod.yml --env-file .env.prod run --rm backend python manage.py createsuperuser
```

4. Backup diário: `BACKUP_PASSPHRASE=... ./deploy/backup.sh` no `cron` (banco e fotos, criptografados).
5. Atualizar: `git pull` e o `up -d --build` acima. As migrações rodam sozinhas (serviço `migrate`).

Partes: `db` (SQL Server, sem porta exposta), `redis` (limites de requisição), `migrate`, `backend` (Gunicorn), `worker` (alertas), `web` (Caddy com HTTPS automático e o site Vue).

## 10. App de celular (Capacitor)

O app nativo usa o mesmo código Vue, autenticando com token (não com cookies). O backend precisa estar em HTTPS público.

```bash
cd frontend
npm install @capacitor/core @capacitor/cli @capacitor/android      # iOS: @capacitor/ios (precisa de Mac)
cp .env.native.example .env.native          # edite VITE_API_BASE (https://api.seudominio.com.br)
npx vite build --mode native
npx cap add android
npx cap sync
npx cap open android                        # abre o Android Studio
```

No backend, defina `CORS_ALLOWED_ORIGINS=https://localhost,capacitor://localhost` e inclua o domínio da API em `DJANGO_ALLOWED_HOSTS`.
Antes de publicar nas lojas: guardar o token em armazenamento seguro (plugin de Keychain/Keystore, em vez de `localStorage`), pedir as permissões de câmera e localização no `AndroidManifest.xml`
e trocar o push web por push nativo (`@capacitor/push-notifications` com Firebase), que não está incluído.

## 11. Erros comuns

| Mensagem | Causa e solução |
|---|---|
| `Data source name not found` / `Can't open lib 'ODBC Driver 18...'` | Instale o ODBC Driver 18, ou ajuste `DB_ODBC_DRIVER`. |
| `Login failed for user 'sa'` | Senhas diferentes entre os dois `.env`, ou a senha mudou depois do primeiro `docker compose up`. Recomeçar: `docker compose down -v` (apaga os dados). |
| `Cannot open database "escudo_comercial"` | Faltou o `CREATE DATABASE`. |
| `No changes detected` no `makemigrations` | Rode `python manage.py makemigrations` sem nome de app (cria para todos). |
| `403` ao entrar | Acesse sempre pelo mesmo endereço (localhost:5173) e confira `DJANGO_CSRF_TRUSTED_ORIGINS`. |
| Notificações push não funcionam em `npm run dev` | O service worker só existe na versão de produção (`npm run build` + `npm run preview`). |
| `RuntimeError: Defina FIELD_ENCRYPTION_KEY` | Fora do modo debug a chave é obrigatória (veja o `.env.example`). |
| Aviso do INMET nunca aparece | Rode `python manage.py inmet_probe` e ajuste `_normalize_alert` em `weather/services.py` ao formato real. |

## 12. Estrutura

```
backend/   config · core (auditoria, criptografia, bloqueio de login) · accounts (conta, 2FA, token) · billing (planos)
           business (negócio e checklist) · weather (previsão, INMET, risco) · blackout (apagão) · directory (parceiros)
           evidence (fotos e laudo) · claims (envio a seguradoras e crédito) · notifications (alertas, canais, métricas)
           organizations (rede de associações e comunicados)
frontend/  src/{views, components, stores} · public/{sw.js, manifest, ícones} · capacitor.config.json
deploy/    Caddyfile · web.Dockerfile · sql/init.sql · backup.sh
docs/      INTEGRACAO_PARCEIROS.md
```

## 13. O que ainda depende de terceiros

- **Pagamento real:** hoje o Pro é simulado (`BILLING_PROVIDER=sandbox`). Para cobrar, implemente um gateway (Asaas, Mercado Pago, Stripe) em `billing/providers.py` e ative o plano só após confirmação por webhook assinado.
- **Parceiros reais:** seguradoras e instituições de crédito não têm API aberta; combine o recebimento por e-mail com link seguro ou por webhook (documento em `docs/`).
- **Defesa Civil:** não há API pública para um app despachar chamados. O app usa ligação direta (193, 199, 192, 190), o SMS 40199 e comunicados da própria organização na rede.
- **Valores de segurança alimentar:** a tabela do Modo Apagão é uma referência; valide com a vigilância sanitária local (`blackout/reference.py`).
- **Limiares de alerta:** os valores de chuva e vento são iniciais; calibre com dados da sua região (`config/settings.py` e `weather/profiles.py`).
