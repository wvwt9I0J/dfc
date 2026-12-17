// ============================================================================
// DFC DESKTOP SHELL (Electron Hardened Wrapper)
// Güvenlik: nodeIntegration kapalı, contextIsolation açık, sandbox aktif
// ============================================================================
const { app, BrowserWindow, session } = require('electron');
const path = require('path');

function createMainWindow() {
  session.defaultSession.webRequest.onHeadersReceived((details, callback) => {
    callback({
      responseHeaders: {
        ...details.responseHeaders,
        'Content-Security-Policy': [
          "default-src 'self'; connect-src 'self' http://127.0.0.1:8787 https://*.supabase.co; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; script-src 'self';"
        ],
      },
    });
  });

  const win = new BrowserWindow({
    width: 1440,
    height: 900,
    minWidth: 1024,
    minHeight: 720,
    backgroundColor: '#050505',
    title: 'DFC // DARK FIGHT CHAMPIONSHIP',
    autoHideMenuBar: true,
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      sandbox: true,
      webSecurity: true,
    },
  });

  const distIndex = path.join(__dirname, '..', 'client', 'dist', 'index.html');
  win.loadFile(distIndex);
}

app.whenReady().then(createMainWindow);

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit();
});
