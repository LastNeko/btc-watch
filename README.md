# BTC WATCH

## 1 · Como funciona

A cada execução, o GitHub lê preços públicos de Bitcoin em dólares, compara com suas regras e guarda os resultados. Quando há avisos, envia um único e-mail pelo Gmail. O Windows pode ficar desligado. Não há carteira, ordens, previsão de lucro ou acesso à corretora. As referências de preço são editáveis e não confirmam uma reversão.

**Comece pela seção 6 se o projeto já estiver publicado.** Sem os três Secrets, o monitor consulta e guarda os avisos, mas nenhum e-mail sai. Um ciclo verde pode significar apenas que a consulta funcionou.

## 2 · Ferramentas e limites

- A Coinbase Exchange fornece [último negócio](https://docs.cdp.coinbase.com/api-reference/exchange-api/rest-api/products/get-product-ticker), [estatísticas móveis de 24 horas](https://docs.cdp.coinbase.com/api-reference/exchange-api/rest-api/products/get-product-stats) e [candles](https://docs.cdp.coinbase.com/api-reference/exchange-api/rest-api/products/get-product-candles). A variação diária compara o preço com a abertura da janela. A horária usa o fechamento do minuto imediatamente anterior ao minuto de uma hora atrás. A referência pode diferir em até cerca de um minuto, além de lacunas entre negócios.
- Se a amostra falhar, a Kraken fornece [negócios](https://docs.kraken.com/api/docs/rest-api/get-recent-trades/), [extremos de 24 h](https://docs.kraken.com/api/docs/rest-api/get-ticker-information/) e [candles](https://docs.kraken.com/api/docs/rest-api/get-ohlc-data/) de XBT/USD. XBT é Bitcoin. Para 24 h, usamos o fechamento anterior à referência em blocos de cinco minutos, com aproximação de até cerca de cinco minutos. A abertura do dia civil não serve para essa conta. Cada consulta usa apenas uma bolsa. Ao mudar de bolsa, comparamos o preço pontual aos níveis mantendo as travas. Diferenças entre bolsas podem gerar alertas.
- A [Binance Spot](https://github.com/binance/binance-spot-api-docs/blob/master/rest-api.md) disponibiliza candles, mas BTC/USDT teria outra moeda de referência. USDT não equivale exatamente a USD. O plano Demo da [CoinGecko](https://www.coingecko.com/en/api) tem cota mensal. Várias chamadas a cada cinco minutos podem excedê-la. As duas fontes escolhidas dispensam chaves.
- Negócios com atraso superior a 120 segundos, mais de 30 segundos no futuro, sem avanço de horário ou fora da faixa diária são rejeitados. As estatísticas chegam separadas e não têm carimbo independente de atualização. O monitor exige as barras de referência e a última barra encerrada. Consultas HTTP têm timeout, até três tentativas e pausas de 1 e 2 segundos. Em HTTP 429 ou Retry-After, abandona a fonte nesse ciclo.
- [GitHub Actions](https://docs.github.com/en/billing/concepts/product-billing/github-actions) oferece executores padrão gratuitos em repositórios públicos. No privado, o GitHub Free inclui 2.000 minutos mensais compartilhados. Cinco minutos entre ciclos representam até 8.640 trabalhos em 30 dias. Com arredondamento por trabalho, a franquia privada é insuficiente. O fluxo bloqueia repositório privado e usa Ubuntu padrão, sem artefatos pagos. Antes de alterar a visibilidade, desative o fluxo. Confira Billing e configure orçamento com bloqueio de gastos. Um computador local precisaria permanecer ligado.
- O [agendador](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule) pode atrasar ou descartar execuções e desativar o fluxo público após 60 dias de inatividade. Não conte com commits automáticos para impedir isso. Confira mensalmente. Não há garantia de intervalo ou disponibilidade. O programa termina depois de cada consulta.
- O [calendário oficial do Fed](https://www.federalreserve.gov/newsevents/2026-December.htm) indica 9/12/2026 às 14h e 14h30 em Washington, equivalentes a 16h e 16h30 em Brasília. Confira mudanças antes do evento. O resumo compara a última observação anterior dentro da janela com a primeira disponível após o prazo, na mesma bolsa. Sem base comparável, informa a lacuna. Expira 24 h após o prazo. Não atribui causa ao movimento.

## 3 · Arquivos

```text
main.py                     execução, fila, salvamento e e-mail
market.py                   consultas e validação dos preços
rules.py                    níveis, volatilidade e calendário
config.json                 regras públicas
requirements.txt            tzdata no Windows
.env.example                nomes das variáveis, vazios
.gitignore                  exclusões locais
.github/workflows/monitor.yml
tests/test_monitor.py
README.md
```

Na branch estado fica apenas state.json. Na execução local, state.json, state.lock, preview.eml e .env ficam fora do Git. A pasta .venv contém o Python isolado.

## 4 · Código completo

Os arquivos acima contêm o código executável. No GitHub, use **Code → Download ZIP** na branch main para baixar todos. A branch estado tem histórico próprio. Nunca inclua dados pessoais em regras, nomes de eventos, commits ou logs. Código, agenda, preços, horários, alertas, fila, histórico e logs são públicos. Somente pessoas de confiança devem poder alterar o código que recebe os Secrets. Não execute contribuições desconhecidas com credenciais.

## 5 · Windows 11 e PowerShell

Instale [Python 3.11 ou superior](https://www.python.org/downloads/windows/). Extraia a pasta do projeto como BTC-Watch dentro da pasta do usuário. Os comandos entram nela, conferem a versão, criam um ambiente isolado e instalam os [fusos IANA](https://docs.python.org/3/library/zoneinfo.html). Pule a criação se .venv já existir. Não precisa de administrador nem alterar a política do PowerShell.

```powershell
cd "$HOME\BTC-Watch"
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## 6 · Gmail

1. Ative [verificação em duas etapas](https://myaccount.google.com/security) na conta remetente.
2. Em [Senhas de app](https://myaccount.google.com/apppasswords), crie uma chamada BTC WATCH. Copie os 16 caracteres diretamente para o Secret. Nunca use a senha principal. Algumas contas corporativas, com proteção avançada ou apenas chaves de segurança não oferecem essa opção. Consulte a [ajuda do Google](https://support.google.com/mail/answer/185833?hl=pt-BR). Não enfraqueça sua proteção.
3. Em [Secrets do projeto](https://github.com/LastNeko/btc-watch/settings/secrets/actions), clique **New repository secret** três vezes. Cadastre GMAIL_USER com o Gmail remetente, EMAIL_TO com um único endereço seu e GMAIL_APP_PASSWORD com a senha de aplicativo. Use Secrets, nunca Variables. O [SMTP](https://docs.python.org/3/library/smtplib.html) usa TLS com validação do certificado na porta 465.
4. Para substituir, gere outra senha, atualize o Secret e revogue a antiga na página de senhas de app. Em caso de vazamento, revogue imediatamente. Trocar a senha principal também revoga senhas de app. A senha de aplicativo dá acesso à conta de e-mail. Considere uma conta exclusiva.

## 7 · Testes locais

O primeiro comando executa testes com falhas e envios simulados. O segundo simula uma sequência com passos de cinco minutos e volatilidade neutra. O terceiro consulta dados reais e gera preview.eml com texto e HTML. Nenhum altera o estado de produção ou envia e-mail.

```powershell
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
.\.venv\Scripts\python.exe main.py --simulate 41000 39900 39900 40800 34900 50000
.\.venv\Scripts\python.exe main.py --preview
```

Opcionalmente, para testar entrega local, os comandos abaixo criam um arquivo privado se ainda não existir e abrem o editor. Preencha os três valores depois de =, sem aspas. O arquivo é texto legível no computador. Não o sincronize nem compartilhe. Prefira Secrets na nuvem.

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
```

Depois de salvar, o comando abaixo envia um teste real sem mudar o estado. Sem argumentos, main.py executa um ciclo real com estado local independente e pode duplicar avisos da nuvem.

```powershell
.\.venv\Scripts\python.exe main.py --test-email
```

## 8 · Nuvem

No projeto publicado, main e estado já estão preparadas. Após cadastrar os Secrets, abra [Actions → BTC WATCH](https://github.com/LastNeko/btc-watch/actions/workflows/monitor.yml) e escolha **Run workflow → main**. A fila inicial sai no primeiro ciclo com SMTP funcional. Verifique a mensagem de aceitação, a caixa de entrada e Spam. O cron continua automaticamente.

Para uma instalação nova, publique os arquivos de main somente com autorização. Antes de habilitar Actions, crie uma branch estado a partir de main pela interface do GitHub e adicione nela state.json com `{"version":1,"pending":[]}`. A cópia do código nessa branch fica inativa. Permita que o token do workflow grave conteúdo em estado. O agendamento roda apenas na branch padrão main. Não mescle estado em main.

Se houver atrasos frequentes, veja [AGENDADOR.md](AGENDADOR.md) e o arquivo opcional agendador.gs.

## 9 · Conferir com o PC desligado

Anote o horário, desligue o computador e pelo celular abra Actions. Procure execuções **schedule** posteriores, distintas de **workflow_dispatch** manual. Confira se [brasilia em state.json](https://github.com/LastNeko/btc-watch/blob/estado/state.json) avançou. O campo last.t é o horário Unix do negócio validado. Para conferir entrega sem depender de um cruzamento, ative o resumo diário.

## 10 · Personalizar

Edite config.json na branch main pelo lápis e confirme em **Commit changes**. Alterações locais só afetam a nuvem depois de publicadas.

- down, up e profit mapeiam preços entre aspas sem separador de milhar para descrições. profit começa vazio e monitora alta, sem vender. Um nível novo é avaliado imediatamente. Somente BTC-USD está implementado.
- hour e day usam percentuais com sinal e comparação estrita. reset_pct vale 2. Em queda de preço o nível rearma 2% acima, em alta 2% abaixo. Para volatilidade, a margem é de dois pontos percentuais em direção a zero, limitada a zero.
- cooldown_minutes vale 60 por regra. Toques repetidos durante a pausa ficam agrupados para o próximo ciclo elegível, com horário de origem. O e-mail mostra também a última cotação disponível. Retirar uma regra remove sua espera, mas não apaga avisos já na fila.
- daily_hour aceita 0 a 23 em Brasília ou null para desligar. Conta alertas de mercado registrados desde meia-noite até a consulta. failure_minutes vale 30.
- events aceita nome e data ISO com fuso, como nos exemplos do Fed. Use {} para desligar ou adicione CPI, Payroll e PCE após conferir datas oficiais. before_minutes e after_minutes valem 30 e 60.
- Altere EMAIL_TO em Secrets para mudar o destinatário, inclusive dos avisos pendentes. Para mudar a frequência, edite cron em monitor.yml. O padrão começa no minuto 2 e repete a cada 5 minutos. Para 15 minutos, use `2,17,32,47 * * * *`. O mínimo do GitHub é 5 minutos.

## 11 · Manutenção e interrupção

- Minutos completos entre consultas recuperam toques por máxima/mínima, por até duas horas e apenas na mesma bolsa. O fechamento pode rearmar a regra. Não se presume a ordem dos extremos. Minutos parciais, lacunas, mudanças rápidas e picos de volatilidade entre amostras podem passar despercebidos.
- A fila pending é gravada antes do SMTP. O campo sent só avança após aceitação pelo Gmail. Isso não garante chegada à caixa de entrada. Se houver interrupção entre aceitação e gravação, pode ocorrer duplicação. Após longa interrupção, revise as datas dos avisos acumulados. A branch cresce com os commits. Monitore tamanho e atividade mensalmente.
- Em falha, abra o trabalho em Actions. SMTPAuthenticationError indica verificar senha e remetente. ConnectionError indica ausência de cotação válida. HTTP 429 indica limite. Falhas de dados prolongadas geram aviso único se o agendador, o armazenamento e o Gmail funcionarem. Se o fluxo parar ou o próprio SMTP falhar, não há canal externo de emergência.
- JSONDecodeError, ValueError ou KeyError exigem conferir a última edição. Restaure a versão válida pelo histórico. Não zere a fila para resolver problemas de envio. Estado remoto ausente ou JSON ilegível interrompe a execução. Localmente, estado ausente inicia uma nova fila. O bloqueio local, a concorrência única na nuvem e o push sem força protegem contra gravações concorrentes.
- Para pausar, use **Actions → BTC WATCH → … → Disable workflow**. Cancele trabalhos em andamento se necessário. Para retomar, use **Enable workflow**. Para encerrar, revogue a senha e remova os Secrets. O histórico público permanece.

## 12 · Evoluções possíveis

Separar novos canais de envio para Telegram e Discord, ampliar pares e moedas, acrescentar painel, RSI, médias, volume, sentimento, ETFs, liquidações, mercados de previsão, notícias e simulação de compras fracionadas. Nenhum desses recursos está ativo.

