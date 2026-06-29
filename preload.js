const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('petAPI', {
  onSetState: (cb) => ipcRenderer.on('set-state', (_e, name) => cb(name)),
  onRandom: (cb) => ipcRenderer.on('random', () => cb()),
  onToggleAuto: (cb) => ipcRenderer.on('toggle-auto', (_e, on) => cb(on)),
  showMenu: () => ipcRenderer.send('show-context-menu'),
  moveBy: (dx, dy) => ipcRenderer.send('move-by', { dx, dy }),
  getBounds: () => ipcRenderer.invoke('get-bounds')
});
