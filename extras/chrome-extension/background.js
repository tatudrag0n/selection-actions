// 選択テキスト用の右クリックメニュー項目を追加する
chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.create({
    id: "sel-translate",
    title: "選択テキストを翻訳",
    contexts: ["selection"],
  });
  chrome.contextMenus.create({
    id: "sel-search",
    title: "選択テキストを検索",
    contexts: ["selection"],
  });
});

function containsJapanese(text) {
  return /[぀-ヿ㐀-鿿]/.test(text);
}

chrome.contextMenus.onClicked.addListener((info) => {
  const text = (info.selectionText || "").slice(0, 1800);
  if (!text) return;

  if (info.menuItemId === "sel-translate") {
    const tl = containsJapanese(text) ? "en" : "ja";
    const url =
      "https://translate.google.com/?sl=auto&tl=" +
      tl +
      "&op=translate&text=" +
      encodeURIComponent(text);
    chrome.tabs.create({ url });
  } else if (info.menuItemId === "sel-search") {
    const url = "https://www.google.com/search?q=" + encodeURIComponent(text);
    chrome.tabs.create({ url });
  }
});
