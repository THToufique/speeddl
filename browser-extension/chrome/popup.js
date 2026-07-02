// Popup script for SpeedDL extension

document.addEventListener('DOMContentLoaded', () => {
  const urlInput = document.getElementById('urlInput');
  const downloadBtn = document.getElementById('downloadBtn');
  const interceptCheckbox = document.getElementById('interceptDownloads');
  const status = document.getElementById('status');
  
  // Load saved settings
  if (chrome.storage && chrome.storage.local) {
    chrome.storage.local.get(['interceptDownloads'], (result) => {
      interceptCheckbox.checked = result.interceptDownloads || false;
    });
  }
  
  // Save intercept setting
  interceptCheckbox.addEventListener('change', () => {
    if (chrome.storage && chrome.storage.local) {
      chrome.storage.local.set({ interceptDownloads: interceptCheckbox.checked });
    }
  });
  
  // Handle download button
  downloadBtn.addEventListener('click', () => {
    const url = urlInput.value.trim();
    
    if (!url) {
      showStatus('Please enter a URL', 'error');
      return;
    }
    
    if (!isValidUrl(url)) {
      showStatus('Please enter a valid URL', 'error');
      return;
    }
    
    // Send to background script
    chrome.runtime.sendMessage({
      type: 'downloadUrl',
      url: url
    }, (response) => {
      if (response && response.success) {
        showStatus('Sent to SpeedDL!', 'success');
        urlInput.value = '';
      } else {
        showStatus('Failed to send to SpeedDL', 'error');
      }
    });
  });
  
  // Allow Enter key to trigger download
  urlInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter') {
      downloadBtn.click();
    }
  });
});

function showStatus(message, type) {
  const status = document.getElementById('status');
  status.textContent = message;
  status.className = 'status ' + type;
  status.style.display = 'block';
  
  setTimeout(() => {
    status.style.display = 'none';
  }, 3000);
}

function isValidUrl(string) {
  try {
    const url = new URL(string);
    return url.protocol === 'http:' || url.protocol === 'https:';
  } catch (_) {
    return false;
  }
}
