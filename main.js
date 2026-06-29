const { app, BrowserWindow, Tray, Menu, ipcMain, nativeImage, screen } = require('electron');
const path = require('path');

let petWin = null;
let tray = null;
let autoMode = true;

const WIN_W = 140;
const WIN_H = 150;

function createPetWindow() {
  const { width: sw, height: sh } = screen.getPrimaryDisplay().workAreaSize;

  petWin = new BrowserWindow({
    width: WIN_W,
    height: WIN_H,
    x: sw - WIN_W - 40,
    y: sh - WIN_H - 40,
    frame: false,
    transparent: true,
    resizable: false,
    alwaysOnTop: true,
    skipTaskbar: true,
    hasShadow: false,
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false
    }
  });

  // float above full-screen apps too
  petWin.setAlwaysOnTop(true, 'screen-saver');
  petWin.setVisibleOnAllWorkspaces(true, { visibleOnFullScreen: true });
  petWin.loadFile('pet-window.html');

  petWin.on('closed', () => { petWin = null; });
}

function buildContextMenu() {
  const states = [
    ['idle', '待机'], ['running-right', '向右跑'], ['running-left', '向左跑'],
    ['waving', '挥手'], ['jumping', '跳跃'], ['failed', '失败'],
    ['waiting', '等待'], ['running', '工作中'], ['review', '审阅']
  ];
  const stateItems = states.map(([k, label]) => ({
    label,
    click: () => petWin && petWin.webContents.send('set-state', k)
  }));

  return Menu.buildFromTemplate([
    { label: '🐶 肉肉 桌面宠物', enabled: false },
    { type: 'separator' },
    {
      label: '自动行为',
      type: 'checkbox',
      checked: autoMode,
      click: (item) => {
        autoMode = item.checked;
        if (petWin) petWin.webContents.send('toggle-auto', autoMode);
        if (tray) tray.setContextMenu(buildContextMenu());
      }
    },
    { label: '切换动作', submenu: stateItems },
    { label: '逗它一下', click: () => petWin && petWin.webContents.send('random') },
    { type: 'separator' },
    {
      label: '始终置顶',
      type: 'checkbox',
      checked: true,
      click: (item) => petWin && petWin.setAlwaysOnTop(item.checked, 'screen-saver')
    },
    { label: '回到右下角', click: () => repositionCorner() },
    { type: 'separator' },
    { label: '退出', role: 'quit' }
  ]);
}

function repositionCorner() {
  if (!petWin) return;
  const { width: sw, height: sh } = screen.getPrimaryDisplay().workAreaSize;
  petWin.setPosition(sw - WIN_W - 40, sh - WIN_H - 40);
}

function createTray() {
  const icon = nativeImage.createFromPath(path.join(__dirname, 'assets', 'tray.png'));
  tray = new Tray(icon.isEmpty() ? nativeImage.createEmpty() : icon);
  tray.setToolTip('肉肉 · 桌面宠物');
  tray.setContextMenu(buildContextMenu());
  tray.on('click', () => { if (petWin) { petWin.show(); petWin.focus(); } });
}

// IPC: renderer asks to show the same right-click menu
ipcMain.on('show-context-menu', () => {
  buildContextMenu().popup({ window: petWin });
});

// IPC: manual window dragging (works on the small transparent window)
ipcMain.on('move-by', (_e, { dx, dy }) => {
  if (!petWin) return;
  const [x, y] = petWin.getPosition();
  petWin.setPosition(Math.round(x + dx), Math.round(y + dy));
});

// IPC: renderer queries window position + work area (for autonomous walking / gravity)
ipcMain.handle('get-bounds', () => {
  if (!petWin) return null;
  const [x, y] = petWin.getPosition();
  const [winW, winH] = petWin.getSize();
  const wa = screen.getDisplayMatching(petWin.getBounds()).workArea;
  return { x, y, winW, winH, areaX: wa.x, areaY: wa.y, areaW: wa.width, areaH: wa.height };
});

app.whenReady().then(() => {
  if (process.platform === 'darwin' && app.dock) app.dock.hide(); // menubar-only
  createPetWindow();
  createTray();

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createPetWindow();
  });
});

// keep running in tray even if window closed
app.on('window-all-closed', (e) => { /* stay alive in tray */ });
