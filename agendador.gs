// Opcional. Projeto privado do Apps Script. Nunca coloque o token no código.
function consultar() {
  const token = PropertiesService.getScriptProperties().getProperty("GH_TOKEN");
  if (!token) throw new Error("Falta GH_TOKEN nas propriedades.");
  const url = "https://api.github.com/repos/LastNeko/btc-watch/actions/workflows/monitor.yml/dispatches";
  const result = UrlFetchApp.fetch(url, {
    method: "post", contentType: "application/json",
    headers: {Authorization: "Bearer " + token, Accept: "application/vnd.github+json"},
    payload: JSON.stringify({ref: "main"}),
    followRedirects: false, muteHttpExceptions: true
  });
  const status = result.getResponseCode();
  if (status < 200 || status >= 300) throw new Error("GitHub HTTP " + status);
}

function instalar() {
  consultar();
  for (const trigger of ScriptApp.getProjectTriggers()) {
    if (trigger.getHandlerFunction() === "consultar") ScriptApp.deleteTrigger(trigger);
  }
  ScriptApp.newTrigger("consultar").timeBased().everyMinutes(5).create();
}
