# Escudo Comercial — Fase 1

Site de prevenção climática para micro e pequenos negócios. Esta fase entrega a base completa:
contas seguras, perfil do negócio, plano de ação (checklist) que muda conforme o perfil,
risco climático real do endereço (Open-Meteo + avisos do INMET) com contagem regressiva,
tela de emergência e modo demonstração.

**Stack:** Django 5.2 LTS + Django REST Framework · SQL Server Express (Docker) · Vue 3 + Vite + Pinia + Vue Router · Tailwind CSS 4.

> Aviso honesto: o código foi escrito e a lógica (checklist, risco, leitura dos avisos do INMET) foi testada,
> mas a conexão com o banco e o build do Vue só rodam na sua máquina. Se algo falhar, copie a mensagem
> de erro inteira — normalmente é uma correção de uma linha.

## 1. Pré-requisitos

| Ferramenta | Versão | Observação |
|---|---|---|
| Python | 3.12 (3.10 a 3.13 funcionam) | marque "Add to PATH" no Windows |
| Node.js | 22 LTS | `node -v` |
| Docker Desktop | recente | para o SQL Server |
| ODBC Driver 18 for SQL Server | 18 | baixe no site da Microsoft ("Download ODBC Driver for SQL Server"). No Ubuntu: pacote `msodbcsql18` |

## 2. Banco de dados (SQL Server Express)

Na pasta raiz do projeto:

```bash
cp .env.example .env            # Windows: copy .env.example .env
docker compose up -d
```

Espere uns 20 segundos e crie o banco (o Django não cria sozinho):

```bash
docker compose exec db bash -c '/opt/mssql-tools18/bin/sqlcmd -S localhost -U sa -P "$MSSQL_SA_PASSWORD" -C -Q "CREATE DATABASE escudo_comercial"'
```

No `cmd.exe` do Windows as aspas simples não funcionam: use o PowerShell, o WSL ou o Azure Data Studio
(conectar em `localhost,1433`, usuário `sa`, marcar "Trust server certificate" e executar `CREATE DATABASE escudo_comercial`).

## 3. Backend (Django)

```bash
cd backend
python -m venv venv
venv\Scripts\activate           # Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # Windows: copy .env.example .env
```

Gere a chave secreta e cole no `backend/.env` entre aspas simples (`DJANGO_SECRET_KEY='...'`):

```bash
python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"
```

A senha `DB_PASSWORD` do `backend/.env` precisa ser igual à `MSSQL_SA_PASSWORD` do `.env` da raiz. Depois:

```bash
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

**Checkpoint:** abra http://127.0.0.1:8000/api/auth/csrf/ — deve aparecer um JSON com `csrfToken`.
O painel administrativo fica em http://127.0.0.1:8000/admin/.

## 4. Frontend (Vue)

Em outro terminal:

```bash
cd frontend
npm install vue vue-router pinia @lucide/vue @fontsource-variable/inter @fontsource-variable/plus-jakarta-sans
npm install -D vite @vitejs/plugin-vue tailwindcss @tailwindcss/vite
cp .env.example .env            # Windows: copy .env.example .env
npm run dev
```

Abra http://localhost:5173 (sempre pelo mesmo endereço, sem alternar com 127.0.0.1).

## 5. Teste de ponta a ponta

1. Crie uma conta (senha com 10+ caracteres).
2. Em "Meu negócio", preencha os dados, use "Usar minha localização" ou "Buscar pela cidade" e salve.
3. Na tela Início, veja o risco real do seu endereço e o plano de ação. Marque passos e recarregue a página: o progresso permanece.
4. Clique em "Simular tempestade (demonstração)" para ver a contagem regressiva (use isto na apresentação: no dia, provavelmente não haverá tempestade real).
5. No admin, abra "Audit logs" e veja os eventos registrados.
6. Rode `python manage.py inmet_probe` para ver o JSON real dos avisos do INMET. O leitor é defensivo,
   mas se os nomes dos campos forem diferentes do esperado, ajuste `_normalize_alert` em `weather/services.py`.

## 6. Erros comuns

| Mensagem | Causa e solução |
|---|---|
| `Data source name not found` / `Can't open lib 'ODBC Driver 18...'` | Driver ODBC não instalado, ou nome diferente. Ajuste `DB_ODBC_DRIVER` (ex.: `ODBC Driver 17 for SQL Server`). |
| `Login failed for user 'sa'` | Senhas diferentes entre os dois `.env`, ou a senha mudou depois do primeiro `docker compose up` (o volume guarda a primeira). Para recomeçar: `docker compose down -v` (apaga os dados). |
| `Cannot open database "escudo_comercial"` | Faltou o `CREATE DATABASE` do passo 2. |
| `certificate verify failed` | Mantenha `DB_EXTRA_PARAMS=TrustServerCertificate=yes` em desenvolvimento. |
| `Login timeout expired` | O SQL Server ainda está iniciando (`docker compose logs db`) ou a porta 1433 está ocupada por outro SQL Server. |
| `403` ao entrar | Cookie CSRF ausente: acesse pelo mesmo endereço sempre e confirme `DJANGO_CSRF_TRUSTED_ORIGINS`. |
| "Não conseguimos consultar a previsão" | O servidor não alcançou a internet. A simulação de tempestade continua funcionando. |

