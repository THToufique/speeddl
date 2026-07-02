// Background script for SpeedDL browser integration

// Create context menu
chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.create({
    id: "downloadWithSpeedDL",
    title: "Download with SpeedDL",
    contexts: ["link", "video", "audio"]
  });
});

// Handle context menu clicks
chrome.contextMenus.onClicked.addListener((info, tab) => {
  if (info.menuItemId === "downloadWithSpeedDL") {
    const url = info.linkUrl || info.srcUrl;
    if (url) {
      sendToSpeedDL(url, tab);
    }
  }
});

// Intercept downloads
chrome.downloads.onCreated.addListener((downloadItem) => {
  // Check if we should intercept this download
  if (chrome.storage && chrome.storage.local) {
    chrome.storage.local.get(['interceptDownloads'], (result) => {
      if (result.interceptDownloads) {
        // Cancel the browser download
        chrome.downloads.cancel(downloadItem.id);
        
        // Send to SpeedDL
        sendToSpeedDL(downloadItem.url, null, downloadItem.filename);
      }
    });
  }
});

// Send download to SpeedDL native application
function sendToSpeedDL(url, tab, filename = null) {
  const message = {
    type: "download",
    url: url,
    filename: filename,
    referrer: tab ? tab.url : null,
    userAgent: navigator.userAgent
  };
  
  // Try to communicate with native host
  chrome.runtime.sendNativeMessage(
    'com.speeddl.native',
    message,
    (response) => {
      if (chrome.runtime.lastError) {
        console.error('SpeedDL error:', chrome.runtime.lastError);
        
        // Show notification that SpeedDL is not installed
        chrome.notifications.create({
          type: 'basic',
          iconUrl: 'icons/icon128.png',
          title: 'SpeedDL Not Found',
          message: 'Please make sure SpeedDL is installed and running.'
        });
      } else {
        console.log('Download sent to SpeedDL:', response);
      }
    }
  );
}

// Listen for messages from popup
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  if (request.type === 'downloadUrl') {
    sendToSpeedDL(request.url, null);
    sendResponse({ success: true });
  }
});
