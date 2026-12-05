# Se o GitHub atrasar

Alternativa opcional com [gatilho do Google](https://developers.google.com/apps-script/reference/script/clock-trigger-builder) e [API do GitHub](https://docs.github.com/en/rest/actions/workflows#create-a-workflow-dispatch-event). O Google apenas solicita a execução do Python. Não recebe a senha do Gmail. São cerca de 288 solicitações por dia. Confira as [cotas compartilhadas](https://developers.google.com/apps-script/guides/services/quotas), inclusive tempo diário de gatilhos. Ainda pode haver atrasos, filas e falhas.

1. Em [tokens restritos](https://github.com/settings/personal-access-tokens/new), escolha prazo de validade, **Only select repositories → btc-watch** e somente **Actions → Read and write**, além de Metadata automático. Essa permissão também permite administrar execuções. Anote a expiração. Não use token clássico.
2. Em [Apps Script](https://script.google.com/) crie um projeto privado sem colaboradores. Cole o conteúdo de agendador.gs no editor. Em Configurações do projeto → Propriedades do script, crie GH_TOKEN com o token. Nunca o cole no editor, no GitHub ou em chats. Quem edita o projeto pode acessar o token.
3. Execute instalar uma vez e revise as permissões de acesso externo e gestão de gatilhos. Não publique como aplicativo web. Confira em Execuções se consultar roda sozinho em vários ciclos e em Actions se aparecem execuções workflow_dispatch com horários correspondentes. Confira também o avanço de brasilia na branch estado.
4. Depois de validar, remova somente as linhas schedule e cron do monitor.yml para evitar consultas extras. Mantenha workflow_dispatch. A proteção contra concorrência continua ativa.
5. Renove o token antes da expiração e atualize a propriedade. Para parar, exclua o gatilho em Acionadores, revogue o token e desative o workflow. Para voltar ao cron, restaure as duas linhas e remova o gatilho.

O script precisa de autorização do titular no Google. A existência deste arquivo não ativa o gatilho.
