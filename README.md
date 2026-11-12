# Monitor de promoções no Telegram

Fica de olho nos canais e grupos de promoções em que você já participa e te avisa por um bot quando aparecer o produto que você procura, de preferência abaixo do preço que você definiu.

## Como funciona

Um bot comum (do @BotFather) **não consegue ler** canais em que não é administrador. Por isso o projeto usa duas conexões:

| Conexão | O que faz |
|---|---|
| **Sua conta** (userbot, via Telethon) | Lê as mensagens novas dos canais/grupos que você já recebe. Só lê, nunca envia nada nos canais. |
| **Seu bot** (@BotFather) | Te manda os alertas e recebe os comandos `/add`, `/list` etc. |

## Passo a passo

### 1. Credenciais da sua conta
1. Acesse https://my.telegram.org e entre com seu número.
2. Clique em **API development tools** e crie um app (nome e descrição podem ser quaisquer).
3. Anote o **api_id** e o **api_hash**.

### 2. Criar o bot
1. No Telegram, abra o **@BotFather** e envie `/newbot`.
2. Escolha um nome e um username (precisa terminar em `bot`).
3. Copie o **token**.
4. Abra o seu bot e envie **/start**. Sem isso ele não consegue te mandar mensagens.

### 3. Descobrir seu ID
Mande `/start` para o **@userinfobot**. Ele responde com o seu `Id` numérico.

### 4. Instalar
No PowerShell, dentro desta pasta:
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```
Abra o `.env` e preencha `API_ID`, `API_HASH`, `BOT_TOKEN` e `OWNER_ID`.
Em `CHATS` você pode listar só alguns canais (ex: `@canal1,@canal2`). Se deixar vazio, o bot monitora todos os canais e grupos da sua conta.

> Se o PowerShell bloquear o `Activate.ps1`, rode uma vez: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

### 5. Rodar
```powershell
python main.py
```
No primeiro uso o script pede seu **telefone** (com +55), o **código** que o Telegram te envia e, se você tiver, a senha de verificação em duas etapas. Depois disso a sessão fica salva em `user.session` e não pede mais.

Depois do primeiro login, basta dar **dois cliques no `iniciar.bat`** (ou num atalho dele na Área de Trabalho). Ele abre uma janela com o monitor rodando; para parar, é só fechar a janela.

Quando aparecer `Monitorando N chats...`, o bot está funcionando e você recebe uma mensagem "Monitor iniciado".

## Comandos do bot

| Comando | Exemplo | Efeito |
|---|---|---|
| `/add palavras \| preço` | `/add rtx 4060 -usado \| 1800` | Avisa quando a mensagem tiver "rtx" **e** "4060", **não** tiver "usado" e o preço for até R$ 1.800 |
| `/add palavras` | `/add air fryer mondial` | Avisa sempre, sem olhar preço |
| `/list` | | Lista os produtos com seus ids |
| `/remove id` | `/remove 2` | Remove um produto |
| `/canais` | | Mostra os chats monitorados |

Dicas:
- Maiúsculas e acentos são ignorados (`promoção` = `PROMOCAO`).
- As palavras são buscadas como pedaço de texto: `4060` também casa com "4060 Ti". Para evitar, use `/add rtx 4060 -ti`.
- Como preço da oferta é usado o **menor** valor da mensagem. Parcelas ("10x de R$ 179"), cupons ("cupom de R$ 20") e "R$ 50 OFF" são ignorados.
- Se a mensagem não tiver preço reconhecível, o alerta chega mesmo assim, marcado como "preço não identificado".
- A mesma promoção repostada não gera alerta duplicado.

## Testar
```powershell
python matcher.py          # testa a extração de preço e as palavras-chave
```
Teste de ponta a ponta:
1. Crie um canal seu de teste.
2. Envie ao bot `/add teste promo | 100`.
3. Poste no canal "Teste promo por R$ 89,90". O alerta deve chegar.
4. Poste "Teste promo R$ 150". Não deve chegar alerta, porque passou do limite.

## Deixar rodando sempre que ligar o PC (opcional)
1. Abra o **Agendador de Tarefas** do Windows e clique em **Criar Tarefa Básica**.
2. Em **Disparador**, escolha "Ao fazer logon".
3. Em **Ação**, escolha "Iniciar um programa":
   - Programa: `C:\caminho\da\pasta\.venv\Scripts\pythonw.exe`
   - Argumentos: `main.py`
   - Iniciar em: `C:\caminho\da\pasta`

Faça o primeiro login rodando `python main.py` manualmente, porque a tarefa não tem terminal para digitar o código.

## Segurança
- **Nunca compartilhe** o `.env` nem o `user.session`. Quem tiver esse arquivo tem acesso à sua conta.
- O script só **lê** mensagens. Não modifique para mandar mensagens em massa: isso pode fazer o Telegram bloquear sua conta.
- Para revogar o acesso: Telegram → Configurações → Dispositivos → encerrar a sessão.
