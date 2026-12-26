const $ = (id) => document.getElementById(id);
const pt = localStorage.lang === "pt",
  L = (a, b) => (pt ? b : a);
document.documentElement.lang = pt ? "pt-BR" : "en";
const copy = {
  language: pt ? "EN" : "PT",
  title: L("From listing to application", "Da vaga à candidatura"),
  intro: L(
    "Import a listing or fill a form with your JobHack profile. You submit the application.",
    "Importe o anúncio ou preencha o formulário com seu perfil do JobHack. O envio é feito por você.",
  ),
};
$("edition").textContent = chrome.runtime.getManifest().version;
Object.entries(copy).forEach(([k, v]) => ($(k).textContent = v));
// Earlier versions kept answers here without encryption. The profile replaces them.
localStorage.removeItem("answers");
localStorage.removeItem("remembered");
const notice = (text) => ($("notice").textContent = text);
$("language").onclick = () => {
  localStorage.lang = pt ? "en" : "pt";
  location.reload();
};
const failed = () =>
  notice(
    L(
      "Open the extension again on an HTTPS application form.",
      "Abra a extensão novamente num formulário de candidatura HTTPS.",
    ),
  );