## 7. Estrutura

```
backend/
  config/      configurações (segurança, banco, limites de clima)
  accounts/    usuário por e-mail, cadastro, login, exportar e excluir dados (LGPD)
  business/    perfil do negócio, motor de regras do checklist
  weather/     Open-Meteo, avisos do INMET, cálculo de risco
  core/        trilha de auditoria
frontend/src/
  stores/      auth, business, risk (Pinia)
  views/       Login, Cadastro, Início, Meu negócio, Emergência
  components/  AppShell, ChecklistGroup, AuthLayout
```

## 8. Segurança já implementada

Senhas com Argon2 e mínimo de 10 caracteres · sessão em cookie HttpOnly, SameSite e Secure (fora do modo debug) ·
proteção CSRF inclusive em login e cadastro · limite de tentativas no login · cada consulta filtra pelo dono do dado
(sem acesso a dados de outro negócio) · trilha de auditoria · cabeçalhos de segurança, HSTS e redirecionamento
HTTPS em produção · chamadas às APIs de clima só pelo servidor · exportação e exclusão de dados (LGPD) · fontes
hospedadas localmente (sem vazar o IP dos usuários para terceiros) · texto escapado automaticamente pelo Vue.

## 9. Licenças e limites das fontes de dados

- **Open-Meteo**: gratuito só para uso não comercial (menos de 10 mil chamadas por dia) e exige a atribuição exibida no rodapé.
  Para uso comercial, contrate um plano ou hospede a sua instância.
- **INMET**: avisos públicos oficiais. Cite sempre a fonte.
- **SQL Server Express**: gratuito inclusive em produção. Limite por banco: 10 GB (versão 2022) ou 50 GB (versão 2025);
  memória do motor limitada a ~1,4 GB. A edição Developer é gratuita, mas só para desenvolvimento e testes.

## 10. Próximas fases

- **Fase 2** — Modo Apagão: equipamentos refrigerados e tempo seguro de conservação, rede local de contingência (geradores e câmaras frias por distância), cadastro de parceiros no admin.
- **Fase 3** — Registro preventivo: upload de fotos com validação, hash SHA-256 e localização, laudo em PDF, envio a seguradoras por adaptador (webhook assinado, e-mail, ambiente de teste).
- **Fase 4** — Produção e segurança: Gunicorn + Nginx com HTTPS e CSP, Redis, usuário de banco com privilégio mínimo, backups, testes automatizados, análise de dependências no CI, 2FA e bloqueio por tentativas.
- **Fase 5** — Notificações (Web Push, e-mail, WhatsApp) e PWA instalável.
- **Fase 6** — Aplicativo de celular com Capacitor reaproveitando o Vue (com autenticação por token).

Antes de lançar para o público real: redija os termos de uso e a política de privacidade (LGPD) e defina o responsável pelo tratamento de dados.
