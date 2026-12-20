// A keyboard gesture grants activeTab on the current listing without permanent site access.
chrome.commands.onCommand.addListener((command, tab) => {
  if (command !== "open-jobhack-panel" || tab?.windowId == null) return;
  chrome.sidePanel?.open({ windowId: tab.windowId }).catch(() => {});
});
